"""Test výrezov bez ImageMagicku – vyrez.py, ramecek.py a overit.py cez Pillow (tools/obrazky.py).

Z koreňa repozitára, Pythonom, ktorý má Pillow (napr. python3 -m venv /tmp/v && /tmp/v/bin/pip install pillow):
  /tmp/v/bin/python -I tests/vyrez/test_pillow.py skills/ck-pedigree/tools
  … --instalacia   navyše skúsi, že nástroj spustený Pythonom BEZ Pillow si ho sám nainštaluje do .venv-obrazky
                   (potrebuje internet, trvá desiatky sekúnd)
Každý prípad si postaví dočasný projekt s vymysleným snímkom a nástroje spustí s RODOKMEN_OBRAZKY=pillow,
takže test ide aj na počítači, kde ImageMagick je. Nič nesťahuje (okrem --instalacia).
"""
import json, os, shutil, subprocess, sys, tempfile

from PIL import Image, ImageDraw, ImageStat

TOOLS = os.path.abspath(sys.argv[1])
PY = [sys.executable, "-I", "-X", "utf8"]
ENV = dict(os.environ, RODOKMEN_OBRAZKY="pillow")
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


def rozptyl(f):
    return ImageStat.Stat(Image.open(f).convert("L")).stddev[0] / 255


def projekt():
    tmp = tempfile.mkdtemp(prefix="vyrez_pillow_")
    os.makedirs(os.path.join(tmp, "tools"))
    for n in ("vyrez.py", "ramecek.py", "overit.py", "obrazky.py"):
        shutil.copy(os.path.join(TOOLS, n), os.path.join(tmp, "tools", n))
    for d in ("pracovni", "data"):
        os.makedirs(os.path.join(tmp, d))
    snimek = os.path.join(tmp, "pracovni", "bledy.jpg")
    im = Image.new("RGB", (2400, 1600), (217, 217, 217))          # papier 85 % šedi
    d = ImageDraw.Draw(im)
    for y in range(150, 1500, 90):
        for x in range(80, 2300, 60):
            d.line((x, y, x + 35, y - 45), fill=(179, 179, 179), width=5)   # bledé písmo 70 %
    exif = Image.Exif()
    exif[0x0112] = 6                                                # EXIF: otočiť o 90° (fotka z mobilu)
    im.save(snimek, quality=92, exif=exif)
    return tmp, snimek


def spust(tmp, *args, py=None, env=ENV):
    return subprocess.run((py or PY) + list(args), cwd=tmp, capture_output=True, text=True, env=env)


tmp, snimek = projekt()
try:
    # vyrez.py – celá strana: otočenie podľa EXIF (2400×1600 → 1600×2400), bez EXIF vo výsledku, zmenšenie na 1800
    r = spust(tmp, "tools/vyrez.py", snimek, "cela")
    zdroj, web = (os.path.join(tmp, d, "cela.jpg") for d in ("zdroje", "vyrezy"))
    ok = r.returncode == 0 and os.path.exists(zdroj) and os.path.exists(web)
    ma("vyrez.py (Pillow) uloží zdroje/ aj vyrezy/", ok, r.stdout + r.stderr)
    if ok:
        ma("hlásenie hovorí [Pillow]", "[Pillow]" in r.stdout, r.stdout)
        ma("otočenie podľa EXIF (1600×2400)", Image.open(zdroj).size == (1600, 2400), Image.open(zdroj).size)
        ma("EXIF sa neuloží", not Image.open(zdroj).getexif(), dict(Image.open(zdroj).getexif()))
        ma("vyrezy/ zmenšené na max. 1800 px", max(Image.open(web).size) == 1800, Image.open(web).size)
    s_zaklad = rozptyl(zdroj) if ok else 0

    # vyrez.py – oblasť v zlomkoch (z otočeného obrázka)
    r = spust(tmp, "tools/vyrez.py", snimek, "cast", "0.25,0.5,0.75,1")
    zdroj = os.path.join(tmp, "zdroje", "cast.jpg")
    ok = r.returncode == 0 and os.path.exists(zdroj)
    ma("vyrez.py oblasť 0.25,0.5,0.75,1", ok and Image.open(zdroj).size == (800, 1200),
       (r.stderr, Image.open(zdroj).size if ok else None))
    ma("malý výrez sa nezväčší (vyrezy/ = 800×1200)",
       ok and Image.open(os.path.join(tmp, "vyrezy", "cast.jpg")).size == (800, 1200))

    # vyrez.py --kontrast
    r = spust(tmp, "tools/vyrez.py", snimek, "kontrast", "0,0,1,1", "--kontrast")
    zdroj = os.path.join(tmp, "zdroje", "kontrast.jpg")
    ok = r.returncode == 0 and os.path.exists(zdroj)
    ma("vyrez.py --kontrast zvýši kontrast", ok and rozptyl(zdroj) > 2 * s_zaklad,
       (r.stderr, rozptyl(zdroj) if ok else None, s_zaklad))
    ma("vyrez.py --kontrast = šedá škála", ok and Image.open(zdroj).mode == "L")

    # chybné vstupy
    r = spust(tmp, "tools/vyrez.py", snimek, "zle", "10,20,300,400")
    ma("pixely namiesto zlomkov → chyba a nič neuloží", r.returncode != 0 and not os.path.exists(
        os.path.join(tmp, "zdroje", "zle.jpg")), r.stdout + r.stderr)
    r = spust(tmp, "tools/vyrez.py", os.path.join(tmp, "zdroje", "cela.jpg"), "cela")
    ma("vstup = výstup → odmietne", r.returncode != 0 and "prepísal" in (r.stdout + r.stderr), r.stdout + r.stderr)

    # ramecek.py – zápis do data/zvyrazneni.json a kontrolný obrázok s červeným rámčekom
    r = spust(tmp, "tools/ramecek.py", "cela", "0.1,0.1,0.5,0.5", "--pozn", "skúška")
    nahled = os.path.join(tmp, "pracovni", "ramecek_cela.jpg")
    ok = r.returncode == 0 and os.path.exists(nahled)
    ma("ramecek.py (Pillow) zapíše a urobí náhľad", ok, r.stdout + r.stderr)
    if ok:
        data = json.load(open(os.path.join(tmp, "data", "zvyrazneni.json"), encoding="utf-8"))
        ma("zvyrazneni.json má rámček a poznámku",
           data.get("cela", {}).get("boxes") == [[0.1, 0.1, 0.5, 0.5]] and data["cela"]["note"] == "skúška", data)
        n = Image.open(nahled).convert("RGB")
        w, h = n.size
        px = n.getpixel((round(0.3 * w), round(0.1 * h) + 1))
        ma("na náhľade je červená čiara rámčeka", px[0] > 150 and px[1] < 100 and px[2] < 100, px)
    r = spust(tmp, "tools/ramecek.py", "cela", "--nahled")
    ma("ramecek.py --nahled", r.returncode == 0 and os.path.exists(nahled), r.stderr)
    r = spust(tmp, "tools/ramecek.py", "nie_je", "0.1,0.1,0.5,0.5")
    ma("ramecek.py bez výrezu → nič nezapíše", r.returncode != 0 and "nie_je" not in json.load(
        open(os.path.join(tmp, "data", "zvyrazneni.json"), encoding="utf-8")), r.stdout + r.stderr)

    # existujúci výrez sa prepíše len s --prepis; potom pripomenie starý rámček
    zdroj = os.path.join(tmp, "zdroje", "cela.jpg")
    pred = open(zdroj, "rb").read()
    r = spust(tmp, "tools/vyrez.py", snimek, "cela", "0,0,0.5,0.5")
    ma("existujúci výrez bez --prepis → nič neprepíše", r.returncode != 0 and "už existuje" in (r.stdout + r.stderr)
       and open(zdroj, "rb").read() == pred, r.stdout + r.stderr)
    r = spust(tmp, "tools/vyrez.py", snimek, "cela", "0,0,0.5,0.5", "--prepis")
    ma("--prepis nahradí a upozorní na rámček", r.returncode == 0 and "POZOR: rámček" in r.stdout
       and open(zdroj, "rb").read() != pred, r.stdout + r.stderr)
    r = spust(tmp, "tools/vyrez.py", snimek, "cast", "0,0,0.5,0.5", "--prepis")
    ma("--prepis bez rámčeka → bez upozornenia", r.returncode == 0 and "POZOR" not in r.stdout, r.stdout + r.stderr)

    # overit.py – dve polovice so šírkou 1900 px, vodorovne aj zvislo, s kontrastom
    pre = os.path.join(tmp, "pracovni", "overeni", "a")
    r = spust(tmp, "tools/overit.py", snimek, "0.1,0.1,0.9,0.5", pre)
    ok = r.returncode == 0 and all(os.path.exists(f"{pre}_{i}.jpg") for i in (0, 1))
    ma("overit.py (Pillow) urobí dve polovice", ok, r.stdout + r.stderr)
    if ok:
        ma("polovice majú šírku 1900 px", all(Image.open(f"{pre}_{i}.jpg").size[0] == 1900 for i in (0, 1)))
    pre = os.path.join(tmp, "pracovni", "overeni", "b")
    r = spust(tmp, "tools/overit.py", snimek, "0,0,1,1", pre, "v", "--kontrast")
    ok = r.returncode == 0 and all(os.path.exists(f"{pre}_{i}.jpg") for i in (0, 1))
    ma("overit.py v --kontrast (celá strana, okraje sa neorežú mimo obrázka)", ok and
       all(rozptyl(f"{pre}_{i}.jpg") > 2 * s_zaklad for i in (0, 1)), r.stdout + r.stderr)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

if "--instalacia" in sys.argv:
    # Python bez Pillow (systémový): nástroj si Pillow nainštaluje do .venv-obrazky a spustí sa v ňom znova
    holy = next((p for p in (shutil.which("python3"), "/usr/bin/python3", shutil.which("python"))
                 if p and subprocess.run([p, "-c", "import PIL"], capture_output=True).returncode != 0), None)
    if not holy:
        ma("--instalacia: nenašiel som Python bez Pillow – preskočené", True)
    else:
        tmp, snimek = projekt()
        try:
            r = spust(tmp, "tools/vyrez.py", snimek, "inst", "0,0,0.5,0.5", py=[holy, "-I"])
            ok = r.returncode == 0 and os.path.exists(os.path.join(tmp, "zdroje", "inst.jpg"))
            ma("--instalacia: Pillow sa nainštaloval do .venv-obrazky a výrez je hotový",
               ok and os.path.isdir(os.path.join(tmp, ".venv-obrazky")), r.stdout + r.stderr)
            r = spust(tmp, "tools/ramecek.py", "inst", "0.2,0.2,0.8,0.8", py=[holy, "-I"])
            ma("--instalacia: druhý nástroj už použije hotové prostredie (bez inštalácie)",
               r.returncode == 0 and "Inštalujem" not in r.stderr, r.stdout + r.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
