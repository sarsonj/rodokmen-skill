#!/usr/bin/env python3
"""Nejisté vazby podle dopadu: který pravděpodobný předek za sebou drží nejvíc dalších předků. Jen čte, bez sítě.

Použití (z kořene projektu):
  vazby.py          deset nejdůležitějších
  vazby.py --vse    všechny

Jde od výchozí osoby po doložených předcích (st "doc" a "fam") a u první nejisté osoby na cestě ("prob", "mh") se zastaví. Spočítá ji
a všechny předky za ní, ke kterým nevede jiná, doložená cesta. Ukáže-li se první v seznamu jako omyl,
odpadne největší kus rodokmenu. Co přesně je nejisté, říká poznámka osoby.
"""
import os, sys
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

NEJISTE = ("prob", "mh")
NEJVIC = 10


def vazby(P, SAME=None):
    """dict(celkem, dolozeno, seznam=[dict(k, pocet, dal)]): pocet = osoba a předci závislí na ní, dal = kolik z nich je také nejistých."""
    SAME = SAME or {}

    def osoba(k):
        videne = set()
        while k in SAME and k not in videne:
            videne.add(k)
            k = SAME[k]
        return k if k in P and P[k].get("st") != "unk" else None

    def rodice(k):
        return [r for r in (osoba(2 * k), osoba(2 * k + 1)) if r]

    def predci(zacatky, pres=lambda k: True):
        hotovo, zbyva = set(), list(zacatky)
        while zbyva:
            k = zbyva.pop()
            if k not in hotovo and pres(k):
                hotovo.add(k)
                zbyva += rodice(k)
        return hotovo

    def nejista(k):
        return P[k].get("st") in NEJISTE
    start = rodice(1)
    dolozeni = predci(start, lambda k: not nejista(k))
    prvni = {r for k in dolozeni | {1} for r in rodice(k) if nejista(r)}
    out = []
    for k in prvni:
        za = predci([k]) - dolozeni - {1}
        out.append(dict(k=k, pocet=len(za), dal=sum(nejista(x) for x in za if x != k)))
    out.sort(key=lambda x: (-x["pocet"], x["k"]))
    return dict(celkem=len(predci(start) - {1}), dolozeno=len(dolozeni - {1}), seznam=out)


def main(argv):
    if argv[:1] in (["-h"], ["--help"]):
        sys.exit(print(__doc__.strip()))
    root = os.environ.get("RODOKMEN_PROJEKT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ns = {}
    with open(os.path.join(root, "data", "osoby.py"), encoding="utf-8-sig") as f:
        exec(f.read(), ns)
    P = ns["P"]
    v = vazby(P, ns.get("SAME"))
    print(f"Doložená cesta vede k {v['dolozeno']} z {v['celkem']} předků. Nejistých vazeb na konci doložené cesty: {len(v['seznam'])}, "
          f"z toho na {sum(x['pocet'] > 1 for x in v['seznam'])} stojí i další předci.")
    for x in v["seznam"][:None if "--vse" in argv else NEJVIC]:
        p = P[x["k"]]
        print(f"\n{x['pocet']:>4}  {p.get('n', '')} ({x['k']}) {p.get('y', '')}" + (f", za ní dalších nejistých {x['dal']}" if x["dal"] else ""))
        if p.get("note"):
            print("      " + " ".join(str(p["note"]).split())[:220])


if __name__ == "__main__":
    main(sys.argv[1:])
