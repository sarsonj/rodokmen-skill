#!/usr/bin/env python3
"""Židovské matriky, kontrolní matriky a familiantské knihy z webu zayt.org – bez prohlížeče.

Použití (z kořene projektu):
  zayt.py hledej "<obec>" [matriky|kontrolni|familianti]
                                   -> knihy, které obec uvádějí (bez sbírky prohledá všechny tři): adresa knihy, název,
                                      sídlo, počet snímků, trvalý odkaz Národního archivu
  zayt.py info <kniha>             -> název, obce knihy, počet snímků, odkaz do Národního archivu
  zayt.py snimek <kniha> <snímek> <zmenseni> <vystup.jpg>
                                   -> zmenseni 0 plné rozlišení (čtení, výřez), 1 poloviční (orientace), 2 čtvrtinové
  zayt.py prehled <kniha> <od>-<do> <vystup.jpg> [x0,y0,x1,y1]
                                   -> stejný výřez z několika snímků vedle sebe (nejvýš 20 naráz, poloviční rozlišení);
                                      bez zlomků místo, kde mívá familiantská kniha jméno familianta
  <kniha> = adresa knihy z „hledej“ (i celá adresa z prohlížeče), např. jewish-registers-1784-1949/o-2902
Stahuj jen snímky, které čteš, ne celé knihy. Návod: reference/portaly.md, Židovské matriky.
"""
import glob, json, math, os, re, shutil, subprocess, sys, tempfile, unicodedata, urllib.error, urllib.parse, urllib.request
import concurrent.futures as cf
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování (společný limit dotazů, tools/slusne.py)
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

WEB = "https://zayt.org"
SBIRKY = {   # zkratka: (číslo sbírky v API, popis)
    "matriky": (1, "Židovské matriky 1784–1949"),
    "kontrolni": (2, "Židovské kontrolní matriky 1780–1911 (vedli je katoličtí faráři)"),
    "familianti": (8, "Familiantské knihy 1811–1848 (Čechy)"),
}
JMENO = (0.13, 0.13, 0.28, 0.45)   # x0,y0,x1,y1: jméno familianta na levé straně otevřené knihy
NAJEDNOU, SLOUPCU, VYPIS = 20, 5, 50


def magick():
    """Cesta k ImageMagicku; když chybí, skončí hned (před stahováním) srozumitelnou hláškou."""
    m = (shutil.which("magick") or next(iter(sorted(glob.glob(r"C:\Program Files\ImageMagick*\magick.exe"))), None)
         or (os.name != "nt" and shutil.which("convert")))   # ImageMagick 6 bez magick; na Windows je convert.exe jiný program
    if not m:
        sys.exit("Chybí ImageMagick (příkaz magick). Nainstaluj ho (macOS: brew install imagemagick, "
                 "Windows: winget install ImageMagick.ImageMagick a restart Claude Code) a spusť nástroj znovu.")
    return m


def get(url):
    """Obsah adresy. Odmítnutí (403/429/503) web v brzdě zastaví a nástroj skončí; 404 vyhodí HTTPError."""
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": slusne.UA}), timeout=30).read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429, 503):   # nezkoušet znovu (brzda sama 403 u obrázku nezastaví)
            slusne.zastav(urllib.parse.urlsplit(url).hostname, f"HTTP {e.code}")
        raise


def get_snimek(url):
    """Soubor snímku. Část knih leží na serveru pod /partial/ – zkusí se, jen když je na běžné cestě 404."""
    try:
        return get(url)
    except urllib.error.HTTPError as e:
        if e.code != 404 or "/partial/" in url:
            raise
        return get(url.replace("files.zayt.org/", "files.zayt.org/partial/", 1))


def bez_diakritiky(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


def dotaz(text, sbirka):
    q = json.dumps({"query": {"searchTerm": text, "hasFilters": False}, "collectionID": SBIRKY[sbirka][0],
                    "range": [0, VYPIS - 1]}, ensure_ascii=False, separators=(",", ":"))
    return json.loads(get(f"{WEB}/api/books?q={urllib.parse.quote(q)}"))


def hledej(text, sbirky):
    for s in sbirky:
        d = dotaz(text, s)
        if not d["books"] and bez_diakritiky(text) != text:   # názvy familiantských knih najde web jen bez diakritiky
            d = dotaz(bez_diakritiky(text), s)
        print(f"== {SBIRKY[s][1]}: {d['count']}")
        for b in d["books"]:
            print(f"{b['full_slug']} | {b['title']} | {b['place']} | {b['num_pages']} snímků | "
                  f"{b.get('vademecum_permalink') or 'bez odkazu NA'}")
        if d["count"] > len(d["books"]):
            print(f"… vypsáno prvních {len(d['books'])}, zúži hledání (část Prahy, sousední obec)")


def adresa_knihy(arg):
    """„sbirka/kniha“ nebo adresa z prohlížeče -> „sbirka/kniha“."""
    if "://" in arg:
        u = urllib.parse.urlsplit(arg)
        if u.scheme != "https" or u.hostname not in ("zayt.org", "www.zayt.org"):
            sys.exit(f"Adresa musí být z https://zayt.org, ne {arg[:80]}")
        arg = u.path
    m = re.fullmatch(r"/?(?:collections/)?([a-z0-9-]+/[a-z0-9-]+)/?", arg.split("?")[0])
    if not m:
        sys.exit(f"Nerozumím adrese knihy „{arg[:80]}“ – čekám např. jewish-registers-1784-1949/o-2902 (vypíše ji „hledej“).")
    return m.group(1)


def rozeber_knihu(html):
    """Údaje o knize z její stránky: název, sídlo, obce, odkaz NA a adresy snímků {číslo: adresa}."""
    def pole(klic):
        m = re.search(rf'[{{,]{klic}:("(?:[^"\\]|\\.)*")', html)
        return json.loads(m.group(1)) if m else ""
    m = re.search(r'alternate_places:(\[(?:"(?:[^"\\]|\\.)*",?)*\])', html)
    return {"nazev": pole("title"), "sidlo": pole("place"), "obce": json.loads(m.group(1)) if m else [],
            "odkaz": pole("vademecum_permalink"),
            "snimky": {int(n): u.rstrip("/") for n, u in
                       re.findall(r'page_number:(\d+),url:"(https://files\.zayt\.org/[A-Za-z0-9/_.-]+)"', html)}}


def kniha(arg):
    adresa = adresa_knihy(arg)
    try:
        k = rozeber_knihu(get(f"{WEB}/collections/{adresa}").decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.exit(f"Kniha {adresa} na zayt.org není (HTTP {e.code}) – najdi ji přes „hledej“.")
    if not k["snimky"]:
        sys.exit(f"Na stránce knihy {adresa} nejsou adresy snímků – web se možná změnil. Otevři ji v prohlížeči: "
                 f"{WEB}/collections/{adresa}")
    return adresa, k


def snimek_knihy(k, n):
    if n not in k["snimky"]:
        sys.exit(f"Snímek {n} v knize není (má {min(k['snimky'])}–{max(k['snimky'])}).")
    return k["snimky"][n]


def uroven(W, H, T, red):
    """Zoomify: (číslo úrovně, šířka, výška, pořadí první dlaždice úrovně) pro zmenšení 0, 1, 2…"""
    dims, w, h = [], W, H
    while True:
        dims.append((w, h))
        if w <= T and h <= T:
            break
        w, h = max(1, w // 2), max(1, h // 2)
    dims = dims[::-1]
    L = max(0, len(dims) - 1 - red)
    return (L, *dims[L], sum(math.ceil(a / T) * math.ceil(b / T) for a, b in dims[:L]))


def stahni(base, red, out, vyrez, MAGICK):
    """Složí snímek (nebo jen jeho výřez ve zlomcích) z dlaždic; stáhne jen dlaždice, které výřez potřebuje."""
    x = get_snimek(base + "/ImageProperties.xml").decode()
    W, H, T = (int(re.search(fr'{k}="(\d+)"', x).group(1)) for k in ("WIDTH", "HEIGHT", "TILESIZE"))
    L, w, h, start = uroven(W, H, T, red)
    nx = math.ceil(w / T)
    x0, y0, x1, y1 = (round(a * b) for a, b in zip(vyrez, (w, h, w, h)))
    sloupce, radky = range(x0 // T, (x1 - 1) // T + 1), range(y0 // T, (y1 - 1) // T + 1)
    d = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out)))
    try:   # dočasnou složku uklidit i při výpadku sítě nebo chybě ImageMagicku
        def dlazdice(yx):
            y, xx = yx
            data = get_snimek(f"{base}/TileGroup{(start + y * nx + xx) // 256}/{L}-{xx}-{y}.jpg")
            with open(os.path.join(d, f"{y:03d}_{xx:03d}.jpg"), "wb") as fh:
                fh.write(data)
        with cf.ThreadPoolExecutor(4) as ex:   # tempo hlídá brzda
            list(ex.map(dlazdice, [(y, xx) for y in radky for xx in sloupce]))
        # +append/-append místo montage (na ImageMagicku 7.1.2 padá bez písma), po řádcích kvůli délce příkazu na Windows
        rady = []
        for y in radky:
            rady.append(f"row{y:03d}.miff")
            subprocess.run([MAGICK, *[f"{y:03d}_{xx:03d}.jpg" for xx in sloupce], "+append", rady[-1]], check=True, cwd=d)
        subprocess.run([MAGICK, *rady, "-append", "-crop",
                        f"{x1 - x0}x{y1 - y0}+{x0 - sloupce[0] * T}+{y0 - radky[0] * T}", "+repage", "-quality", "88",
                        os.path.abspath(out)], check=True, cwd=d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return x1 - x0, y1 - y0


def prehled(k, od, do, out, vyrez):
    cisla = list(range(od, do + 1))
    for n in cisla:
        snimek_knihy(k, n)
    MAGICK = magick()
    d = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out)))
    try:
        rozmery = [stahni(k["snimky"][n], 1, os.path.join(d, f"{n:04d}.jpg"), vyrez, MAGICK) for n in cisla]
        sir, vys = max(r[0] for r in rozmery), max(r[1] for r in rozmery)
        rady = []
        for i in range(0, len(cisla), SLOUPCU):
            rada = cisla[i:i + SLOUPCU]
            rady.append(f"rada{i:04d}.miff")
            subprocess.run([MAGICK, *[f"{n:04d}.jpg" for n in rada], "-background", "white", "-gravity", "NorthWest",
                            "-extent", f"{sir + 8}x{vys + 8}", "+append", rady[-1]], check=True, cwd=d)
            print(f"řada {i // SLOUPCU + 1}: snímky {', '.join(map(str, rada))}")
        subprocess.run([MAGICK, *rady, "-background", "white", "-append", "-quality", "88", os.path.abspath(out)],
                       check=True, cwd=d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print(out)


def zlomky(s):
    try:
        v = tuple(float(a) for a in s.split(","))
    except ValueError:
        v = ()
    if len(v) != 4 or not (0 <= v[0] < v[2] <= 1 and 0 <= v[1] < v[3] <= 1):
        sys.exit("Výřez zadej jako zlomky stránky x0,y0,x1,y1 (0–1, levý horní a pravý dolní roh), např. 0.1,0.1,0.5,0.4")
    return v


def vystup(out):
    if not os.path.isdir(os.path.dirname(os.path.abspath(out))):
        sys.exit(f"Složka pro {out} neexistuje.")
    return out


def main():
    a = sys.argv[1:]
    prikaz = a[0] if a else ""
    if prikaz == "hledej" and len(a) in (2, 3) and a[1].strip() and (len(a) == 2 or a[2] in SBIRKY):
        return hledej(a[1].strip(), [a[2]] if len(a) == 3 else list(SBIRKY))
    if prikaz == "info" and len(a) == 2:
        adresa, k = kniha(a[1])
        print(f"{k['nazev']}\nsídlo: {k['sidlo']}\nobce: {'; '.join(k['obce']) or '–'}\nsnímků: {len(k['snimky'])}\n"
              f"zayt.org: {WEB}/collections/{adresa}\nNárodní archiv: {k['odkaz'] or '–'}")
        return None
    if prikaz == "snimek" and len(a) == 5 and a[2].isdigit() and a[3] in ("0", "1", "2", "3"):
        out, MAGICK = vystup(a[4]), magick()
        adresa, k = kniha(a[1])
        w, h = stahni(snimek_knihy(k, int(a[2])), int(a[3]), out, (0, 0, 1, 1), MAGICK)
        print(out, w, h, f"\nodkaz: {WEB}/collections/{adresa}?p={a[2]}")
        return None
    m = re.fullmatch(r"(\d+)-(\d+)", a[2]) if prikaz == "prehled" and len(a) in (4, 5) else None
    if m:
        vyrez, out = zlomky(a[4]) if len(a) == 5 else JMENO, vystup(a[3])
        if not 0 < int(m[2]) - int(m[1]) + 1 <= NAJEDNOU:
            sys.exit(f"Najednou nejvýš {NAJEDNOU} snímků (od-do, např. 3-22).")
        return prehled(kniha(a[1])[1], int(m[1]), int(m[2]), out, vyrez)
    sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        sys.exit(f"zayt.org vrátil HTTP {e.code}: {e.url[:160]}")
    except urllib.error.URLError as e:
        sys.exit(f"zayt.org neodpovídá ({e.reason}) – zkus to později.")
