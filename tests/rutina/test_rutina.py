"""Test rutinných nástrojov: tools/vyrez_davka.py (výrezy a rámčeky naraz + montáž) a tools/po_zmene.py (kontroly a web).

Z koreňa repozitára, Pythonom s Pillow (napr. python3 -m venv /tmp/v && /tmp/v/bin/pip install pillow):
  /tmp/v/bin/python -I tests/rutina/test_rutina.py skills/ck-pedigree/tools
Nástroje bežia s RODOKMEN_OBRAZKY=pillow (test ide aj tam, kde ImageMagick je). Web sa nestavia (po_zmene --bez-webu).
"""
import json, os, shutil, subprocess, sys, tempfile

from PIL import Image, ImageDraw

TOOLS = os.path.abspath(sys.argv[1])
PY = [sys.executable, "-I", "-X", "utf8"]
ENV = dict(os.environ, RODOKMEN_OBRAZKY="pillow")
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {str(detail)[-1500:]}"))


def projekt():
    tmp = tempfile.mkdtemp(prefix="rutina_")
    for d in ("data", "tools", "pracovni"):
        os.makedirs(os.path.join(tmp, d))
    for n in ("vyrez.py", "ramecek.py", "obrazky.py", "vyrez_davka.py", "po_zmene.py", "kontrola.py", "kontrola_plus.py", "vitalne.py"):
        shutil.copy(os.path.join(TOOLS, n), os.path.join(tmp, "tools"))
    for i in (1, 2, 3):
        im = Image.new("RGB", (1600, 1200), (230, 225, 210))
        ImageDraw.Draw(im).text((100, 100 * i), f"strana {i}", fill=(0, 0, 0))
        im.save(os.path.join(tmp, "pracovni", f"s{i}.jpg"))
    d = lambda n: os.path.join(tmp, "data", n)
    zaz = [dict(klic=k, druh="N", datum="1850", nazev=k, shrnuti="x", odkaz="https://example.org/1") for k in ("z_a", "z_b")]
    json.dump(zaz, open(d("zaznamy.json"), "w", encoding="utf-8"))
    json.dump({k: {"orig": "x", "cs": "y"} for k in ("z_a", "z_b")}, open(d("prepisy.json"), "w", encoding="utf-8"))
    json.dump({}, open(d("svazky.json"), "w", encoding="utf-8"))
    json.dump({}, open(d("zvyrazneni.json"), "w", encoding="utf-8"))
    open(d("osoby.py"), "w", encoding="utf-8").write(
        "P = {1: dict(n='Jan Novák', y='1850–1910', st='doc', f=['* 12. 3. 1850 Holice', '† 1. 2. 1910 Holice'], r=['z_a', 'z_b'])}\n")
    return tmp


def spust(tmp, *args):
    r = subprocess.run(PY + list(args), cwd=tmp, capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout + r.stderr


tmp = projekt()
try:
    zoznam = os.path.join(tmp, "pracovni", "vyrezy.json")
    json.dump([{"klic": "z_a", "snimek": "pracovni/s1.jpg", "oblast": [0.1, 0.1, 0.6, 0.5], "pozn": "krst"},
               {"klic": "z_b", "casti": [{"snimek": "pracovni/s2.jpg", "oblast": [0.5, 0.7, 1, 0.95]},
                                         {"snimek": "pracovni/s3.jpg", "oblast": [0, 0.05, 0.5, 0.3]}]}],
              open(zoznam, "w", encoding="utf-8"))
    kod, out = spust(tmp, "tools/vyrez_davka.py", zoznam, "--skusobne")
    ma("--skusobne: overí a nič neurobí", kod == 0 and "2 položky v poriadku" in out
       and not os.path.exists(os.path.join(tmp, "vyrezy")), out)

    zle = os.path.join(tmp, "pracovni", "zle.json")
    json.dump([{"klic": "z_a", "snimek": "pracovni/s1.jpg", "oblast": [10, 20, 300, 400]},
               {"klic": "z_x", "snimek": "pracovni/neni.jpg"}], open(zle, "w", encoding="utf-8"))
    kod, out = spust(tmp, "tools/vyrez_davka.py", zle)
    ma("chybný zoznam (pixely, chýbajúca snímka) → nič neurobí", kod != 0 and "zlomkoch" in out and "neexistuje" in out
       and not os.path.exists(os.path.join(tmp, "vyrezy")), out)

    kod, out = spust(tmp, "tools/vyrez_davka.py", zoznam)
    vy = lambda k: os.path.join(tmp, "vyrezy", k + ".jpg")
    ma("výrezy hotové (jednoduchý aj z dvoch snímok)", kod == 0 and os.path.exists(vy("z_a")) and os.path.exists(vy("z_b")), out)
    if kod == 0:
        ma("jednoduchý výrez = oblasť strany (800 × 480)", Image.open(os.path.join(tmp, "zdroje", "z_a.jpg")).size == (800, 480))
        w, h = Image.open(os.path.join(tmp, "zdroje", "z_b.jpg")).size
        ma("dve časti pod sebou (šírka 800, výška 300 + 20 + 300)", (w, h) == (800, 620), (w, h))
        zv = json.load(open(os.path.join(tmp, "data", "zvyrazneni.json"), encoding="utf-8"))
        ma("rámčeky: jeden pre z_a s poznámkou, po jednom na časť pre z_b",
           len(zv["z_a"]["boxes"]) == 1 and zv["z_a"]["note"] == "krst" and len(zv["z_b"]["boxes"]) == 2, zv)
        m = os.path.join(tmp, "pracovni", "vyrezy_montaz.jpg")
        ma("kontrolná montáž s oboma náhľadmi", os.path.exists(m) and Image.open(m).size[0] == 900
           and Image.open(m).size[1] > 600 and "vyrezy_montaz.jpg" in out, out)

        # druhý beh s rovnakými kľúčmi: bez súhlasu nič neprepíše, s ním zachová poznámku k rámčeku
        zdroj = os.path.join(tmp, "zdroje", "z_a.jpg")
        pred = open(zdroj, "rb").read()
        nova = {"klic": "z_a", "snimek": "pracovni/s2.jpg", "oblast": [0, 0, 0.5, 0.25]}
        json.dump([nova], open(zoznam, "w", encoding="utf-8"))
        kod, out = spust(tmp, "tools/vyrez_davka.py", zoznam)
        ma("existujúci výrez bez „prepis“ → nič neurobí", kod != 0 and "už existuje" in out and open(zdroj, "rb").read() == pred, out)
        json.dump([dict(nova, prepis=True)], open(zoznam, "w", encoding="utf-8"))
        kod, out = spust(tmp, "tools/vyrez_davka.py", zoznam)
        json.dump([nova], open(zoznam, "w", encoding="utf-8"))   # ďalej bez „prepis“ v položke
        zv = json.load(open(os.path.join(tmp, "data", "zvyrazneni.json"), encoding="utf-8"))
        ma("„prepis“: true nahradí výrez, poznámka k rámčeku ostane", kod == 0 and Image.open(zdroj).size == (800, 300)
           and zv["z_a"]["note"] == "krst" and "doterajší rámček" in out, out)
        kod, out = spust(tmp, "tools/vyrez_davka.py", zoznam, "--prepis")
        ma("--prepis platí pre celý zoznam", kod == 0, out)

    # po_zmene
    kod, out = spust(tmp, "tools/po_zmene.py", "--bez-webu")
    ma("po_zmene: čisté dáta → kód 0, súhrn všetkých krokov", kod == 0 and "kontrola.py: 0 chýb" in out
       and "kontrola_plus.py: 0 chýb" in out and "vitalne.py: 0 osôb bez dátumov" in out and "web: vynechaný" in out, out)
    ma("po_zmene: celý výstup v pracovni/po_zmene.log",
       "===== kontrola.py" in open(os.path.join(tmp, "pracovni", "po_zmene.log"), encoding="utf-8").read())
    open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8").write(
        "P = {1: dict(n='Jan Novák', y='1850–1910', st='doc', f=['* 12. 3. 1850 Holice'], r=['z_a', 'z_b']),\n"
        "     2: dict(n='Otec', st='prob'), 2: dict(n='Druhý otec', st='prob')}\n")
    kod, out = spust(tmp, "tools/po_zmene.py", "--bez-webu")
    ma("po_zmene: duplicitné číslo → kód 1 a „NAŠLI SA CHYBY“", kod == 1 and "NAŠLI SA CHYBY" in out
       and "kontrola_plus.py: 1 chyba" in out, out)
    kod, out = spust(tmp, "tools/po_zmene.py")
    ma("po_zmene bez priečinka web/ → web vynechaný", "nemá priečinok web/" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
