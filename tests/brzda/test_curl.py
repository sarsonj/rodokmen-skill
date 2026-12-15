#!/usr/bin/env python3
"""Brzda u `slusne.py curl …`: adresa bez https://, víc adres, rozsahy [..]/{..} a vlastní -w.

Nic nestahuje: místo curlu běží podvržený skript (SLUSNE_CURL), který jen zapíše argumenty a podle -w vypíše
stavový kód z FAKE_KOD. Stav brzdy je v dočasné složce (SLUSNE_STAV).

    python3 -I tests/brzda/test_curl.py skills/ck-pedigree/tools/slusne.py
"""
import json, os, subprocess, sys, tempfile

SLUSNE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/ck-pedigree/tools/slusne.py")
TMP = tempfile.mkdtemp(prefix="test_curl_")
FAKE = os.path.join(TMP, "fakecurl.py")
LOG = os.path.join(TMP, "log")
with open(FAKE, "w", encoding="utf-8") as f:
    f.write(r'''import sys, os, json
a = sys.argv[1:]
if a == ["--version"]:
    print("curl 8.5.0 (fake)"); sys.exit(0)
open(os.environ["FAKE_LOG"], "a", encoding="utf-8").write(json.dumps(a) + "\n")
w = None
for i, x in enumerate(a):
    if x in ("-w", "--write-out"): w = a[i + 1]
url = next((x for x in a if "://" in x), "")
kod, ciel = json.loads(os.environ.get("FAKE_PRESMER", "{}")).get(url, (os.environ.get("FAKE_KOD", "200"), ""))
rc = int(os.environ.get("FAKE_RC", "0"))
if rc:
    kod = "000"
else:
    sys.stdout.write("TELO " + url + "\n")
if w:
    w = w.replace("%{http_code}", kod).replace("%{url_effective}", url).replace("%{redirect_url}", ciel)
    for i, part in enumerate(w.split("%{stderr}")):
        (sys.stdout if i == 0 else sys.stderr).write(part)
sys.exit(rc)
''')
if os.name == "nt":
    CURL = os.path.join(TMP, "fakecurl.cmd")
    open(CURL, "w").write(f'@"{sys.executable}" "{FAKE}" %*\n')
else:
    CURL = os.path.join(TMP, "fakecurl")
    open(CURL, "w").write(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" "$@"\n')
    os.chmod(CURL, 0o755)

vysledky = []


def curl(*args, kod="200", stav="a", presmer=None, rc=0, env_navyse=None):
    open(LOG, "w").close()
    env = dict(os.environ, SLUSNE_CURL=CURL, SLUSNE_STAV=os.path.join(TMP, "stav_" + stav), FAKE_LOG=LOG, FAKE_KOD=kod,
               FAKE_PRESMER=json.dumps(presmer or {}), FAKE_RC=str(rc), **(env_navyse or {}))
    p = subprocess.run([sys.executable, "-I", SLUSNE, "curl", *args], capture_output=True, text=True, encoding="utf-8",
                       env=env)
    volani = [json.loads(r) for r in open(LOG, encoding="utf-8").read().splitlines()]
    return p.returncode, p.stdout, p.stderr, volani


def over(nazev, podminka, info=""):
    vysledky.append(podminka)
    print(f"[{'OK ' if podminka else 'CHYBA'}] {nazev} {info}")


k, out, err, v = curl("-s", "www.mza.cz/actapublica/matrika/detail/1")
over("adresa bez https:// na zakázaný web se zastaví", k == 3 and not v and "MZA" in err, f"kód {k}")

k, out, err, v = curl("-s", "-O", "https://img.example.cz/a.jpg", "-O", "https://img.example.cz/b.jpg")
over("dvě adresy v jednom curl odmítne", k == 2 and not v, f"kód {k}")

k, out, err, v = curl("-s", "-O", "https://img.example.cz/img[1-200].jpg")
over("rozsah [1-200] odmítne", k == 2 and not v, f"kód {k}")

k, out, err, v = curl("-s", "-O", "https://img.example.cz/{a,b}.jpg")
over("rozsah {a,b} odmítne", k == 2 and not v, f"kód {k}")

k, out, err, v = curl("-sg", "-o", "x.jpg", "https://img.example.cz/a[1].jpg")
over("s -g závorku pustí", k == 0 and len(v) == 1, f"kód {k}")

k, out, err, v = curl("-s", "-o", "out.jpg", "https://img.example.cz/x.jpg")
over("hodnota -o („out.jpg“) není druhá adresa", k == 0 and len(v) == 1, f"kód {k}")

k, out, err, v = curl("-sSLo", "pracovni/x.jpg", "https://img.example.cz/x.jpg")
over("sloučené -sSLo bere další argument jako soubor", k == 0 and len(v) == 1, f"kód {k}")

k, out, err, v = curl("-s", "-o", "x.jpg", "-w", "%{http_code}", "https://stary.example.cz/da/x", kod="429", stav="b")
over("vlastní -w: výstup uživateli zůstane", out.endswith("429"), repr(out))
over("vlastní -w: 429 web zastaví", k == 3 and "zastaven" in err, f"kód {k}")
k2, _, err2, v2 = curl("-s", "https://stary.example.cz/da/y", stav="b")
over("po 429 další dotaz neodejde", k2 == 3 and not v2, f"kód {k2}")

# ---- audit 008, S1: presmerovanie (-L) ide po skokoch cez zákaz, stopku a tempo cieľového webu
A, B = "https://odkaz.example.cz/a", "https://img.example.cz/b.jpg"
k, out, err, v = curl("-sL", A, presmer={A: ("302", B)}, stav="c")
over("-L: dva skoky, curl sám nepresmerúva (bez -L), výstup len z cieľa",
     k == 0 and len(v) == 2 and not any("-L" in x or "--location" in x for x in v) and B in v[1]
     and out == "TELO " + B + "\n", f"kód {k} {out!r}")
Z = "https://www.mza.cz/actapublica/matrika/detail/1"
k, out, err, v = curl("-sL", A, presmer={A: ("301", Z)}, stav="c")
over("-L: presmerovanie na zakázaný web sa zastaví, obsah sa nevypíše", k == 3 and len(v) == 1 and "MZA" in err
     and out == "", f"kód {k} {out!r}")
k, out, err, v = curl("-s", "--location", "-u", "meno:heslo", "-H", "Cookie: x=1", "-d", "a=1", A,
                      presmer={A: ("302", B)}, stav="c")
over("-L: na iný web nejdú prihlasovacie údaje ani dáta POST",
     k == 0 and len(v) == 2 and "meno:heslo" in v[0] and "meno:heslo" not in v[1] and "Cookie: x=1" not in v[1]
     and "a=1" not in v[1], f"kód {k} {v[1:] }")
k, out, err, v = curl("-sLO", "https://odkaz.example.cz/snimka.jpg",
                      presmer={"https://odkaz.example.cz/snimka.jpg": ("302", B)}, stav="c")
over("-LO: meno súboru z prvej adresy pri oboch skokoch", k == 0 and all(x[x.index("-o") + 1] == "snimka.jpg" for x in v),
     f"kód {k} {v}")
C = "https://stop.example.cz/x"
curl("-s", C, kod="429", stav="c")
k, out, err, v = curl("-sL", A, presmer={A: ("302", C)}, stav="c")
over("-L: presmerovanie na zastavený web sa zastaví", k == 3 and len(v) == 1 and "zastaven" in err, f"kód {k}")
SLUCKA = {A: ("302", "https://odkaz.example.cz/a2"), "https://odkaz.example.cz/a2": ("302", A)}
k, out, err, v = curl("-sL", A, presmer=SLUCKA, stav="d", env_navyse={"SLUSNE_TEST_BEZ_CAKANIA": "1"})
over("-L: nekonečné presmerovanie skončí (kód 47)", k == 47 and "presmerovan" in err, f"kód {k}, volaní {len(v)}")

# ---- S4: tri neúspešné spojenia za sebou zastavia web aj naprieč procesmi (každý curl je nový proces)
D = "https://mrtvy.example.cz/x"
kody = [curl("-s", D, rc=7, stav="e")[0] for _ in range(3)]
k, out, err, v = curl("-s", D, stav="e")
over("3× curl kód 7 v troch procesoch → web zastavený, štvrtý dopyt neodíde",
     kody[:2] == [7, 7] and kody[2] == 3 and k == 3 and not v, f"kódy {kody}, potom {k}")
E = "https://obcas.example.cz/x"
curl("-s", E, rc=7, stav="e"); curl("-s", E, rc=60, stav="e"); curl("-s", E, stav="e")   # úspech nuluje
k1 = curl("-s", E, rc=28, stav="e")[0]; k2 = curl("-s", E, rc=7, stav="e")[0]
over("úspešná odpoveď počítadlo nuluje (2 chyby, úspech, 2 chyby → nezastaví)", (k1, k2) == (28, 7), f"{k1}, {k2}")

# ---- S2: do priečinka stavu nejde písať → varovanie a stopka z neho platí ďalej
if os.name != "nt" and os.geteuid() != 0:
    F = "https://sdielany.example.cz/x"
    curl("-s", F, kod="429", stav="f")
    d = os.path.join(TMP, "stav_f")
    os.chmod(d, 0o555)
    try:
        k, out, err, v = curl("-s", F, stav="f")
        over("priečinok stavu len na čítanie: stopka platí ďalej a je varovanie",
             k == 3 and not v and "nejde zapisovať" in err, f"kód {k} {err[:200]!r}")
        p = subprocess.run([sys.executable, "-I", SLUSNE, "stav"], capture_output=True, text=True, encoding="utf-8",
                           env=dict(os.environ, SLUSNE_STAV=d))
        over("stav ukáže aj stopku z pôvodného priečinka", "ZASTAVENÉ" in p.stdout and "sdielany" in p.stdout,
             p.stdout[:300])
    finally:
        os.chmod(d, 0o755)

print(f"\n{sum(vysledky)} z {len(vysledky)} testů prošlo")
sys.exit(0 if all(vysledky) else 1)
