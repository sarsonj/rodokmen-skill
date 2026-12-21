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
mapa = M["normalizuj_mapu"]({K.lower(): {"07": U.upper()}})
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
nep_tvary = [
    f"https://digi.ahmp.cz/pragapublica/permalink?xid={K}&lang=cs&scan=7",      # další parametr před snímkem
    f"https://digi.ahmp.cz/pragapublica/permalink?xid={K}&scan=7abc",          # snímek není číslo
    f"https://digi.ahmp.cz/pragapublica/permalink?xid={K}F&scan=7",            # 33 znaků
    f"https://digi.ahmp.cz/pragapublica/permalink?xid={K}&scan=7&scan=8",      # dvakrát scan
]
novy2, n2, nep2 = M["preved"](" ".join(nep_tvary), mapa)
check("neobvyklé tvary parametrů se nepřevedou a jsou hlášeny, text zůstane", n2 == 0 and nep2 == nep_tvary and novy2 == " ".join(nep_tvary), (n2, nep2))
ok_tvary = (f"https://digi.ahmp.cz/pragapublica/permalink?scan=7&xid={K} "
            f"HTTPS://DIGI.AHMP.CZ/pragapublica/permalink?xid={K}&amp;scan=007 "
            f"(https://digi.ahmp.cz/pragapublica/permalink?xid={K}&scan=7)")
novy3, n3, nep3 = M["preved"](ok_tvary, mapa)
check("jiné pořadí parametrů, velká písmena hostu, &amp; a závorka za odkazem", n3 == 3 and not nep3 and novy3.count(nov) == 3 and novy3.endswith(nov + ")"), (novy3, nep3))
for nazev, spatna in (("uuid snímku mimo tvar UUID", {K: {"7": "unknown"}}), ("klíč knihy není xid", {"kniha": {"7": U}}),
                      ("pořadí snímku není číslo", {K: {"x": U}})):
    try:
        M["normalizuj_mapu"](spatna)
        check("mapa: " + nazev + " ukončí nástroj", False)
    except SystemExit as e:
        check("mapa: " + nazev + " ukončí nástroj", "Mapa:" in str(e), e)
with tempfile.TemporaryDirectory() as d:
    mp, tx = os.path.join(d, "m.json"), os.path.join(d, "t.md")
    json.dump({K: {"7": U}}, open(mp, "w"))
    open(tx, "w", encoding="utf-8", newline="").write(t)
    PY = [sys.executable, "-I", "-X", "utf8", NASTROJ]
    r = subprocess.run(PY + [mp, tx], capture_output=True, text=True, encoding="utf-8")
    check("bez --zapis soubor zůstane", open(tx, encoding="utf-8").read() == t and r.returncode == 0, r.stdout + r.stderr)
    r = subprocess.run(PY + [mp, tx, "--zapis"], capture_output=True, text=True, encoding="utf-8")
    check("--zapis přepíše soubor", nov in open(tx, encoding="utf-8").read() and "Celkem převedeno 3" in r.stdout, r.stdout + r.stderr)
    check("--zapis nenechá dočasné soubory", not [n for n in os.listdir(d) if n.endswith(".tmp")], os.listdir(d))
    json.dump({K: {"7": "unknown"}}, open(mp, "w"))
    r = subprocess.run(PY + [mp, tx], capture_output=True, text=True, encoding="utf-8")
    check("špatná mapa na příkazové řádce: hláška a návratový kód", r.returncode != 0 and "Mapa:" in r.stdout + r.stderr, r.stdout + r.stderr)
sys.exit(0 if all(V) else 1)
