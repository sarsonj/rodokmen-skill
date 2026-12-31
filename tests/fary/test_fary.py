"""Test společného přehledu far (tools/fary.py): převzetí výsledků hledání MZA podle obce, dostupné roky po druzích,
překryv far, upozornění na nedočtené stránky, ruční zápis z rešerše.

Z kořene repozitáře:
  python3 -I tests/fary/test_fary.py skills/rodokmen
  (Windows: python -I -X utf8 …)
Společnou složku přesměruje do dočasné složky. Vymyšlené obce a knihy, nic nestahuje.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def check(nazev, ok, detail=""):
    VYSLEDKY.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok or not detail else f"\n    {detail}"))


def radek(id_, kniha, fara, n="-", o="-", z="-", iN="-", iO="-", iZ="-", obce=(), snimky=100):
    def bunka(hlavni, index):
        return f'<td class="clickable">{hlavni}<br><small><em> {index} </em></small></td>'
    obsah = "<br>".join(f"<strong>{v}</strong> ({j})" if j else f"<strong>{v}</strong>" for v, j in obce)
    return (f'<tr><td class="clickable" onclick="window.location=\'https://www.mza.cz/actapublica/matrika/detail/{id_}\';">'
            f'{kniha}</td><td class="clickable">{fara}<br><small><em>římskokatolická církev</em>'
            f'<a data-content="Brněnská diecéze&lt;br&gt;děk. Vymyšlený"></a></small></td>'
            + bunka(n, iN) + bunka(o, iO) + bunka(z, iZ)
            + f'<td><button data-content="{obsah.replace(chr(34), "&quot;").replace("<", "&lt;").replace(">", "&gt;")}">'
              f'{len(obce)}</button></td><td class="clickable">{snimky}</td>'
              f'<td><a href="https://www.mza.cz/actapublica/matrika/detail/{id_}">Zobrazit</a></td></tr>')


def stranka(radky, obec, stranek):
    odkazy = "".join(f'<a class="page-link" href="https://www.mza.cz/actapublica/matrika/hledani?typ=obec&amp;'
                     f'search_by_obec={obec}&amp;page={i}">{i}</a>' for i in range(1, stranek + 1))
    return f"<html><body><table><tr><th>Číslo knihy</th></tr>{''.join(radky)}</table>{odkazy}</body></html>"


tmp = tempfile.mkdtemp(prefix="fary_")
ENV = dict(os.environ, RODOKMEN_SDILENE=os.path.join(tmp, "sdilene"))
SOUBOR = os.path.join(tmp, "sdilene", "fary.json")


def fary(*args):
    r = subprocess.run(PY + [os.path.join(SKILL, "tools", "fary.py"), *args], capture_output=True, text=True,
                       encoding="utf-8", env=ENV, cwd=tmp)
    return r.returncode, r.stdout + r.stderr


def zapis(nazev, obsah):
    p = os.path.join(tmp, nazev)
    with open(p, "w", encoding="utf-8") as f:
        f.write(obsah if isinstance(obsah, str) else json.dumps(obsah, ensure_ascii=False))
    return p


try:
    kod, out = fary("hledej", "Horní Vymyšlená")
    check("hledání v prázdném přehledu radí rešerši", kod == 0 and "nalezeno vsí: 0" in out and "rešerši" in out, out)

    ves = [("Horní Vymyšlená", "Ober Erdacht"), ("Dolany Test", "")]
    s1 = zapis("p1.html", stranka([
        radek(901, "11", "Stará Fara", n="1700 - 1747", o="1700 - 1747", z="1700 - 1747", obce=ves),
        radek(902, "12", "Stará Fara", n="1748 - 1784", obce=ves),
        radek(903, "13", "Stará Fara", n="1784 - 1800", obce=ves),   # zápisy ještě po přefaření
        radek(904, "14", "Stará Fara", iN="1700 - 1784", obce=ves),
    ], "Horn%C3%AD+Vymy%C5%A1len%C3%A1", 2))
    kod, out = fary("z-mza", s1)
    check("z-mza převezme knihy a upozorní na nedočtenou 2. stránku",
          kod == 0 and "knih 4" in out and "stránek výsledků je 2, dostal jsem 1" in out, out)

    s2 = zapis("p2.html", stranka([
        radek(905, "21", "Nová Lokálie", n="1784 - 1850", o="1784 - 1850", obce=[("Horní Vymyšlená", "")]),
        radek(906, "22", "Nová Lokálie", n="1860 - 1900", obce=[("Horní Vymyšlená", "")]),   # mezera 1851–1859
        radek(907, "23", "Nová Lokálie", iN="1700 - 1900", obce=[("Horní Vymyšlená", "")]),
        radek(908, "24", "Nová Lokálie", z="1784 - 1900", obce=[("Horní Vymyšlená", "")], snimky=0),  # bez snímků
    ], "Horn%C3%AD+Vymy%C5%A1len%C3%A1", 2))
    kod, out = fary("z-mza", s1, s2)
    check("se všemi stránkami už neupozorňuje", kod == 0 and "POZOR" not in out, out)

    data = json.load(open(SOUBOR, encoding="utf-8"))
    hv = data.get("Horní Vymyšlená", {})
    obd = {o["fara"]: o for o in hv.get("obdobi", [])}
    check("ves má jiný název (německý) a dvě fary", hv.get("jine") == ["Ober Erdacht"] and set(obd) == {"Stará Fara", "Nová Lokálie"},
          json.dumps(hv, ensure_ascii=False))
    st, nl = obd.get("Stará Fara", {}), obd.get("Nová Lokálie", {})
    check("období staré fary podle knih 1700–1800", (st.get("od"), st.get("do")) == (1700, 1800), st)
    check("dostupné křty staré fary spojené, sňatky jen 1700–1747",
          st.get("dostupne", {}).get("N") == [[1700, 1800]] and st["dostupne"].get("O") == [[1700, 1747]], st)
    check("rozsah období nové fary podle vlastních knih, ne podle rejstříku 1700",
          (nl.get("od"), nl.get("do")) == (1784, 1900), nl)
    check("mezera v dostupných křtech zůstane vidět", nl.get("dostupne", {}).get("N") == [[1784, 1850], [1860, 1900]], nl)
    check("kniha bez snímků se do dostupných let nepočítá", "Z" not in nl.get("dostupne", {}), nl)
    check("rejstřík je zvlášť (iN)", nl.get("dostupne", {}).get("iN") == [[1700, 1900]], nl)
    check("druhá obec knih staré fary je v přehledu také", "Dolany Test" in data)

    kod, out = fary("hledej", "horni vymyslena")
    check("hledání bez diakritiky a výpis překryvu far",
          kod == 0 and "PŘEKRYV 1784–1800" in out and "dostupné křty: 1784–1850, 1860–1900" in out, out)
    kod, out = fary("hledej", "ober erdacht")
    check("hledá i podle jiného názvu vsi", kod == 0 and "nalezeno vsí: 1" in out, out)

    kod, out = fary("z-mza", s1, s2)
    check("opakované převzetí nic nezdvojí", kod == 0 and "změněno 0" in out, out)
    data2 = json.load(open(SOUBOR, encoding="utf-8"))
    check("…ani v souboru", data2 == data)

    vstup = zapis("rucne.json", {"od": 1650, "do": 1699, "fara": "Klášterní Fara", "archiv": "Archiv Test",
                                 "dostupne": {"N": [[1660, 1699]]}, "zdroj": "web (vymyšlený)", "overeno": "web"})
    kod, out = fary("zapis", "Horní Vymyšlená", vstup)
    check("ruční zápis z rešerše přidá období", kod == 0 and "zapsáno" in out and "1650–1699  Klášterní Fara" in out, out)
    kod, out = fary("zapis", "Horní Vymyšlená", vstup)
    check("stejný ruční zápis podruhé nic nemění", kod == 0 and "beze změny" in out, out)

    spatny = zapis("spatny.json", {"fara": "X", "archiv": "Y", "dostupne": {"N": "1700–1800"}})
    kod, out = fary("zapis", "Horní Vymyšlená", spatny)
    check("špatný tvar „dostupne“ odmítne", kod != 0 and "dostupne" in out, out)
    bez = zapis("bez.json", {"fara": "X"})
    kod, out = fary("zapis", "Horní Vymyšlená", bez)
    check("období bez archivu odmítne", kod != 0, out)

    kod, out = fary("kontrola")
    check("kontrola projde", kod == 0 and "v pořádku" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)}/{len(VYSLEDKY)} v pořádku")
sys.exit(0 if all(VYSLEDKY) else 1)
