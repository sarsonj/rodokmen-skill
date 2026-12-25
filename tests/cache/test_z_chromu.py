"""Test čtení mezipaměti prohlížeče formátu „simple“ (tools/cache.py): složky Chromu, i Beta a Dev.

Z kořene repozitáře:  python3 -I tests/cache/test_z_chromu.py
Mezipaměť je vymyšlená v dočasné složce, nic nestahuje. Jen standardní knihovna.
"""
import os, sys, tempfile

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp(prefix="test_z_chromu_")
os.environ.update(HOME=TMP, USERPROFILE=TMP, LOCALAPPDATA=os.path.join(TMP, "AppData", "Local"),
                  RODOKMEN_SNIMKY=os.path.join(TMP, "snimky"), SLUSNE_STAV=os.path.join(TMP, "slusne"))
sys.path.insert(0, os.path.join(KOREN, "skills", "rodokmen", "tools"))
import cache  # noqa: E402

MAGIC, EOF = (0xfcfb6d1ba7725c30).to_bytes(8, "little"), (0xf4fa6f45970d41d8).to_bytes(8, "little")
JPG = b"\xff\xd8\xff\xe0" + bytes(range(256)) * 40 + b"\xff\xd9"
OBR = "/ximage/kniha/snimek.jpg"
chyby = 0


def ok(nazev, podminka, detail=""):
    global chyby
    chyby += not podminka
    print(("OK   " if podminka else "CHYBA"), nazev, "" if podminka else detail)


def soubor(slozka, jmeno, klic, telo):
    os.makedirs(slozka, exist_ok=True)
    k = klic.encode("utf-8")
    with open(os.path.join(slozka, jmeno), "wb") as f:
        f.write(MAGIC + (5).to_bytes(4, "little") + len(k).to_bytes(4, "little") + bytes(8) + k + telo
                + EOF + bytes(16) + b"hlavicky odpovedi" + EOF + bytes(16))


def dlazdice(x):
    return f"1/0/_dk_https://archiv.cz https://archiv.cz{OBR}/TileGroup0/3-{x}-0.jpg"


# každý prohlížeč má jednu dlaždici; najít se musí všechny
prohlizece = {
    0: (".cache", "google-chrome"), 1: (".cache", "google-chrome-beta"), 2: (".cache", "google-chrome-unstable"),
    3: ("Library", "Caches", "Google", "Chrome Beta"), 4: ("Library", "Caches", "Google", "Chrome Dev"),
    5: ("AppData", "Local", "Google", "Chrome Beta", "User Data"), 6: ("AppData", "Local", "Google", "Chrome Dev", "User Data"),
}
for x, cesta in prohlizece.items():
    soubor(os.path.join(TMP, *cesta, "Default", "Cache", "Cache_Data"), f"{x:016x}_0", dlazdice(x), JPG)

t, formaty = cache.dlazdice_z_prohlizece(OBR)
ok("najde dlaždice ze všech prohlížečů", {k[1] for k in t} >= set(prohlizece), sorted(t))
ok("obrázek je bajt po bajtu stejný", all(v == JPG for v in t.values()))
ok("formát simple", formaty == {"simple"}, formaty)

print("\nVšechno prošlo." if not chyby else f"\n{chyby} CHYB")
sys.exit(1 if chyby else 0)
