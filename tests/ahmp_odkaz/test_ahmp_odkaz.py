"""Test převodu starých odkazů AHMP na nový tvar: tools/ahmp_odkaz.py.

Z kořene repozitáře:
  python3 -I tests/ahmp_odkaz/test_ahmp_odkaz.py skills/rodokmen
  (Windows: python -I -X utf8 …)
Vymyšlená mapa a odkazy, nic nestahuje.
"""
import json, os, runpy, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
NASTROJ = os.path.join(SKILL, "tools", "ahmp_odkaz.py")
M = runpy.run_path(NASTROJ)
V = []


def check(nazev, ok, detail=""):
    V.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok or not detail else f"\n    {detail}"))


K = "ABCDEF0123456789ABCDEF0123456789"
U = "0123456789abcdef0123456789abcdef"
mapa = {K: {"7": U.upper()}}
mapa = {k.upper(): {str(n): u.lower() for n, u in v.items()} for k, v in mapa.items()}
t = (f"a https://katalog.ahmp.cz/pragapublica/permalink?xid={K}&scan=7 b "
     f"https://digi.ahmp.cz/pragapublica/permalink?xid={K.lower()}&scan=7 c "
     f"https://digi.ahmp.cz/pragapublica/permalink?xid={K}&scan=8 d "
     f"https://katalog.ahmp.cz/pragapublica/permalink?xid={K} e "
     f"https://digi.ahmp.cz/pragapublica/permalink?xid=11111111111111111111111111111111&scan=1")
novy, n, nep = M["preved"](t, mapa)
nov = f"https://digi.ahmp.cz/pragapublica/permalink/{K}/{U}"
check("starý tvar na snímek (katalog i digi)", n == 3 and nov in novy, novy)
check("velikost písmen knihy zůstává, uuid snímku malými", f"permalink/{K.lower()}/{U}" in novy)
check("odkaz na knihu bez snímku", f"permalink/{K} e" in novy)
check("chybí snímek i kniha v mapě – beze změny a hlášeno", len(nep) == 2 and "scan=8" in novy and "xid=1111" in novy, nep)
check("už nový tvar se nemění", M["preved"](nov, mapa)[0] == nov)
with tempfile.TemporaryDirectory() as d:
    mp, tx = os.path.join(d, "m.json"), os.path.join(d, "t.md")
    json.dump({K: {"7": U}}, open(mp, "w"))
    open(tx, "w", encoding="utf-8", newline="").write(t)
    PY = [sys.executable, "-I", "-X", "utf8", NASTROJ]
    r = subprocess.run(PY + [mp, tx], capture_output=True, text=True, encoding="utf-8")
    check("bez --zapis soubor zůstane", open(tx, encoding="utf-8").read() == t and r.returncode == 0, r.stdout + r.stderr)
    r = subprocess.run(PY + [mp, tx, "--zapis"], capture_output=True, text=True, encoding="utf-8")
    check("--zapis přepíše soubor", nov in open(tx, encoding="utf-8").read() and "Celkem převedeno 3" in r.stdout, r.stdout + r.stderr)
sys.exit(0 if all(V) else 1)
