"""Test tří upozornění v tools/kontrola.py: předek doložený přes slabší článek, sňatek jen s datem a jménem,
celý výčet s --vse. Vymyšlená rodina v dočasném projektu, nic nestahuje.

Z kořene repozitáře:
  python3 -I tests/kontrola/test_retez.py skills/rodokmen/tools/kontrola.py
"""
import os, shutil, subprocess, sys, tempfile

KONTROLA = os.path.abspath(sys.argv[1])
V = []


def kontrola(P, *volby, same={}):
    with tempfile.TemporaryDirectory(prefix="kontrola_retez_") as d:
        for s in ("data", "tools"):
            os.makedirs(os.path.join(d, s))
        shutil.copy(KONTROLA, os.path.join(d, "tools", "kontrola.py"))
        with open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8") as f:
            f.write(f"P = {P!r}\nSAME = {same!r}\n")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "kontrola.py"), *volby],
                           capture_output=True, text=True, encoding="utf-8")
        return r.stdout + r.stderr


def check(nazev, ok, detail=""):
    V.append(bool(ok))
    print(("OK   " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


def osoba(n, st="doc", f=(), note=""):
    return dict(n=n, y="1700–1760", st=st, f=list(f), r=[], note=note)


RETEZ = {1: osoba("Jan Novák"), 2: osoba("Petr Novák"), 4: osoba("Josef Novák", "prob"), 8: osoba("Karel Novák"),
         9: osoba("Anna Malá", note="napojení pravděpodobné, vede přes 4"), 16: osoba("Václav Novák")}
v = kontrola(RETEZ)
check("předci nad pravděpodobným článkem jsou v jednom upozornění", "2 předků je doc" in v and "přes 4 (Josef Novák, prob): 8, 16" in v, v)
v = kontrola({**RETEZ, 8: dict(osoba("Karel Novák"), note="povoláním pravděpodobně kovář")})
check("nejisté povolání není nejistá vazba", "přes 4 (Josef Novák, prob): 8, 16" in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák"), 3: osoba("Marie Malá", "prob"), 4: osoba("Josef Novák")}, same={6: 4})
check("slabší článek i přes druhé místo ve stromu", "přes 3 (Marie Malá, prob): 4 (jako 6)" in v, v)
check("bez slabšího článku nic nehlásí", "slabší článek" not in kontrola({**RETEZ, 4: osoba("Josef Novák")}))

v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× květen 1789 Marie Malá"]), 3: osoba("Marie Malá")})
check("sňatek bez místa: měsíc není místo", "bez čárky" not in v and "není v mista.json" not in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× asi 1789, Anna Tichá (1. manželka)", "× 1792, Marie Malá"]),
              3: osoba("Marie Malá")})
check("čárka hned za datem: jméno první manželky není místo", "není v mista.json" not in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× 1849, Řetová, Marie Malá"]), 3: osoba("Marie Malá")})
check("neznámá obec za čárkou se hlásí", "není v mista.json" in v and "Řetová" in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× květen 1789 Holice Marie Malá"]), 3: osoba("Marie Malá")})
check("sňatek s místem se hlásí dál", "… Holice, Marie Malá“" in v, v)

MNOHO = {1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=[f"* {1700 + i} Holice tuberkulóza" for i in range(7)])}
check("výčet se bez --vse zkrátí", kontrola(MNOHO).count("Holice, tuberkulóza") == 5 and "1706 Holice" not in kontrola(MNOHO))
v = kontrola(MNOHO, "--vse")
check("--vse vypíše celý výčet", v.count("Holice, tuberkulóza") == 7, v)

print(f"\n{sum(V)} z {len(V)} správně")
sys.exit(0 if all(V) else 1)
