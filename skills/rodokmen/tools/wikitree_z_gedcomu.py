#!/usr/bin/env python3
"""WikiTree ID z GEDCOMu exportovaného z WikiTree -> data/wikitree_ids.py (volitelné, jen na přání uživatele).

Použití (z kořene projektu):
  wikitree_z_gedcomu.py <soubor.ged> [--dry-run] [--include-living]
        -> doplní do data/wikitree_ids.py mapování (jméno, příjmení, datum narození) -> WikiTree ID.
  --dry-run          jen vypíše, co by doplnil; nic nezapíše
  --include-living   zapíše i potenciálně žijící osoby (narození po 1925 nebo bez data, bez úmrtí);
                     jen s výslovným souhlasem uživatele (reference/soukromi.md)

WikiTree ID (tvar Prijmeni-1234) hledá v REFN, _WTID, _UID a v odkazu WWW/URL na profil. Nic nestahuje.
data/osoby.py nemění. Existující záznamy v data/wikitree_ids.py nepřepisuje, jen doplňuje; rozpor (stejná osoba,
jiné ID) vypíše. Postup a pravidla: reference/wikitree.md.
"""
import os, re, sys, unicodedata
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROK_ZIJICI = 1925   # narozen později a bez úmrtí -> potenciálně žijící
VYSTUP = os.path.join("data", "wikitree_ids.py")
ID_RE = re.compile(r"^[^\W\d_](?:[^\W\d]|[ '_-])*-\d+$")   # Novak-1234, Van_Buren-12, O'Brien-7
MESICE = {m: i for i, m in enumerate(("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"), 1)}


def je_wikitree_id(s):
    return bool(s) and bool(ID_RE.match(s.strip()))


def odkaz(wid):
    """WikiTree ID jako odkaz v Markdownu: „Novak-1“ -> „[Novak-1](https://www.wikitree.com/wiki/Novak-1)“."""
    return f"[{wid}](https://www.wikitree.com/wiki/{wid.strip().replace(' ', '_')})" if je_wikitree_id(wid) else wid or "?"


def normalize_date(s):
    """Datum z GEDCOMu, WikiTree API nebo česky -> RRRR-MM-DD / RRRR-MM / RRRR; neznámé -> "".

    „12. 3. 1852“, „12 MAR 1852“, „ABT 1852“, „asi 1852“, „1852-03-12“, „1852-00-00“ (API: neznámý měsíc a den)."""
    s = (s or "").strip()
    if not s or s.startswith("0000"):
        return ""
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        r, mes, den = m.groups()
        return r if mes == "00" else f"{r}-{mes}" if den == "00" else s
    m = re.search(r"\b(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})\b", s)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    for m in re.finditer(r"\b(?:(\d{1,2})\s+)?([A-Za-z]{3})[A-Za-z]*\.?\s+(\d{4})\b", s):
        if m.group(2).upper() in MESICE:
            mes = f"{m.group(3)}-{MESICE[m.group(2).upper()]:02d}"
            return f"{mes}-{int(m.group(1)):02d}" if m.group(1) else mes
    m = re.search(r"\b(\d{4})\b", s)
    return m.group(1) if m else ""


def rok(datum):
    m = re.match(r"\d{4}", datum or "")
    return int(m.group()) if m else None


def bez_diakritiky(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).casefold()


def _id_z_hodnoty(tag, hodnota):
    hodnota = hodnota.strip()
    if tag in ("WWW", "URL", "_URL"):
        m = re.search(r"wikitree\.com/wiki/(?:Profile:)?([^\s/?#]+)", hodnota, re.I)
        hodnota = m.group(1) if m else ""
    return hodnota if je_wikitree_id(hodnota) else ""


def parse_gedcom(path):
    """Osoby z GEDCOMu: [dict(ged, jmeno, prijmeni, narozeni, umrti, zemrel, wikitree_id, zijici)].

    `zijici` = potenciálně žijící: bez úmrtí (DEAT ani datum) a narozen po 1925 nebo bez data narození."""
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        radky = f.read().splitlines()
    osoby, o, udalost = [], None, None
    for radek in radky:
        m = re.match(r"\s*(\d+)\s+(@[^@]+@\s+)?(\S+)\s?(.*)$", radek)
        if not m:
            continue
        uroven, xref, tag, hodnota = int(m.group(1)), (m.group(2) or "").strip(), m.group(3).upper(), m.group(4)
        if uroven == 0:
            o = dict(ged=xref, jmeno="", prijmeni="", narozeni="", umrti="", zemrel=False, wikitree_id="") \
                if tag == "INDI" else None
            if o is not None:
                osoby.append(o)
            udalost = None
            continue
        if o is None:
            continue
        if uroven == 1:
            udalost = tag
            if tag == "NAME" and not (o["jmeno"] or o["prijmeni"]):
                cast = re.match(r"([^/]*)/([^/]*)/?", hodnota)
                if cast:
                    o["jmeno"], o["prijmeni"] = cast.group(1).strip(), cast.group(2).strip()
                else:
                    o["jmeno"] = hodnota.strip()
            elif tag == "DEAT":
                o["zemrel"] = True
            elif tag in ("REFN", "_WTID", "_UID", "WWW", "URL", "_URL") and not o["wikitree_id"]:
                o["wikitree_id"] = _id_z_hodnoty(tag, hodnota)
        elif uroven == 2 and tag == "DATE":
            if udalost == "BIRT" and not o["narozeni"]:
                o["narozeni"] = normalize_date(hodnota)
            elif udalost == "DEAT":
                o["umrti"] = normalize_date(hodnota)
        elif uroven == 2 and tag in ("GIVN", "SURN") and udalost == "NAME":
            klic = "jmeno" if tag == "GIVN" else "prijmeni"
            o[klic] = o[klic] or hodnota.strip()
    for o in osoby:
        r = rok(o["narozeni"])
        o["zijici"] = not o["zemrel"] and (r is None or r > ROK_ZIJICI)
    return osoby


def nacti_py(path):
    """Jmenný prostor datového souboru v Pythonu (data/osoby.py, data/wikitree_ids.py)."""
    ns = {}
    with open(path, encoding="utf-8-sig") as f:
        exec(f.read(), ns)
    return ns


def nacti_mapovani(path=VYSTUP):
    return dict(nacti_py(path).get("WIKITREE", {})) if os.path.exists(path) else {}


def uloz_mapovani(mapovani, path=VYSTUP):
    radky = ["# WikiTree ID předků: (jméno, příjmení, datum narození) -> WikiTree ID.",
             "# Doplňuje tools/wikitree_z_gedcomu.py (reference/wikitree.md); data/osoby.py se tím nemění.",
             "WIKITREE = {"]
    for klic in sorted(mapovani, key=lambda k: (bez_diakritiky(k[1]), bez_diakritiky(k[0]), k[2])):
        radky.append(f"    {klic!r}: {mapovani[klic]!r},")
    radky.append("}")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(radky) + "\n")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 1
    soubor = [a for a in argv if not a.startswith("--")]
    nezname = [a for a in argv if a.startswith("--") and a not in ("--dry-run", "--include-living")]
    if len(soubor) != 1 or nezname:
        print(f"CHYBA: zadejte jeden soubor .ged{' (neznámé: ' + ', '.join(nezname) + ')' if nezname else ''}", file=sys.stderr)
        return 1
    dry, zive = "--dry-run" in argv, "--include-living" in argv
    if not os.path.isdir("data"):
        print("CHYBA: spusťte z kořene projektu (chybí složka data/)", file=sys.stderr)
        return 1
    osoby = parse_gedcom(soubor[0])
    mapovani = nacti_mapovani()
    nove, rozpory, preskoceno, bez_id = {}, [], [], 0
    for o in osoby:
        if not o["wikitree_id"]:
            bez_id += 1
            continue
        if o["zijici"] and not zive:
            preskoceno.append(o)
            continue
        klic = (o["jmeno"], o["prijmeni"], o["narozeni"])
        stare = mapovani.get(klic, nove.get(klic))
        if stare is None:
            nove[klic] = o["wikitree_id"]
        elif stare != o["wikitree_id"]:
            rozpory.append((klic, stare, o["wikitree_id"]))
    print(f"GEDCOM: {len(osoby)} osob, s WikiTree ID {len(osoby) - bez_id}, v {VYSTUP} už {len(mapovani)}")
    for (j, p, d), wid in sorted(nove.items(), key=lambda x: x[1]):
        print(f"  + {odkaz(wid)} {j} {p}{', * ' + d if d else ''}")
    for (j, p, d), stare, wid in rozpory:
        print(f"  ROZPOR {j} {p} * {d or '?'}: v souboru {odkaz(stare)}, v GEDCOMu {odkaz(wid)} – nechávám {stare}, rozhodněte ručně")
    if preskoceno:
        print(f"  Přeskočeno {len(preskoceno)} potenciálně žijících (narození po {ROK_ZIJICI} nebo neznámé, bez úmrtí)"
              " – zapíše je jen --include-living se souhlasem")
    if dry:
        print(f"--dry-run: nic nezapsáno (doplnilo by se {len(nove)})")
    elif nove:
        mapovani.update(nove)
        uloz_mapovani(mapovani)
        print(f"Doplněno {len(nove)} do {VYSTUP}")
    else:
        print("Nic nového k doplnění")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
