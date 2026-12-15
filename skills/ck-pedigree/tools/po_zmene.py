#!/usr/bin/env python3
"""Po zmene dát jedným príkazom: kontroly a prestavba webu, krátky súhrn (ck-pedigree).

Použitie (z koreňa projektu):  python3 -I tools/po_zmene.py [--bez-webu] [--vsetko]   (Windows: python -I -X utf8 …)
Spustí po sebe:
  1. tools/kontrola.py        – formát a väzby dát (chyby, upozornenia),
  2. tools/kontrola_plus.py   – duplicitné čísla, veky, rodič na zlom mieste, istota spojení,
  2b. tools/pripad.py kontrola – odkazy a schéma prípadov kandidátov (keď existuje data/pripady/),
  3. tools/vitalne.py         – osoby bez dátumov v hornej časti stránky (oprava poľom hore=[…]),
     tools/udalosti.py kontrola – historické udalosti v data/historicke_udalosti.md (ak je),
     tools/trebon_rucne.py zoznam --ak-je – obnoví stránku so snímkami z DigiArchivu na ručné stiahnutie (ak je
       zoznam; bez siete), aby po zápise novej snímky do zoznamu neostala zastaraná,
  4. web: npm run data && npm run build (v priečinku web/; s --bez-webu sa vynechá; webu chýba node_modules →
     len upozornenie). Nič nenasadzuje.
Vypíše krátky súhrn (počty a prvé hlásenia, s --vsetko všetky), celý výstup uloží do pracovni/po_zmene.log.
Skončí kódom 1, keď niektorá kontrola našla chybu alebo web nešiel postaviť – inak 0.
Je to len skratka: jednotlivé nástroje sa dajú spúšťať aj samostatne.
"""
import datetime
import os
import re
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup aj na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
PY = [sys.executable, "-I", "-X", "utf8"]
VSETKO = "--vsetko" in sys.argv
LOG = []


def spust(nazov, prikaz, cwd=ROOT):
    try:
        r = subprocess.run(prikaz, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        LOG.append(f"===== {nazov}: nespustiteľné ({e})")
        return 127, str(e)
    out = (r.stdout or "") + (r.stderr or "")
    LOG.append(f"===== {nazov} (kód {r.returncode})\n{out}")
    return r.returncode, out


def pocet(n, jeden, dva, pat):
    """Číslo so slovenským tvarom podstatného mena: 1 / 2–4 / 0 a 5+ (pocet(3, "osoba", "osoby", "osôb"))."""
    return f"{n} {jeden if n == 1 else dva if 2 <= n <= 4 else pat}"


def ukaz(riadky, kolko=3):
    vyber = riadky if VSETKO else riadky[:kolko]
    for r in vyber:
        print("     " + r.strip()[:220])
    if len(riadky) > len(vyber):
        print(f"     … a {pocet(len(riadky) - len(vyber), 'ďalší', 'ďalšie', 'ďalších')} (pracovni/po_zmene.log, alebo --vsetko)")


# Hlášky nástrojov: nové po slovensky, staršie verzie nástrojov v projekte po česky – čítať oboje.
UPOZ = ("upozornenie:", "upozornění:")
UPOZ_POLOZKA = ("upozornenie:   ·", "upozornění:   ·")   # riadky súhrnu výrezov pod jedným upozornením


def main():
    zle = False
    # 1. kontrola.py
    kod, out = spust("kontrola.py", PY + [os.path.join(TOOLS, "kontrola.py")])
    chyby = [l for l in out.splitlines() if l.startswith("CHYBA")]
    upoz = [l for l in out.splitlines() if l.startswith(UPOZ) and not l.startswith(UPOZ_POLOZKA)]
    print(f"kontrola.py: {pocet(len(chyby), 'chyba', 'chyby', 'chýb')}, {pocet(len(upoz), 'upozornenie', 'upozornenia', 'upozornení')}"
          + ("" if kod == 0 else f" (kód {kod})"))
    ukaz(chyby + upoz)
    zle |= kod != 0 or bool(chyby)

    # 2. kontrola_plus.py
    if os.path.exists(os.path.join(TOOLS, "kontrola_plus.py")):
        kod, out = spust("kontrola_plus.py", PY + [os.path.join(TOOLS, "kontrola_plus.py")])
        chyby = [l for l in out.splitlines() if l.startswith("CHYBA")]
        upoz = [l for l in out.splitlines() if l.startswith(("upozornenie", "upozornění"))]
        ist = [l for l in out.splitlines() if l.startswith("istota:")]
        print(f"kontrola_plus.py: {pocet(len(chyby), 'chyba', 'chyby', 'chýb')}, {pocet(len(upoz), 'upozornenie', 'upozornenia', 'upozornení')}"
              + ("" if kod == 0 else f" (kód {kod})"))
        ukaz(chyby + upoz)
        for l in ist[:1]:
            print("     " + l[:220])
        zle |= kod != 0 or bool(chyby)

    # 2b. pripad.py – prípady kandidátov (rozbitý odkaz na zápis nezachytí iná kontrola)
    if os.path.exists(os.path.join(TOOLS, "pripad.py")) and os.path.isdir(os.path.join(ROOT, "data", "pripady")):
        kod, out = spust("pripad.py kontrola", PY + [os.path.join(TOOLS, "pripad.py"), "kontrola"])
        chyby = [l for l in out.splitlines() if l.startswith("CHYBA")]
        upoz = [l for l in out.splitlines() if l.startswith(UPOZ)]
        print(f"pripad.py: {pocet(len(chyby), 'chyba', 'chyby', 'chýb')}, {pocet(len(upoz), 'upozornenie', 'upozornenia', 'upozornení')}"
              " v prípadoch kandidátov" + ("" if kod in (0, 1) else f" (kód {kod})"))
        ukaz(chyby + upoz)
        zle |= kod != 0 or bool(chyby)

    # 3. vitalne.py – osoby bez dátumov hore
    if os.path.exists(os.path.join(TOOLS, "vitalne.py")):
        kod, out = spust("vitalne.py", PY + [os.path.join(TOOLS, "vitalne.py")])
        prazdne = [l for l in out.splitlines() if re.match(r"^\s*\d+ ", l) and l.rstrip().endswith("|")]
        if kod != 0:
            print(f"vitalne.py: chyba (kód {kod})")
            zle = True
        else:
            print(f"vitalne.py: {pocet(len(prazdne), 'osoba', 'osoby', 'osôb')} bez dátumov v hornej časti stránky "
                  "(oprava poľom hore=[…])")
            ukaz(prazdne)

    # 3b. udalosti.py – historické udalosti (data/historicke_udalosti.md)
    if os.path.exists(os.path.join(TOOLS, "udalosti.py")) and os.path.exists(os.path.join(ROOT, "data", "historicke_udalosti.md")):
        kod, out = spust("udalosti.py kontrola", PY + [os.path.join(TOOLS, "udalosti.py"), "kontrola"])
        chyby = [l for l in out.splitlines() if l.startswith("CHYBA")]
        upoz = [l for l in out.splitlines() if l.startswith(("UPOZORNENIE", "UPOZORNĚNÍ"))]
        print(f"udalosti.py: {pocet(len(chyby), 'chyba', 'chyby', 'chýb')}, {pocet(len(upoz), 'upozornenie', 'upozornenia', 'upozornení')}"
              " v historických udalostiach"
              + ("" if kod in (0, 1) else f" (kód {kod})"))
        ukaz(chyby + upoz)
        zle |= kod not in (0, 1) or bool(chyby)

    # 3c. stránka na ručné sťahovanie z DigiArchivu (trebon_rucne.py nič nesťahuje, robí len miestnu stránku)
    if os.path.exists(os.path.join(TOOLS, "trebon_rucne.py")):
        kod, out = spust("trebon_rucne.py zoznam", PY + [os.path.join(TOOLS, "trebon_rucne.py"), "zoznam", "--ak-je"])
        # súhrn „čakajú N snímky, stiahnuté: M“ – aj starší „čaká N snímok, stiahnutých M“ a česká verzia („čeká … stažených“)
        suhrn = re.search(r"(?:čak|ček)\w*\s+(\d+)\s+sním\w*,\s+(?:stiahnut|stažen)\w*:?\s+(\d+)", out, re.I)
        zle_riadky = [l.strip()[2:] for l in out.splitlines() if l.strip().startswith("! ")]
        if kod == 2 and "--ak-je" in out:   # vlastná staršia verzia nástroja v projekte (argparse nepozná voľbu)
            print("stiahnutie DigiArchiv: tools/trebon_rucne.py v projekte je starší (nepozná --ak-je) – stránku obnov "
                  "ručne: python3 -I tools/trebon_rucne.py zoznam")
        elif kod != 0:
            print(f"stiahnutie DigiArchiv: stránku sa nepodarilo obnoviť (kód {kod})")
            ukaz([l for l in out.splitlines() if l.strip()][-5:], 5)
            zle = True
        elif suhrn:
            print(f"stiahnutie DigiArchiv: stránka obnovená – čaká na stiahnutie: {suhrn.group(1)}, stiahnuté: {suhrn.group(2)}"
                  + (f", nerozumiem {pocet(len(zle_riadky), 'riadku', 'riadkom', 'riadkom')} zoznamu" if zle_riadky else "")
                  + " (pracovni/trebon_stiahnut.html)")
            ukaz(zle_riadky)

    # 4. web
    web = os.path.join(ROOT, "web")
    if "--bez-webu" in sys.argv:
        print("web: vynechaný (--bez-webu)")
    elif not os.path.exists(os.path.join(web, "package.json")):
        print("web: projekt nemá priečinok web/ – vynechaný")
    elif not os.path.isdir(os.path.join(web, "node_modules")):
        print("web: chýba web/node_modules – najprv raz `cd web && npm install`; web som nestaval")
    else:
        npm = shutil.which("npm") or shutil.which("npm.cmd") or "npm"
        kod, out = spust("npm run data", [npm, "run", "data"], cwd=web)
        pozor = [l for l in out.splitlines() if "POZOR" in l]
        if kod != 0:
            print(f"web: npm run data ZLYHAL (kód {kod})")
            ukaz([l for l in out.splitlines() if l.strip()][-5:], 5)
            zle = True
        else:
            kod, out_b = spust("npm run build", [npm, "run", "build"], cwd=web)
            stranky = re.search(r"(\d+) page\(s\) built", out_b)
            if kod != 0:
                print(f"web: data OK, build ZLYHAL (kód {kod})")
                ukaz([l for l in out_b.splitlines() if l.strip()][-5:], 5)
                zle = True
            else:
                print(f"web: prestavaný ({stranky.group(1) + ' stránok' if stranky else 'OK'})"
                      + (f", {len(pozor)}× POZOR" if pozor else "") + " – nenasadený")
            ukaz(pozor)

    os.makedirs(os.path.join(ROOT, "pracovni"), exist_ok=True)
    with open(os.path.join(ROOT, "pracovni", "po_zmene.log"), "w", encoding="utf-8") as f:
        f.write(f"po_zmene.py {datetime.datetime.now():%Y-%m-%d %H:%M}\n\n" + "\n".join(LOG))
    print("Celý výstup: pracovni/po_zmene.log" + (" – NAŠLI SA CHYBY" if zle else ""))
    return 1 if zle else 0


if __name__ == "__main__":
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:   # nápoveda namiesto behu (alebo pádu)
        sys.exit(__doc__.strip())
    sys.exit(main())
