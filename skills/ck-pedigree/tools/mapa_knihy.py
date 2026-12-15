#!/usr/bin/env python3
"""Mapa knihy a montáž stĺpcov – rýchla orientácia v knihe bez sťahovania celých snímok (reference/matriky.md,
Knihy zoradené po dedinách).

Použitie (z koreňa projektu):
  mapa_knihy.py <archiv> <kniha> <od> <do> [krok] [voľby]
    archiv  = aron (kniha = apu_id), pf (Porta fontium, kniha ako pri portafontium.py); AHMP len v prehliadači → soubory
    od, do  = rozsah snímok, krok = každá koľká snímka (predvolene 10)
  mapa_knihy.py soubory <obrázok> [<obrázok> …] [voľby]   -> to isté zo snímok, ktoré už máš (aj snímky obrazovky)

Voľby:
  --vyrez x0,y0,x1,y1  časť snímky (zlomky 0–1); predvolene 0,0,1,0.15 = horný pruh s menom dediny a rokom
  --vedle              výrezy vedľa seba (stĺpec s menami z niekoľkých snímok), inak pod sebou (mapa knihy)
  --ostre              vyššie rozlíšenie (stĺpec s menami, drobné písmo); predvolený je náhľad
  --sloupce N          register po stĺpcoch: každú snímku (alebo jej --vyrez, napr. jednu stranu dvojstrany) v plnom
                       rozlíšení rozreže na N rovnakých zvislých pruhov; namiesto N sa dajú aj hranice „0.3,0.55,0.8“
                       (zlomky šírky výrezu, napr. rodič – meno – rok – fólio). Pruh dlhší než 1500 px rozdelí na diely
                       s prekryvom, aby sa žiadny riadok nestratil. Najviac 4 snímky, krok predvolene 1.
  -o <vystup.jpg>      predvolene pracovni/mapa_<archiv>_<kniha>_<od>-<do>.jpg

Každý výrez má číslo snímky. Mapa knihy: rok a dedina v záhlaví ukážu oddiely a poradie rokov, potom čítaj v plnom
rozlíšení len oddiel hľadanej dediny. Montáž stĺpcov: --vedle, krok 1, výrez stĺpca s menami (aspoň 35 % šírky strany),
4–8 snímok. Stĺpce: čítaj každý pruh zvlášť, zhora nadol, riadok po riadku – na negatívny výsledok („v registri nie je“)
z celej dvojstrany sa nespoliehaj. Ozdobné veľké písmená (Š písané ako „St“/„Sſt“, W namiesto V) radia mená inam, než čakáš.
Veľkú mapu nástroj rozdelí do viacerých obrázkov (po 15 výrezov pod sebou, po 6 vedľa seba). Sťahuje cez nástroje archívu
a brzdu (tools/slusne.py) – sťahuj len rozsah, ktorý potrebuješ.
"""
import glob, os, re, shutil, subprocess, sys, tempfile
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
VYSKA_DILU = 1500 # sloupce: nejvyšší díl pruhu v px (víc Claude zmenší a drobné písmo se ztratí)
PREKRYV = 80      # sloupce: překryv dílů a pruhů v px
NA_OBRAZEK = 15   # výřezů pod sebou na jeden obrázek (víc už Claude nepřečte)
VEDLE = 6         # výřezů vedle sebe na jeden obrázek


def magick():
    m = (shutil.which("magick") or next(iter(sorted(glob.glob(r"C:\Program Files\ImageMagick*\magick.exe"))), None)
         or (os.name != "nt" and shutil.which("convert")))   # ImageMagick 6 bez magick; na Windows je convert.exe jiný program
    if not m:
        sys.exit("Chýba ImageMagick (príkaz magick). Nainštaluj ho (macOS: brew install imagemagick, "
                 "Windows: winget install ImageMagick.ImageMagick a reštart Claude Code) a spusti nástroj znova.")
    return m


def pismo():
    """Súbor s písmom pre čísla snímok (ImageMagick z Homebrew predvolené písmo nemá); None = popisky bez písma nejdú."""
    for vzor in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
                 "/System/Library/Fonts/Helvetica.ttc", r"C:\Windows\Fonts\arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/**/DejaVuSans.ttf",
                 "/usr/share/fonts/**/*.ttf"):
        f = next(iter(sorted(glob.glob(vzor, recursive=True))), None)
        if f:
            return f
    return None


PISMO = pismo()


AHMP_KONIEC = ("AHMP: starý katalóg skončil 30. 11. 2026, nový je len v prehliadači – mapu zlož zo snímok obrazovky: "
               "mapa_knihy.py soubory pracovni/x_*.png (reference/portaly.md, AHMP)")


def _pocet(n, jeden, dva, vela):
    """„1 snímka“, „3 snímky“, „5 snímok“ – slovenský tvar podľa počtu (1 / 2–4 / 5+)."""
    return f"{n} " + (jeden if n == 1 else dva if 2 <= n <= 4 else vela)


def stahni(archiv, kniha, n, vyrez, ostre, out):
    """Výrez snímky n nástrojom archívu (cez jeho brzdu). Vracia True, keď obrázok vznikol."""
    v = ",".join(f"{x:g}" for x in vyrez)
    if archiv == "aron":
        cmd = ["aron_img.py", kniha, str(n), "1" if ostre else "2", out, v]
    elif archiv == "pf":
        cmd = ["portafontium.py", "snimek", kniha, str(n), out, v] + ([] if ostre else ["nahled"])
    else:
        sys.exit(f"neznámy archív „{archiv}“ – aron, pf alebo soubory")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, cmd[0]), *cmd[1:]],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 3:   # brzda: archiv nás zastavil – nic dalšího nestahovat
        sys.stderr.write(r.stderr)
        sys.exit(3)
    if r.returncode or not os.path.exists(out):
        chyba = (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["?"])[-1]
        print(f"  snímka {n}: nepodarilo sa ({chyba})", file=sys.stderr)
        return False
    return True


def oznac(M, src, n, vyrez, vedle, out):
    """Výrez (pri súboroch oreže) a pripíše číslo snímky: pod sebou vľavo, vedľa seba hore."""
    args = [M, src + "[0]"]
    if vyrez:
        r = subprocess.run([M, src + "[0]", "-format", "%w %h", "info:"], capture_output=True, text=True)
        try:
            W, H = map(int, r.stdout.split())
        except ValueError:
            print(f"  {src}: nie je obrázok", file=sys.stderr)
            return False
        x0, y0, x1, y1 = vyrez
        args += ["-crop", f"{round((x1 - x0) * W)}x{round((y1 - y0) * H)}+{round(x0 * W)}+{round(y0 * H)}", "+repage"]
    args += ["-resize", "1600x>", "-background", "white", "-fill", "#B00000", "-pointsize", "40"]
    args += ["-font", PISMO] if PISMO else []
    if not PISMO:   # bez písma aspoň okraj; pořadí výřezů vypíše main()
        args += ["-gravity", "West", "-splice", "8x0"]
    elif vedle:
        args += ["-gravity", "North", "-splice", "0x56", "-annotate", "+0+6", f"sn. {n}"]
    else:
        args += ["-gravity", "West", "-splice", "170x0", "-annotate", "+12+0", f"sn. {n}"]
    args += ["-bordercolor", "#888", "-border", "2", out]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(f"  snímka {n}: ImageMagick zlyhal ({(r.stderr.strip().splitlines() or ['?'])[-1]})", file=sys.stderr)
    return r.returncode == 0


def hranice_sloupcu(text):
    """„4“ -> 4 rovnaké pruhy; „0.3,0.55,0.8“ -> vnútorné hranice (zlomky 0–1). Vracia zoznam hraníc vrátane 0 a 1."""
    try:
        if "," not in text and "." not in text:
            n = int(text)
            if not 2 <= n <= 12:
                raise ValueError
            return [k / n for k in range(n + 1)]
        h = [float(v) for v in text.split(",")]
    except ValueError:
        sys.exit(f"--sloupce „{text}“: počet pruhov 2–12, alebo hranice ako zlomky 0–1 („0.3,0.55,0.8“)")
    if not all(0 < x < 1 for x in h) or h != sorted(set(h)):
        sys.exit(f"--sloupce „{text}“: hranice musia byť rastúce zlomky medzi 0 a 1")
    return [0.0] + h + [1.0]


def rozrez(M, src, n, vyrez, hranice, koren):
    """Rozreže snímku (pri súboroch najprv výrez) na zvislé pruhy v plnom rozlíšení, dlhé pruhy na diely s prekryvom.
    Vracia zoznam (súbor, popis)."""
    r = subprocess.run([M, src + "[0]", "-format", "%w %h", "info:"], capture_output=True, text=True)
    try:
        W, H = map(int, r.stdout.split())
    except ValueError:
        print(f"  {src}: nie je obrázok", file=sys.stderr)
        return []
    x0, y0, x1, y1 = vyrez or (0, 0, 1, 1)
    ox, oy, w, h = round(x0 * W), round(y0 * H), round((x1 - x0) * W), round((y1 - y0) * H)
    pocet = max(1, -(-(h - PREKRYV) // (VYSKA_DILU - PREKRYV)))
    vyska = -(-(h + (pocet - 1) * PREKRYV) // pocet)
    vysledek = []
    for k in range(len(hranice) - 1):
        a = max(0, round(hranice[k] * w) - (PREKRYV // 2 if k else 0))
        b = min(w, round(hranice[k + 1] * w) + (PREKRYV // 2 if k < len(hranice) - 2 else 0))
        for d in range(pocet):
            top = min(d * (vyska - PREKRYV), max(0, h - vyska))
            popis = f"sn. {n} · stĺpec {k + 1}/{len(hranice) - 1}" + (f" · diel {d + 1}/{pocet}" if pocet > 1 else "")
            cil = f"{koren}_sn{n}_s{k + 1}" + (f"_{d + 1}" if pocet > 1 else "") + ".jpg"
            args = [M, src + "[0]", "-crop", f"{b - a}x{min(vyska, h)}+{ox + a}+{oy + top}", "+repage",
                    "-background", "white", "-fill", "#B00000", "-pointsize", "32"]
            if PISMO:
                args += ["-font", PISMO, "-gravity", "North", "-splice", "0x48", "-annotate", "+0+6", popis]
            args += ["-quality", "92", cil]
            r = subprocess.run(args, capture_output=True, text=True)
            if r.returncode:
                print(f"  {popis}: ImageMagick zlyhal ({(r.stderr.strip().splitlines() or ['?'])[-1]})", file=sys.stderr)
            else:
                vysledek.append((cil, popis))
    return vysledek


def main(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    vyrez, vedle, ostre, out, rest, sloupce = None, "--vedle" in a, "--ostre" in a, None, [], None
    i = 0
    while i < len(a):
        if a[i] == "--vyrez" and i + 1 < len(a):
            try:
                vyrez = tuple(float(v) for v in a[i + 1].split(","))
            except ValueError:
                vyrez = ()
            if len(vyrez) != 4 or not (0 <= vyrez[0] < vyrez[2] <= 1 and 0 <= vyrez[1] < vyrez[3] <= 1):
                sys.exit(f"--vyrez „{a[i + 1]}“ zadaj ako x0,y0,x1,y1 (zlomky 0–1, x0 < x1, y0 < y1), nie pixely")
            i += 2
        elif a[i] == "--sloupce" and i + 1 < len(a):
            sloupce, i = hranice_sloupcu(a[i + 1]), i + 2
        elif a[i] == "-o" and i + 1 < len(a):
            out, i = a[i + 1], i + 2
        elif a[i] in ("--vedle", "--ostre"):
            i += 1
        else:
            rest.append(a[i]); i += 1
    if not rest:
        sys.exit(__doc__)
    if rest[0] == "ahmp":   # pred hľadaním ImageMagicku – hláška má platiť aj bez neho
        sys.exit(AHMP_KONIEC)
    M = magick()
    if sloupce:
        return main_sloupce(M, rest, vyrez, sloupce, out)
    tmp = tempfile.mkdtemp(prefix="mapa_")
    try:
        dily, cisla = [], []
        if rest[0] == "soubory":
            soubory = rest[1:]
            if not soubory:
                sys.exit("mapa_knihy.py soubory <obrázok> [<obrázok> …]")
            vyrez = vyrez or (0, 0, 1, 0.15)
            for j, f in enumerate(soubory):
                n = (re.findall(r"\d+", os.path.basename(f)) or [str(j + 1)])[-1]
                p = os.path.join(tmp, f"d{j:04d}.png")
                if oznac(M, f, n, vyrez, vedle, p):
                    dily.append(p); cisla.append(n)
            nazev = "soubory"
        else:
            if len(rest) < 4:
                sys.exit(__doc__)
            archiv, kniha = rest[0], rest[1]
            try:
                od, do = int(rest[2]), int(rest[3])
                krok = int(rest[4]) if len(rest) > 4 else 10
            except ValueError:
                sys.exit("od, do a krok sú čísla snímok")
            if od > do or krok < 1:
                sys.exit("rozsah: od ≤ do, krok aspoň 1")
            snimky = list(range(od, do + 1, krok))
            if len(snimky) > 60:
                sys.exit(f"{_pocet(len(snimky), 'snímka', 'snímky', 'snímok')} je priveľa – zväčši krok alebo zúž rozsah (šetri archív)")
            vyrez = vyrez or (0, 0, 1, 0.15)
            print(f"sťahujem {_pocet(len(snimky), 'výrez', 'výrezy', 'výrezov')} ({archiv} {kniha}, snímky {od}–{do} po {krok}) …", file=sys.stderr)
            for n in snimky:
                s = os.path.join(tmp, f"s{n:05d}.jpg")
                p = os.path.join(tmp, f"d{n:05d}.png")
                if stahni(archiv, kniha, n, vyrez, ostre, s) and oznac(M, s, n, None, vedle, p):
                    dily.append(p); cisla.append(n)
            nazev = f"{archiv}_{re.sub(r'[^A-Za-z0-9-]', '', kniha)[:24]}_{od}-{do}"
        if not dily:
            sys.exit("žiadny výrez nevznikol")
        out = out or os.path.join(ROOT, "pracovni", f"mapa_{nazev}.jpg")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        po = VEDLE if vedle else NA_OBRAZEK
        skupiny = [(dily[k:k + po], cisla[k:k + po]) for k in range(0, len(dily), po)]
        koren, pripona = os.path.splitext(out)
        for k, (sk, cs) in enumerate(skupiny):
            cil = out if len(skupiny) == 1 else f"{koren}_{k + 1}{pripona or '.jpg'}"
            subprocess.run([M, *sk, "-background", "white", "+append" if vedle else "-append", "-quality", "85", cil], check=True)
            print(cil, "– snímky", ", ".join(map(str, cs)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main_sloupce(M, rest, vyrez, hranice, out):
    """Register po stĺpcoch: plné rozlíšenie, každý pruh ako samostatný obrázok."""
    tmp = tempfile.mkdtemp(prefix="sloupce_")
    try:
        if rest[0] == "soubory":
            soubory = rest[1:]
            if not soubory:
                sys.exit("mapa_knihy.py soubory <obrázok> [<obrázok> …] --sloupce N")
            snimky = [((re.findall(r"\d+", os.path.basename(f)) or [str(j + 1)])[-1], f, vyrez)
                      for j, f in enumerate(soubory)]
            nazev = re.sub(r"[^A-Za-z0-9-]", "", os.path.splitext(os.path.basename(soubory[0]))[0])[:30] or "soubory"
        else:
            if len(rest) < 4:
                sys.exit(__doc__)
            archiv, kniha = rest[0], rest[1]
            try:
                od, do = int(rest[2]), int(rest[3])
                krok = int(rest[4]) if len(rest) > 4 else 1
            except ValueError:
                sys.exit("od, do a krok sú čísla snímok")
            if od > do or krok < 1:
                sys.exit("rozsah: od ≤ do, krok aspoň 1")
            cisla = list(range(od, do + 1, krok))
            if len(cisla) > 4:
                sys.exit(f"--sloupce: {_pocet(len(cisla), 'snímka', 'snímky', 'snímok')} je priveľa – najviac 4 (každá dá niekoľko obrázkov v plnom rozlíšení)")
            snimky = []
            for n in cisla:
                s = os.path.join(tmp, f"s{n:05d}.jpg")
                if stahni(archiv, kniha, n, vyrez or (0, 0, 1, 1), True, s):
                    snimky.append((n, s, None))   # výřez už udělal archiv
            nazev = f"{archiv}_{re.sub(r'[^A-Za-z0-9-]', '', kniha)[:24]}"
        out = out or os.path.join(ROOT, "pracovni", f"sloupce_{nazev}.jpg")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        koren = os.path.splitext(out)[0]
        vse = []
        for n, f, v in snimky:
            vse += rozrez(M, f, n, v, hranice, koren)
        if not vse:
            sys.exit("žiadny pruh nevznikol")
        for cil, popis in vse:
            print(cil, "–", popis)
        print("Čítaj každý pruh zvlášť, riadok po riadku; „v registri nie je“ píš až po prečítaní všetkých pruhov.", file=sys.stderr)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1:])
