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
import json, re, sys

STARY = re.compile(r"https?://(?:digi|katalog)\.ahmp\.cz/pragapublica/permalink\?xid=([0-9A-Fa-f]{32})(?:&(?:amp;)?scan=(\d+))?")
NOVY = "https://digi.ahmp.cz/pragapublica/permalink/"


def nacti_mapu(cesta):
    with open(cesta, encoding="utf-8") as f:
        return {k.upper(): {str(n): u.lower() for n, u in v.items()} for k, v in json.load(f).items()}


def novy_odkaz(xid, scan, mapa):
    """Nový odkaz, nebo None (snímek nebo kniha v mapě chybí). Bez čísla snímku vrací odkaz na celou knihu."""
    if scan is None:
        return NOVY + xid
    uuid = mapa.get(xid.upper(), {}).get(str(int(scan)))
    return f"{NOVY}{xid}/{uuid}" if uuid else None


def preved(text, mapa):
    """(nový text, počet převedených, seznam nepřevedených starých odkazů)."""
    nepreved, pocet = [], [0]

    def nahrad(m):
        n = novy_odkaz(m.group(1), m.group(2), mapa)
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
            with open(cesta, "w", encoding="utf-8", newline="") as f:
                f.write(novy)
    print(f"Celkem převedeno {celkem}.")


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
