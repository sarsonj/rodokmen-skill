"""Test roků osob pro přehledy (pole „y“ v data/osoby.py → „years“ na webu a ve vějíři).

Ověří, že odhad „asi“ zůstane vidět i u tvaru „* asi 1700“ (dřív se z něj stalo přesné „* 1700“, tedy
odhad vypadal jako doložený rok) a že tvar „* asi 1633 – † 1716“ neztratí rok úmrtí.
Jen standardní knihovna.  Z kořene repozitáře:  python3 -I tests/roky/test_roky.py
"""
import os, sys

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.join(KOREN, "skills", "rodokmen", "tools")
sys.path.insert(0, TOOLS)

def nacti(jmeno):
    """Jen funkce years() z nástroje – fan_chart.py při načtení čte data projektu, proto ne celý modul."""
    import ast, re, types
    zdroj = open(os.path.join(TOOLS, jmeno + ".py"), encoding="utf-8").read()
    fn = next(n for n in ast.parse(zdroj).body if isinstance(n, ast.FunctionDef) and n.name == "years")
    ns = {"re": re}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), jmeno, "exec"), ns)
    return types.SimpleNamespace(years=ns["years"])

PRIKLADY = [
    ("* 1895", "* 1895"),
    ("1890–1944", "1890–1944"),
    ("asi 1720–1785", "≈1720–1785"),
    ("1680 – před 1740", "1680–před 1740"),
    ("† 1940", "† 1940"),
    ("", ""),
    ("* asi 1700", "* ≈1700"),                 # dřív „* 1700“
    ("* asi 1652–1657", "* ≈1652"),            # rozmezí narození, ne délka života
    ("* asi 1633 – † 1716", "≈1633–1716"),     # dřív „* 1633“ (úmrtí se ztratilo)
    ("* 1707 – † 1780", "1707–1780"),
    ("1707–před 1753", "1707–před 1753"),
    ("* 1700 – †", "* 1700"),                  # úmrtí bez roku: zůstane značka narození, obě kopie stejně
    ("* 1700 – † ?", "* 1700"),
    ("* ? – po 1750", "žil 1750"),             # dřív „* 1750“: rok, kdy žil, vypadal jako narození
    ("* ? – před 1750", "† před 1750"),
    ("* ? – 1810/1815", "† 1815"),
    ("~1730 – 1800", "≈1730–1800"),            # odhad nesmí vypadat jako doložený rok
    ("* nejspíš 1760", "* ≈1760"),
    ("1750 (?) – 1820", "1750?–1820"),
    ("před 1740 – 1790", "před 1740–1790"),
    ("žil 1718", "žil 1718"),                  # dřív „1718“ a „1724–1728“: vypadalo to jako narození a úmrtí
    ("doložen 1724–1728", "žil 1724–1728"),
    ("zmiňována 1651", "žil 1651"),
]

chyby = 0
for modul in ("export_web", "fan_chart"):
    m = nacti(modul)
    for vstup, cekam in PRIKLADY:
        dostal = m.years(vstup)
        ok = dostal == cekam
        chyby += not ok
        print(("OK   " if ok else "CHYBA ") + f"{modul}.years({vstup!r}) = {dostal!r}" + ("" if ok else f", čekám {cekam!r}"))
print("\nVšechno prošlo." if not chyby else f"\n{chyby} CHYB")
sys.exit(1 if chyby else 0)
