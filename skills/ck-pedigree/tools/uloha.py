#!/usr/bin/env python3
"""Kontrola úlohy pred pátraním (ck-pedigree): je otázka ešte otvorená, alebo už vyriešená?

Porovná navrhovanú úlohu s osobami, zápismi, denníkom, evidenciou rozsahov (data/rozsahy.jsonl), kartami
kandidátov (data/kandidati.md) a registrom farností (data/farnosti.json) a navrhne stav:
OTVORENÁ / ČIASTOČNE HOTOVÁ / OVERIŤ / VYRIEŠENÁ. Spúšťa sa pred každým hľadaním a pred návrhom ďalšej práce,
aby sa znova nehľadalo, čo už je doložené alebo prečítané (reference/metodika.md → Evidencia pátrania).

Prísne pravidlá:
- VYRIEŠENÁ len s výslovnou istotou „doc“ (pole `istota` osoby; pri rodičoch osobitne pre otca aj matku a obaja
  rodičia st=doc) A so zápisom, ktorý to dokladá: pri krste, sobáši a úmrtí vlastný zápis daného druhu v `r`; pri
  rodičoch vlastný zápis osoby (krst, sobáš, úmrtie – menuje rodičov) alebo zápis, ktorý cituje osoba aj daný rodič.
  Bez takého zápisu je stav OVERIŤ. Nástroj doklad vypíše.
- Chýbajúca istota nie je „doc“: zhoda mena so zápisom alebo rodič v strome bez istoty väzby dá najviac OVERIŤ.
- Otvorená karta kandidátov k tej istej otázke zmení VYRIEŠENÁ na OVERIŤ. Uzavretá je len karta, ktorej Stav
  ZAČÍNA slovom „VYRIEŠENÉ“ (aj české „VYŘEŠENO“) alebo „doc“; „NEVYRIEŠENÉ“, „čiastočne vyriešené“, „doc?“
  a všetko ostatné je otvorená karta.

  python3 -I tools/uloha.py OSOBA UDALOST      UDALOST = krst | sobas | umrtie | rodicia
  python3 -I tools/uloha.py 12 krst
"""
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
DRUH = {"krst": "N", "sobas": "O", "umrtie": "Z"}
ZNAK = {"krst": r"^(\*|pokřt|pokrst|křest|krst)", "sobas": r"^(×|∞|sňat|sobáš)", "umrtie": r"^(†|zemř|zomr)"}
IST = {"krst": ("krest", "narozeni"), "sobas": ("snatek",), "umrtie": ("umrti",)}


def norm(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")


def karta_uzavreta(kst):
    """Stav karty kandidátov je uzavretý, len keď ZAČÍNA „VYRIEŠENÉ“ / „VYŘEŠENO“ alebo „doc“ (nie „doc?“).

    Hľadanie slova kdekoľvek v texte by za uzavretú bralo aj „NEVYRIEŠENÉ“ či „čiastočne vyriešené (otec áno, matka nie)“."""
    kst = kst.strip().lstrip("*_„\"( ")
    return bool(re.match(r"(?:VYRIEŠEN|VYŘEŠEN)", kst, re.I) or re.match(r"doc\b(?!\s*\?)", kst, re.I))


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in ("krst", "sobas", "umrtie", "rodicia"):
        sys.exit(__doc__)
    k, ud = int(sys.argv[1]), sys.argv[2]
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    P = ns["P"]
    if k not in P:
        sys.exit(f"osoba {k} neexistuje")
    p = P[k]
    zaz = {z.get("klic"): z for z in json.load(open(os.path.join(DATA, "zaznamy.json"), encoding="utf-8-sig"))}
    print(f"Osoba {k}: {p.get('n')} ({p.get('y', '')}), stav {p.get('st')}, istota {p.get('istota') or '–'}")
    mena = [p.get("n", ""), p.get("cz", "")] + list(p.get("varianty", []) or [])
    krstne = {norm(m.split()[0])[:4] for m in mena if m.split()}
    priezv = {norm(m.split()[-1])[:4] for m in mena if len(m.split()) > 1}

    stav, dovody = "OTVORENÁ", []
    ist = p.get("istota") or {}
    if ud == "rodicia":
        verdikty = []
        for r, kto in ((2 * k, "otec"), (2 * k + 1, "matka")):
            vazba = ist.get(kto)
            if r not in P:
                print(f"  {kto} {r}: v strome nie je")
                verdikty.append("chyba")
                continue
            st = P[r].get("st")
            if vazba == "doc" and st == "doc":
                v = "doložený"
            elif vazba is None and st == "doc":
                v = "overiť – chýba istota väzby (je rodič menovaný v zápise krstu alebo sobáša?)"
            else:
                v = f"neistý – väzba {vazba or 'bez istoty'}, osoba st={st}"
            print(f"  {kto} {r}: {P[r].get('n')} (st={st}, istota väzby={vazba or '–'}) → {v}")
            verdikty.append("doc" if v == "doložený" else ("overit" if v.startswith("overiť") else "neisty"))
            if v != "doložený":
                dovody.append(f"{kto}: {v.split(' (')[0]}")
        # doklad väzby: vlastný zápis osoby (krst, sobáš, úmrtie menuje rodičov) alebo zápis citovaný osobou aj rodičom
        moje = [r for r in (p.get("r") or []) if r in zaz]
        vlastne = []
        for r in moje:
            t = norm(zaz[r].get("nazev", "") + " " + r)
            if zaz[r].get("druh") in ("N", "O", "Z") and any(k_ in t for k_ in krstne) and any(p_ in t for p_ in priezv):
                vlastne.append(r)
        doklady = {}
        for r, kto in ((2 * k, "otec"), (2 * k + 1, "matka")):
            spolocne = [x for x in moje if x in ((P.get(r) or {}).get("r") or [])]
            doklady[kto] = vlastne + [x for x in spolocne if x not in vlastne]
        if all(v == "doc" for v in verdikty):
            if all(doklady.values()):
                stav = "VYRIEŠENÁ"
            else:
                stav = "OVERIŤ"
                for kto, d in doklady.items():
                    if not d:
                        dovody.append(f"{kto}: istota = doc, ale žiadny zápis to nedokladá (vlastný krst, sobáš či úmrtie "
                                      "osoby v r, alebo zápis citovaný osobou aj rodičom) – doplň odkaz na doklad")
        elif all(v in ("doc", "overit") for v in verdikty):
            stav = "OVERIŤ"
        elif any(v != "chyba" for v in verdikty):
            stav = "ČIASTOČNE HOTOVÁ"
        if stav in ("VYRIEŠENÁ", "OVERIŤ"):
            for r in dict.fromkeys(doklady["otec"] + doklady["matka"]):
                z = zaz[r]
                print(f"  doklad{'' if stav == 'VYRIEŠENÁ' else '?'} {r}: {z.get('datum')} – {z.get('nazev')}")
    else:
        fakty = [f for f in p.get("f", []) if re.search(ZNAK[ud], f.strip(), re.I)]
        for f in fakty:
            print("  fakt:", f[:220])
        vlastne = []
        for r in p.get("r", []):
            z = zaz.get(r)
            if z and z.get("druh") == DRUH[ud]:
                t = norm(z.get("nazev", "") + " " + r)
                moj = any(k_ in t for k_ in krstne) and any(p_ in t for p_ in priezv)
                print(f"  zápis {'(vlastný?) ' if moj else '(iný?)    '}{r}: {z.get('datum')} – {z.get('nazev')}")
                if moj:
                    vlastne.append(r)
        h = next((ist[c] for c in IST[ud] if c in ist), None)
        if h == "doc" and vlastne:
            stav = "VYRIEŠENÁ"
            print(f"  doklad: {', '.join(vlastne)}")
        elif h == "doc":
            stav = "OVERIŤ"
            dovody.append("istota = doc, ale bez vlastného zápisu daného druhu v r – doplniť odkaz na doklad")
        elif h is None and vlastne:
            stav = "OVERIŤ"
            dovody.append(f"chýba istota; zhoda mena so zápisom {', '.join(vlastne)} – over, či je naozaj tejto osoby; "
                          f"ak áno, zapíš istota=dict({IST[ud][0]}=…)")
        elif h in ("prob", "fam", "mh") or fakty:          # „unk“ = nevieme → ostáva OTVORENÁ
            stav = "ČIASTOČNE HOTOVÁ (kandidát / údaj bez vlastného zápisu)"
        if h:
            dovody.append(f"istota[{ud}] = {h}")

    # karta kandidátov
    karty = open(os.path.join(DATA, "kandidati.md"), encoding="utf-8").read() if os.path.exists(os.path.join(DATA, "kandidati.md")) else ""
    tema = {"rodicia": r"otec|matk|rodi|ktor[áý]|kter[áý]|pôvod|původ|syn |dc[eé]r",
            "krst": r"krst|křest|křt|narod|pôvod|původ",
            "sobas": r"sobáš|sňat|svadb|svatb|manžel", "umrtie": r"úmrt|zomr|zemř"}[ud]
    for blok in re.split(r"\n(?=## )", karty):
        nadpis = blok.split("\n", 1)[0]
        if re.search(rf"\({k}\)", nadpis):
            print(f"  KARTA: {nadpis}")
            prip = re.search(r"\*\*Pr[íi]pad:\*\*\s*`?([\w.-]+)`?", blok)
            if prip:   # prípad s výskytmi osôb v zápisoch (tools/pripad.py) – len informácia, stav úlohy nemení
                pid, kid = prip.group(1), (re.match(r"## (K\d+)", nadpis) or [None, None])[1]
                pp = os.path.join(DATA, "pripady", pid + ".json")
                if not os.path.exists(pp):
                    print(f"    ⚠ prípad {pid}: súbor data/pripady/{pid}.json neexistuje")
                else:
                    try:
                        pd = json.load(open(pp, encoding="utf-8-sig"))
                        if not isinstance(pd, dict) or pd.get("id") != pid or pd.get("karta") != kid:
                            print(f"    ⚠ prípad {pid}: súbor neukazuje späť na kartu {kid} (pole id / karta)")
                    except ValueError as e:
                        print(f"    ⚠ prípad {pid}: data/pripady/{pid}.json sa nedá prečítať ({e})")
                    print(f"    prípad: {pid} → python3 -I tools/pripad.py prehlad {pid}")
            for riadok in blok.splitlines():
                if ("Zamietnut" in riadok or "Zamítnut" in riadok) \
                        and not riadok.split(":", 1)[-1].strip(" *").startswith("–"):
                    print("   ", riadok.strip()[:250])
                    dovody.append("pozri zamietnuté hypotézy na karte")
            m = re.search(r"\*\*Stav:\*\*\s*(.+)", blok)
            kst = m.group(1).strip() if m else ""
            if kst:
                print(f"    stav karty: {kst[:160]}")
            vseobecna = not re.search(r"otec|matk|rodi|ktor[áý]|kter[áý]|krst|křest|křt|narod|sobáš|sňat|svadb|svatb|úmrt|"
                                      r"zomr|zemř|pôvod|původ", nadpis, re.I)
            if (vseobecna or re.search(tema, nadpis, re.I)) and kst and not karta_uzavreta(kst):
                if stav == "VYRIEŠENÁ":
                    stav = "OVERIŤ"
                dovody.append(f"karta k tejto otázke nie je uzavretá ({kst[:60]})")
    # evidencia rozsahov
    roz = os.path.join(DATA, "rozsahy.jsonl")
    if os.path.exists(roz):
        for l in open(roz, encoding="utf-8"):
            if not l.strip():
                continue
            e = json.loads(l)
            if re.search(rf"\({k}\)", e.get("hladane", "")):
                print(f"  rozsah: {e.get('svazok')} sn. {e.get('snimky')} [{e.get('roky')}] {e.get('typ')}"
                      f"{'/' + e['cast'] if e.get('cast') else ''} – {e.get('vysledok')} (#{e.get('dennik')})")
    # denník – posledné zmienky
    dp = os.path.join(DATA, "research_log.md")
    dennik = open(dp, encoding="utf-8").read().splitlines() if os.path.exists(dp) else []
    zmienky = [l for l in dennik if re.match(r"^\| \d+ \|", l) and re.search(rf"\({k}\)|osob[ay] {k}\b", l)]
    hlavicka = next((l for l in dennik if re.match(r"^\|\s*#\s*\|", l)), "")
    stlpce = [norm(s) for s in hlavicka.split("|")]
    i_vys = next((i for i, s in enumerate(stlpce) if "vysled" in s), 5)   # stĺpec „výsledek / výsledok“
    for l in zmienky[-6:]:
        bunky = l.split("|")
        text = re.sub(r"\s+", " ", bunky[i_vys] if len(bunky) > i_vys else "").strip()   # mimo f-reťazca (Python 3.9)
        print(f"  denník #{bunky[1].strip()}: {text[:200]}")
    # farnosti
    far = os.path.join(DATA, "farnosti.json")
    if os.path.exists(far):
        text = norm(" ".join(p.get("f", [])))
        for e in json.load(open(far, encoding="utf-8")):
            hlavne = norm(re.split(r"[ (,]", e["obec"])[0])
            if len(hlavne) >= 4 and re.search(r"\b" + re.escape(hlavne[:5]), text):   # od začiatku slova (nie „Strakonice“ → Trakovice)
                print(f"  farnosť: {e['obec']} ({e['obdobie']}) → {e['fara']}"
                      f"{'' if e.get('overene') else '  ⚠ NEOVERENÉ'} – {e.get('zdroj', '')[:120]}")
    print(f"STAV ÚLOHY: {stav}" + (f"  [{'; '.join(dovody)}]" if dovody else ""))


if __name__ == "__main__":
    import sys as _sys_utf8
    for _s in (_sys_utf8.stdout, _sys_utf8.stderr):   # UTF-8 výstup aj na Windows (konzola cp1252, -I ignoruje PYTHONUTF8)
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    main()
