#!/usr/bin/env python3
"""Výrez zápisu zo stiahnutej snímky strany (z akéhokoľvek portálu).

Použitie:
  vyrez.py <snimek.jpg> <klic> [x0,y0,x1,y1] [--kontrast] [--prepis]
      x0..y1 = oblasť zápisu ako zlomky šírky a výšky strany (0..1); bez nich sa berie celá strana.
      Uloží zdroje/<klic>.jpg (plné rozlíšenie) a vyrezy/<klic>.jpg (zmenšené na max. 1800 px pre web).
      --kontrast = vyblednutý zápis: odtiene sivej, papier vybieliť a písmo stmaviť (oboje v zdroje/ aj vyrezy/).
      --prepis   = výrez s týmto kľúčom už je a má sa nahradiť novým. Bez neho nástroj existujúci výrez neprepíše
                   (kľúč môže patriť inému zápisu). Rámček je v zlomkoch výrezu – po prepísaní ho urob znova (ramecek.py).

Výrez rob veľkoryso: celý zápis vrátane hlavičky stĺpcov, okrajových poznámok a podpisov.
Používa ImageMagick (príkaz `magick`); keď na počítači nie je, knižnicu Pillow (tools/obrazky.py).
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepridá priečinok nástroja
import obrazky
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Vybledlé snímky: nejsvětlejších 35 % pixelů (papír) do bílé, nejtmavší 2 % do černé. Řídí se rozložením jasu,
# takže funguje i vedle tmavých předtištěných linek (pevné -level by tam písmo skoro nezměnilo).
KONTRAST = ["-colorspace", "Gray", "-contrast-stretch", "2%x35%"]


def main():
    kontrast = "--kontrast" in sys.argv
    prepis = "--prepis" in sys.argv
    args = [a for a in sys.argv[1:] if a not in ("--kontrast", "--prepis")]
    if len(args) < 2:
        sys.exit(__doc__)
    src, key = args[0], args[1]
    MAGICK = obrazky.nastroj()   # None = Pillow (bez ImageMagicku)
    full = os.path.join(ROOT, "zdroje", key + ".jpg")
    small = os.path.join(ROOT, "vyrezy", key + ".jpg")
    if os.path.realpath(src) in (os.path.realpath(full), os.path.realpath(small)):   # jinak by se vstup přepsal výřezem (realpath: /var = /private/var na macOS)
        sys.exit(f"Vstup {src} je zároveň výstup výrezu – nástroj by ho prepísal a ďalšia oprava by orezávala už "
                 "orezaný obrázok. Výrez rob zo snímky celej strany (pracovni/…, alebo cache.py najdi <adresa>); "
                 "keď máš len tento súbor, skopíruj ho najprv do pracovni/ a výrez urob z kópie.")
    if len(args) > 2:
        oblast(args[2])   # zlá oblasť skončí skôr, než sa niečo zmení
    je = [f"{d}/{key}.jpg" for d, f in (("zdroje", full), ("vyrezy", small)) if os.path.exists(f)]
    if je and not prepis:
        sys.exit(f"Výrez s kľúčom „{key}“ už existuje ({', '.join(je)}) – nič som neprepísal. Pozri si ho: ak patrí inému "
                 "zápisu, použi iný kľúč; ak ho chceš nahradiť, pridaj --prepis a potom urob znova rámček (tools/ramecek.py).")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    os.makedirs(os.path.dirname(small), exist_ok=True)
    if MAGICK is None:
        vyrez_pillow(src, args[2] if len(args) > 2 else None, kontrast, full, small)
        if je:
            upozorni_ramcek(key)
        return
    cmd = [MAGICK, src, "-auto-orient"]   # fotky z mobilu: otočit podle EXIF (EXIF i s GPS pak smaže +profile, barevný profil ICC zůstane)
    if len(args) > 2:
        x0, y0, x1, y1 = oblast(args[2])   # pixely by ImageMagick jen varoval a uložil celou stránku
        w, h = (int(v) for v in subprocess.run([MAGICK, src + "[0]", "-auto-orient", "-format", "%w %h", "info:"],
                                                capture_output=True, text=True, check=True).stdout.split())
        cmd += ["-crop", f"{round((x1 - x0) * w)}x{round((y1 - y0) * h)}+{round(x0 * w)}+{round(y0 * h)}", "+repage"]
    if kontrast:
        cmd += KONTRAST
    subprocess.run(cmd + ["+profile", "!icc,*", "+set", "comment", "-quality", "90", full], check=True)
    subprocess.run([MAGICK, full, "-resize", "1800x1800>", "-quality", "85", small], check=True)
    print("uložené:", full, "a", small, "(zvýšený kontrast – poznač to v prepise)" if kontrast else "")
    if je:
        upozorni_ramcek(key)


def upozorni_ramcek(key):
    """Po nahradení výrezu: starý rámček je v zlomkoch starého výrezu, web by zvýraznil iné miesto."""
    try:
        with open(os.path.join(ROOT, "data", "zvyrazneni.json"), encoding="utf-8-sig") as f:
            ma = bool((json.load(f).get(key) or {}).get("boxes"))
    except (OSError, ValueError):
        return
    if ma:
        print(f"POZOR: rámček pre „{key}“ patrí k starému výrezu – urob ho znova: tools/ramecek.py {key} x0,y0,x1,y1")


def oblast(text):
    x0, y0, x1, y1 = (float(v) for v in text.split(","))
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        sys.exit(f"Oblasť {text} musia byť zlomky 0..1 (x0 < x1, y0 < y1), nie pixely – "
                 "napr. 0.1,0.25,0.9,0.6 = od 10 % do 90 % šírky a od 25 % do 60 % výšky.")
    return x0, y0, x1, y1


def vyrez_pillow(src, area, kontrast, full, small):
    """To isté ako príkazy ImageMagicku vyššie, cez Pillow (tools/obrazky.py)."""
    im = obrazky.otvor(src)
    if area:
        x0, y0, x1, y1 = oblast(area)
        w, h = im.size
        l, t = round(x0 * w), round(y0 * h)
        icc = im.info.get("icc_profile")
        im = im.crop((l, t, l + round((x1 - x0) * w), t + round((y1 - y0) * h)))
        if icc:
            im.info["icc_profile"] = icc
    if kontrast:
        im = obrazky.kontrast(im)
    obrazky.uloz_jpg(im, full, 90)
    obrazky.uloz_jpg(obrazky.zmensi(im, 1800), small, 85)
    print("uložené:", full, "a", small, "(zvýšený kontrast – poznač to v prepise)" if kontrast else "",
          "[Pillow]")


if __name__ == "__main__":
    main()
