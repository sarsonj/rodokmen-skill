"""Test kontrol v tools/kontrola.py: odhad pohlaví podle jména (prohozený otec a matka), osoba zapsaná dvakrát,
alias SAME ukazující na předka, schválené předky bez obce na mapě a čísla popisná se zdrojem v závorce.

Z kořene repozitáře:
  python3 -I tests/kontrola/test_pohlavi.py skills/rodokmen/tools/kontrola.py
"""
import importlib.util, json, os, shutil, subprocess, sys, tempfile

KONTROLA = os.path.abspath(sys.argv[1])
spec = importlib.util.spec_from_file_location("kontrola", KONTROLA)
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
V = []


def check(nazev, ok, detail=""):
    V.append(bool(ok))
    print(("OK   " if ok else "CHYBA ") + nazev + ("" if ok or not detail else f"\n    {detail}"))


PRIPADY = [
    ("Anna Nováková", True), ("Marie", True), ("Kateřina Dvořáková (?)", True), ("Elisabeth Weber", True), ("Mirka Nováková", True),
    ("Hedwig Weber", True), ("Theres Huber", True), ("Hildegard Maier", True), ("Judit Kovács", True), ("Ester Nová", True),
    ("Karin Berg", True), ("Nikola Nováková", True),
    ("Jan Novák", False), ("Jiří", False), ("Matěj Píček", False), ("Kuba Novák", False), ("Ota Novák", False),
    ("Franta Dvořák", False), ("Jarda Malý", False), ("Uwe Schmidt", False),
    ("Nikola Tesla", None), ("Andrea Rossi", None), ("Jan Nováková", None), ("Ota Nováková", None),
    ("otec neuveden", None), ("matka neuvedena", None), ("N. N.", None), ("", None), ("? Novák", None),
    ("Vrba (křestní jméno nečteno)", None), ("Svoboda (křestní jméno neznámé)", None),
    ("Anna Malá (druhé křestní jméno Marie)", True), ("Anna Malá (druhé křestní jméno nečteno)", True),
]
chyby = [(j, ocek, k.vypada_na_zenu(j)) for j, ocek in PRIPADY if k.vypada_na_zenu(j) is not ocek]
for j, ocek, dost in chyby:
    check(f"vypada_na_zenu({j!r})", False, f"čekáno {ocek}, je {dost}")
check(f"vypada_na_zenu: {len(PRIPADY) - len(chyby)} z {len(PRIPADY)} jmen", not chyby)

for nazev, zdroj, cekam in (
        ("dvakrát stejné číslo osoby", "P = {\n    1: dict(n='A'),\n    2: dict(n='B'),\n    2: dict(n='C'),\n}\n", [2]),
        ("zavírací závorka s odsazením nevadí", "P = {\n    1: dict(n='A', f=['x'],\n    ),\n    2: dict(n='B'),\n}\nLINES = {\n    8: 1,\n}\n", []),
        ("vícerádkový text s číslem a dvojtečkou nevadí", "P = {1: dict(n='A', pozn='''\n    1850: koupil\n    1850: prodal''')}\n", []),
        ("dvojice v jednom řádku", "P = {1: dict(n='A'), 1: dict(n='B')}\n", [1]),
        ("dvojice od levého okraje", "P = {\n3: dict(n='A'),\n3: dict(n='B'),\n}\n", [3])):
    check(f"dvojita_cisla: {nazev}", k.dvojita_cisla(zdroj) == cekam, k.dvojita_cisla(zdroj))
check("je_predek: 1 je předek 6, 2 není předek 6", k.je_predek(1, 6) and k.je_predek(3, 6) and not k.je_predek(2, 6) and k.je_predek(5, 5))


def kontrola(P, SAME=None, web=None, zaznamy=(), prepisy=None):
    """Výstup kontrola.py nad dočasným projektem; kód ≠ 0 se vypíše jako „KÓD n“ na začátku."""
    d = tempfile.mkdtemp(prefix="kontrola_pohlavi_")
    try:
        os.makedirs(os.path.join(d, "data"))
        os.makedirs(os.path.join(d, "tools"))
        shutil.copy(KONTROLA, os.path.join(d, "tools", "kontrola.py"))
        zdroj = P if isinstance(P, str) else f"P = {P!r}\n"
        with open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8") as f:
            f.write(zdroj + f"SAME = {SAME or {}!r}\n")
        if web is not None:
            with open(os.path.join(d, "data", "web.json"), "w", encoding="utf-8") as f:
                f.write(web)
        zaz = [dict(klic=kl, druh="křest", datum="1900", nazev=kl, shrnuti=s, odkaz="https://example.org/x") for kl, s in zaznamy]
        with open(os.path.join(d, "data", "zaznamy.json"), "w", encoding="utf-8") as f:
            json.dump(zaz, f, ensure_ascii=False)
        with open(os.path.join(d, "data", "prepisy.json"), "w", encoding="utf-8") as f:
            json.dump(prepisy or {}, f, ensure_ascii=False)
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "kontrola.py")],
                           capture_output=True, text=True, encoding="utf-8")
        return f"KÓD {r.returncode}\n{r.stdout}{r.stderr}"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def osoba(n, *f, **kw):
    return dict(n=n, y="", st=kw.pop("st", "fam"), f=list(f), **kw)


# prohozené rodiče: sudé číslo je otec, liché matka
out = kontrola({1: osoba("Petr Novák"), 2: osoba("Anna Nováková"), 3: osoba("Jan Novák")})
check("prohozený otec a matka se hlásí", "jméno vypadá na ženu" in out and "jméno vypadá na muže" in out, out)
out = kontrola({1: osoba("Petr Novák"), 2: osoba("Jan Novák"), 3: osoba("Anna Nováková")})
check("správně seřazení rodiče bez upozornění", "vypadá na" not in out, out)
out = kontrola({1: osoba("Petr Novák"), 2: osoba("Nikola Tesla"), 3: osoba("Anna Nováková")})
check("jméno mužské i ženské bez -ová se nehlásí", "vypadá na" not in out, out)

# osoba dvakrát v osoby.py a alias na vlastního předka
out = kontrola("P = {\n    1: dict(n='Petr Novák', st='fam', f=[]),\n    2: dict(n='Jan Novák', st='fam', f=[]),\n    2: dict(n='Jan Malý', st='fam', f=[]),\n}\n")
check("osoba dvakrát v P je chyba", "KÓD 1" in out and "dvakrát" in out and "2" in out.split("dvakrát")[1][:80], out)
out = kontrola("P = {\n    1: dict(n='Petr Novák', st='fam', f=[]),\n    2: dict(n='Jan Novák', st='fam', f=[\n    ]),\n    3: dict(n='Anna Nováková', st='fam', f=[]),\n}\n")
check("odsazená zavírací závorka není dvojice", "dvakrát" not in out, out)
P3 = {1: osoba("Petr Novák"), 2: osoba("Jan Novák"), 3: osoba("Anna Nováková"), 4: osoba("Karel Novák"), 5: osoba("Eva Nová")}
out = kontrola(P3, SAME={4: 2})
check("alias na vlastního předka (2 je předek 4) je chyba", "KÓD 1" in out and "vlastním předkem" in out, out)
out = kontrola(P3, SAME={5: 3})
check("alias z jiné větve je v pořádku", "vlastním předkem" not in out, out)

# schválení předků bez obce na mapě
P_DOC = {1: osoba("Petr Novák", "* 1990 Praha", st="doc")}
P_DOC.update({7: osoba("Josef Kratochvíl", "* 1810 Neznámá Vesnice", st="doc")})
MAPA_BEZ = "mapa:"
out = kontrola(P_DOC)
check("předek bez obce na mapě se hlásí", MAPA_BEZ in out and "7 Josef Kratochvíl" in out, out)
out = kontrola(P_DOC, web='{"mapa_bez_obce_schvaleno": [7]}')
check("číslo v mapa_bez_obce_schvaleno upozornění vypne", "7 Josef Kratochvíl" not in out, out)
out = kontrola(P_DOC, web='{"mapa_bez_obce_schvaleno": ["7"]}')
check("číslo zapsané jako text „7“ se bere stejně", "7 Josef Kratochvíl" not in out, out)
out = kontrola(P_DOC, web='{"mapa_bez_obce_schvaleno": 7}')
check("mapa_bez_obce_schvaleno, které není seznam, je chyba místo pádu", "KÓD 1" in out and "má být seznam" in out and "Traceback" not in out, out)
out = kontrola(P_DOC, web='{"mapa_bez_obce_schvaleno": ["sedm"]}')
check("nečíselná položka je chyba", "KÓD 1" in out and "má to být číslo osoby" in out, out)

# čísla popisná: zdroj v závorce
ZAZ = [("krest", "Narozen v Holicích.")]
PRE = {"krest": {"orig": "[Dům] 1", "cs": ""}}


def cp(fakt):
    return kontrola({1: osoba("Jan Novák", fakt, st="doc", r=["krest"])}, zaznamy=ZAZ, prepisy=PRE)


for fakt, omluveno in (("Holice čp. 36 (podle stromu)", True), ("Holice čp. 36 (pozemková kniha)", True),
                       ("Holice čp. 36 (podle pozemkové knihy)", True), ("Holice čp. 36 (kronika obce)", True),
                       ("Holice čp. 36 (PK 12)", True), ("Holice čp. 36 (literatura)", True),
                       ("Holice čp. 36 (N 1780 sn. 5)", True),
                       ("Holice čp. 36 (matriční kniha to neuvádí)", False), ("Holice čp. 36 (z Hořic str. 3)", False),
                       ("Holice čp. 36 (mlýn)", False), ("Holice čp. 36", False)):
    out = cp(fakt)
    check(f"čp. {'se zdrojem' if omluveno else 'bez zdroje'}: {fakt!r}", ("čp. 36" in out and "není v žádném citovaném zápisu" in out) != omluveno, out)
sys.exit(0 if all(V) else 1)
