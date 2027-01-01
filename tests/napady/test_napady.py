"""Test tools/napady.py nad dočasným projektem: předek, který má jednoho rodiče neznámého, nesmí nástroj shodit.

Z kořene repozitáře:
  python3 -I tests/napady/test_napady.py skills/rodokmen
Nic nestahuje.
"""
import os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[-900:]}", flush=True)


def napady(P):
    d = tempfile.mkdtemp(prefix="napady_")
    try:
        shutil.copytree(os.path.join(SKILL, "tools"), os.path.join(d, "tools"))
        os.makedirs(os.path.join(d, "data"))
        with open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8") as f:
            f.write(f"P = {P!r}\nLINES = {{}}\nSIDE = []\nISSUES = []\nHYPOTEZY = []\nSAME = {{}}\n")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "napady.py")],
                           capture_output=True, text=True, encoding="utf-8", cwd=d)
        return r.returncode, r.stdout + r.stderr
    finally:
        shutil.rmtree(d, ignore_errors=True)


def osoby(svatba, matka=True):
    P = {1: dict(n="Petr Novák", f=["* 5. 5. 1900 Holice"]),
         2: dict(n="Jan Novák", f=["* 1. 6. 1870 Holice"]),
         4: dict(n="Josef Novák", f=["* 1. 1. 1840 Holice", f"× {svatba} Holice, Anna Malá"])}
    if matka:
        P[5] = dict(n="Anna Malá", f=["* 1. 1. 1845 Holice"])
    return P


for popis, svatba, oddil in (("svatba krátce před porodem", "1. 2. 1870", "Svatba na poslední chvíli"),
                             ("dítě před svatbou", "1. 2. 1871", "Dítě narozené před svatbou")):
    kod, out = napady(osoby(svatba))
    check(f"{popis}, oba rodiče", kod == 0 and oddil in out and "Anna Malá (5)" in out, out)
    kod, out = napady(osoby(svatba, matka=False))
    check(f"{popis}, matka v rodokmenu není", kod == 0 and oddil in out and "Josef Novák (4)" in out, out)

print(f"\n{sum(vysledky)} z {len(vysledky)} správně")
sys.exit(0 if all(vysledky) else 1)
