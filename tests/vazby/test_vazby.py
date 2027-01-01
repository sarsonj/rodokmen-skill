"""vazby.py: kolik předků drží nejistá vazba. Vymyšlené osoby. Spuštění: python3 -I tests/vazby/test_vazby.py skills/rodokmen/tools"""
import os, subprocess, sys, tempfile
TOOLS = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen/tools")
sys.dont_write_bytecode = True
sys.path.insert(0, TOOLS)
from vazby import vazby


def o(st, n="Jan Novák"):
    return dict(n=n, st=st, f=[])


# 4 je nejistý a drží 8, 9 a 18; 9 je také nejistá. 7 je nejistá bez předků. 5 a 6 doložení, 10 zástupný záznam.
P = {1: o("doc"), 2: o("doc"), 3: o("fam"), 4: o("prob"), 5: o("doc"), 6: o("doc"), 7: o("mh"), 8: o("doc"), 9: o("prob"), 10: o("unk"), 18: o("doc")}
v = vazby(P)
assert (v["celkem"], v["dolozeno"]) == (9, 4), v
assert v["seznam"] == [dict(k=4, pocet=4, dal=1), dict(k=7, pocet=1, dal=0)], v

# předek, ke kterému vede i doložená cesta, na nejisté vazbě nezávisí: 8 je tatáž osoba jako 12
v = vazby({**P, 12: o("doc"), 24: o("doc")}, {8: 12})
assert v["seznam"][0] == dict(k=4, pocet=3, dal=1) and v["celkem"] == 10, v

# nejistý předek dvakrát ve stromu se počítá jednou; kruh v SAME nástroj nezacyklí
v = vazby({1: o("doc"), 2: o("doc"), 3: o("doc"), 4: o("prob"), 6: o("prob"), 8: o("doc")}, {6: 4})
assert v["seznam"] == [dict(k=4, pocet=2, dal=0)], v
vazby({1: o("doc"), 2: o("doc"), 3: o("doc")}, {2: 3, 3: 2})
assert vazby({1: o("doc")}) == dict(celkem=0, dolozeno=0, seznam=[])

with tempfile.TemporaryDirectory() as d:
    os.mkdir(os.path.join(d, "data"))
    with open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8") as f:
        f.write(f"P = {P!r}\n")
    r = subprocess.run([sys.executable, "-I", os.path.join(TOOLS, "vazby.py")], env={**os.environ, "RODOKMEN_PROJEKT": d}, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and "k 4 z 9 předků" in r.stdout and "   4  Jan Novák (4)" in r.stdout, r.stdout + r.stderr
print("Nejisté vazby: OK")
