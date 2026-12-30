"""Test zkomolených polí v data/zaznamy.json (tools/kontrola.py).

Když skript vezme text místo seznamu, uloží se z data, názvu nebo shrnutí jen první písmeno. Pole pak není prázdné
a kontrola ho dřív nechala projít.
Z kořene repozitáře:  python3 -I tests/kontrola/test_zkomolene.py
Údaje jsou vymyšlené, nic se nestahuje, kontrola běží v dočasném projektu.
"""
import json, os, shutil, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.join(REPO, "skills", "rodokmen", "tools")
DOBRY = dict(druh="N", datum="1. 2. 1850", nazev="Křest Jana Nováka", shrnuti="Jan, syn Petra Nováka.")
PRIPADY = [   # (název, změna zápisu, text ve výpisu nebo None)
    ("správný zápis", {}, None),
    ("jen rok", dict(datum="1850"), None),
    ("jedno písmeno ve shrnutí", dict(shrnuti="J"), "pole 'shrnuti' je zkomolené ('J')"),
    ("jedna číslice v datu", dict(datum="1"), "pole 'datum' je zkomolené ('1')"),
    ("seznam místo názvu", dict(nazev=["K", "ř"]), "pole 'nazev' je zkomolené"),
    ("datum bez roku", dict(datum="1. 2."), "datum „1. 2.“ nemá čtyřmístný rok"),
]
spatne = 0
d = tempfile.mkdtemp(prefix="zkomolene_")
try:
    os.makedirs(os.path.join(d, "data"))
    shutil.copytree(TOOLS, os.path.join(d, "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8") as f:
        f.write('P = {1: dict(n="Jan Novák", y="* 1850", st="doc", f=["* 1. 2. 1850 Lhota"], r=["z"])}\n')
    for nazev, zmena, cekam in PRIPADY:
        with open(os.path.join(d, "data", "zaznamy.json"), "w", encoding="utf-8") as f:
            json.dump([{**DOBRY, "klic": "z", **zmena}], f, ensure_ascii=False)
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "kontrola.py")],
                           capture_output=True, text=True, encoding="utf-8")
        out = r.stdout + r.stderr
        ok = "Traceback" not in out and (cekam in out if cekam else "zkomolené" not in out and "čtyřmístný" not in out)
        spatne += not ok
        print("OK   " if ok else "CHYBA", nazev, "" if ok else out[-500:])
finally:
    shutil.rmtree(d, ignore_errors=True)
sys.exit(1 if spatne else 0)
