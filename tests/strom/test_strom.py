"""Data pro záložku Strom a pohled „V čase“ (export_web.py: tree_data, parse_date, parse_years, fact_event).

Spuštění z kořene repozitáře: python3 tests/strom/test_strom.py
"""
import ast, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "skills", "rodokmen", "tools", "export_web.py")
CHCI = {"SIDE_VZTAH", "tree_data", "_DATE_FULL", "_DATE_MY", "_DATE_Y", "_QUAL", "_MONTHS", "parse_date", "_clean",
        "parse_years", "_EV_SYM", "fact_event"}
ns = {"re": re, "slugify": lambda s: s.lower().replace(" ", "-")}
for uzel in ast.parse(open(SRC, encoding="utf-8").read()).body:   # jen potřebné funkce, export se nespustí
    jmena = {uzel.name} if isinstance(uzel, ast.FunctionDef) else \
        {t.id for t in uzel.targets if isinstance(t, ast.Name)} if isinstance(uzel, ast.Assign) else set()
    if jmena & CHCI:
        exec(compile(ast.Module([uzel], []), SRC, "exec"), ns)

chyby = 0


def over(co, je, ma):
    global chyby
    if je != ma:
        chyby += 1
        print(f"CHYBA {co}: {je!r}, čekal jsem {ma!r}")


def datum(t):
    return ns["_clean"](ns["parse_date"](t))


over("celé datum", datum("17. 10. 1828 Holice"), dict(y=1828, m=10, d=17))
over("asi", datum("asi 1799"), dict(y=1799, q="asi"))
over("číslo domu není rok", datum("bydlel v čp. 1650"), None)
over("rozmezí", datum("1781–1783"), dict(y=1781, y2=1783, q="mezi"))
over("roky", ns["parse_years"]("1746–1825"), (dict(y=1746), dict(y=1825), None))
over("po = ještě žil", ns["parse_years"]("– po 1921"), (None, None, dict(y=1921, q="po")))
over("fakt o jiném člověku", ns["fact_event"]("1. manžel Jan († před 1864)"), None)


def osoba(k, jmeno, otec=None, matka=None, partner=None, sex="M"):
    return dict(k=k, name=jmeno, y="", st="fam", sex=sex, rel="", lineSlug="", facts=[], note="", records=[],
                father=otec, mother=matka, spouse=partner)


slugs = {1: "syn", 2: "otec", 3: "matka"}
people = dict(syn=osoba(1, "Syn", "otec", "matka"), otec=osoba(2, "Otec", partner="matka"),
              matka=osoba(3, "Matka", partner="otec", sex="F"))
side = [dict(k=1, n="Bratr", vztah="sourozenec"), dict(k=2, n="Druhá Žena", vztah="manzel", sex="F"),
        dict(k=2, n="Dcera", vztah="dite", sex="F"), dict(k=2, n="Bez vztahu")]
strom = ns["tree_data"]({1: 0, 2: 0, 3: 0}, side, slugs, people, {})
uzly = {n["id"]: n for n in strom["nodes"]}
over("kořen", strom["root"], "syn")
over("sourozenec má stejné rodiče", uzly["bratr"]["p"], ["otec", "matka"])
over("dítě předka", uzly["dcera"]["p"], ["otec", "matka"])
over("další manželka je u předka", uzly["otec"]["sp"], ["matka", "druhá-žena"])
over("příbuzný bez vztahu ve stromu není", len(uzly), 6)
print("strom: v pořádku" if not chyby else f"strom: {chyby} chyb")
sys.exit(1 if chyby else 0)
