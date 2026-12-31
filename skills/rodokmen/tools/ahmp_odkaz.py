#!/usr/bin/env python3
"""AHMP: převod starých odkazů na snímky na nový tvar (od 12. 12. 2026 archiv hlásí „zastaralý způsob odkazování“).
Starý tvar:  https://digi.ahmp.cz/pragapublica/permalink?xid=<KNIHA>&scan=<pořadí>   (i katalog.ahmp.cz)
Nový tvar:   https://digi.ahmp.cz/pragapublica/permalink/<KNIHA>/<UUID snímku>        (bez snímku jen .../<KNIHA>)
UUID snímku nejde odvodit z pořadí; bere se z mapy JSON {xid: {pořadí: uuid}} (u knihy se bere z rozbalovacího seznamu
čísel snímků v prohlížečce, hodnoty „<pořadí> <uuid>“ – viz reference/portaly.md, AHMP). Velikost písmen ve jméně knihy
zůstává, jak byla ve starém odkazu (některé knihy archiv přijme jen malými písmeny); UUID snímku je malými písmeny.
Použití: ahmp_odkaz.py MAPA.json SOUBOR [SOUBOR…] [--zapis]
  bez --zapis jen vypíše, co by převedl a co ne (kniha nebo snímek v mapě chybí – odkaz zůstane beze změny).
"""
import json, os, re, sys
from urllib.parse import parse_qs

# Každý odkaz starého tvaru; parametry se čtou odděleně (pořadí, další parametry, velikost písmen hostu nevadí).
STARY = re.compile(r"https?://(?:digi|katalog)\.ahmp\.cz/pragapublica/permalink\?[^\s\"'<>)\]#]*", re.I)
XID = re.compile(r"[0-9A-Fa-f]{32}")
UUID = re.compile(r"[0-9a-f]{8}-?(?:[0-9a-f]{4}-?){3}[0-9a-f]{12}")
NOVY = "https://digi.ahmp.cz/pragapublica/permalink/"


def normalizuj_mapu(data):
    """Mapa {xid: {pořadí: uuid}} s klíči velkými písmeny, pořadím bez nul na začátku a uuid malými písmeny.
    Špatný xid, pořadí nebo uuid ukončí nástroj hláškou (jinak by vznikl rozbitý odkaz)."""
    mapa = {}
    for xid, snimky in data.items():
        if not XID.fullmatch(xid):
            sys.exit(f"Mapa: klíč knihy „{xid}“ není 32místné šestnáctkové číslo (xid).")
        for n, u in snimky.items():
            if not str(n).isdigit() or not UUID.fullmatch(str(u).lower()):
                sys.exit(f"Mapa: kniha {xid}, snímek „{n}“ → „{u}“: čekám číslo snímku a UUID snímku.")
            mapa.setdefault(xid.upper(), {})[str(int(n))] = str(u).lower()
    return mapa


def nacti_mapu(cesta):
    with open(cesta, encoding="utf-8-sig") as f:
        return normalizuj_mapu(json.load(f))


def novy_odkaz(xid, scan, mapa):
    """Nový odkaz, nebo None (snímek nebo kniha v mapě chybí). Bez čísla snímku vrací odkaz na celou knihu."""
    if scan is None:
        return NOVY + xid
    uuid = mapa.get(xid.upper(), {}).get(str(int(scan)))
    return f"{NOVY}{xid}/{uuid}" if uuid else None


def rozloz(odkaz):
    """(xid, scan) z odkazu starého tvaru, nebo None, když parametry nejsou přesně xid a volitelně číselný scan."""
    q = parse_qs(odkaz.split("?", 1)[1].replace("&amp;", "&"), keep_blank_values=True)
    if set(q) - {"xid", "scan"} or len(q.get("xid", [])) != 1 or len(q.get("scan", [])) > 1:
        return None
    xid, scan = q["xid"][0], (q.get("scan") or [None])[0]
    if not XID.fullmatch(xid) or (scan is not None and not scan.isdigit()):
        return None
    return xid, scan


def preved(text, mapa):
    """(nový text, počet převedených, seznam nepřevedených starých odkazů)."""
    nepreved, pocet = [], [0]

    def nahrad(m):
        casti = rozloz(m.group(0))
        n = novy_odkaz(*casti, mapa) if casti else None
        if n is None:
            nepreved.append(m.group(0)); return m.group(0)
        pocet[0] += 1; return n
    return STARY.sub(nahrad, text), pocet[0], nepreved


def main(argv):
    zapis = "--zapis" in argv
    arg = [a for a in argv if a != "--zapis"]
    if len(arg) < 2 or arg[0] in ("-h", "--help"):
        sys.exit(__doc__.strip())
    mapa = nacti_mapu(arg[0])
    celkem = 0
    for cesta in arg[1:]:
        with open(cesta, encoding="utf-8", newline="") as f:
            text = f.read()
        novy, pocet, nepreved = preved(text, mapa)
        celkem += pocet
        print(f"{cesta}: převedeno {pocet}, nepřevedeno {len(nepreved)}" + ("" if zapis else " (bez --zapis nic neměním)"))
        for o in nepreved:
            print("   nepřevedeno:", o)
        if zapis and pocet:
            if os.path.islink(cesta):
                print("   přeskočeno (symbolický odkaz)")
                continue
            tmp = f"{cesta}.{os.getpid()}.tmp"   # zápis do dočasného souboru a přejmenování: přerušení nezničí původní soubor
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(novy)
            os.replace(tmp, cesta)
    print(f"Celkem převedeno {celkem}.")


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
