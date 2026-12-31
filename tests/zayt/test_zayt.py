#!/usr/bin/env python3
"""Testy tools/zayt.py – bez sítě (stránka knihy, API i dlaždice jsou napodobené).
Spuštění z kořene repa:
  python3 -I tests/zayt/test_zayt.py skills/rodokmen/tools
"""
import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.parse
TOOLS = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen/tools")
tmp = tempfile.mkdtemp()
os.environ["SLUSNE_STAV"], os.environ["RODOKMEN_SNIMKY"] = os.path.join(tmp, "stav"), os.path.join(tmp, "snimky")
sys.path.insert(0, TOOLS)
import zayt  # noqa: E402
ok = celkem = 0


def check(nazev, podminka, vystup=""):
    global ok, celkem
    celkem += 1
    ok += bool(podminka)
    print(("OK   " if podminka else "CHYBA"), nazev, "" if podminka else f"\n{vystup}")


def spust(*a):
    """Spustí zayt.main() s argumenty a -> (návratový text nebo hláška)."""
    o = io.StringIO()
    sys.argv = ["zayt.py", *map(str, a)]
    with contextlib.redirect_stdout(o):
        try:
            zayt.main()
        except SystemExit as e:
            return o.getvalue() + str(e)
    return o.getvalue()


HTML = ('data:{book:{id:1,slug:"z-9",title:"Z 1784-1794 \\"opis\\"",vademecum_permalink:"https://vademecum.nacr.cz/x?xid=1",'
        'num_pages:2,place:"Vzorov, o. Vzor",alternate_places:["Horní Ves","Dolní Ves"],error_tags:[]},pages:['
        '{id:1,book_id:1,page_number:1,url:"https://files.zayt.org/s/books/9/p1/",rotation:0},'
        '{id:2,book_id:1,page_number:2,url:"https://files.zayt.org/s/books/9/p2/",rotation:0}]')
k = zayt.rozeber_knihu(HTML)
check("stránka knihy: název, obce, odkaz, snímky", k["nazev"] == 'Z 1784-1794 "opis"' and k["sidlo"] == "Vzorov, o. Vzor"
      and k["obce"] == ["Horní Ves", "Dolní Ves"] and k["snimky"][2] == "https://files.zayt.org/s/books/9/p2", k)
for a in ("sb-1/z-9", "/collections/sb-1/z-9", "https://zayt.org/collections/sb-1/z-9?p=3"):
    check(f"adresa knihy {a}", zayt.adresa_knihy(a) == "sb-1/z-9")
check("cizí web odmítne", "zayt.org" in spust("info", "https://example.com/collections/sb-1/z-9"))

# dlaždice: počty podle NUMTILES skutečných snímků (326 a 436)
for W, H, pocet in ((4387, 3284, 326), (5183, 3733, 436)):
    L, w, h, start = zayt.uroven(W, H, 256, 0)
    check(f"počet dlaždic {W}x{H}", start + -(-w // 256) * -(-h // 256) == pocet, start)
check("poloviční rozlišení", zayt.uroven(4387, 3284, 256, 1)[1:3] == (2193, 1642))
check("malý snímek: zmenšení nejde pod nejmenší úroveň", zayt.uroven(200, 100, 256, 2) == (0, 200, 100, 0))

# hledání: s diakritikou nic -> druhý dotaz bez ní
dotazy = []


def api(url):
    q = json.loads(urllib.parse.unquote(url.split("?q=")[1]))
    dotazy.append(q["query"]["searchTerm"])
    b = {"full_slug": "fam/4", "title": "Nový Bydžov (fol. 4)", "place": "Bydžov", "num_pages": 5, "vademecum_permalink": None}
    return json.dumps({"books": [b], "count": 1} if q["query"]["searchTerm"] == "Novy Bydzov" else {"books": [], "count": 0}).encode()


get = zayt.get
zayt.get = api
o = spust("hledej", "Nový Bydžov", "familianti")
check("hledání zkusí i tvar bez diakritiky", dotazy == ["Nový Bydžov", "Novy Bydzov"] and "fam/4 | Nový Bydžov (fol. 4)" in o, o)
check("neznámá sbírka -> návod", "Použití" in spust("hledej", "Nový Bydžov", "xyz"))
check("přehled: nejvýš 20 snímků", "nejvýš 20" in spust("prehled", "sb-1/z-9", "1-21", os.path.join(tmp, "x.jpg")))
check("špatný výřez", "zlomky" in spust("prehled", "sb-1/z-9", "1-2", os.path.join(tmp, "x.jpg"), "0.5,0,0.1,1"))

# odmítnutí (403) u dlaždice zastaví web v brzdě
def odmitni(req, timeout=0):
    raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)


puvodni, zayt.urllib.request.urlopen = zayt.urllib.request.urlopen, odmitni
try:
    with contextlib.redirect_stderr(io.StringIO()):
        get("https://files.zayt.org/s/books/9/p1/TileGroup0/0-0-0.jpg")
    check("403 u dlaždice zastaví web", False, "neskončilo")
except SystemExit as e:
    check("403 u dlaždice zastaví web", e.code == zayt.slusne.KOD)
zayt.urllib.request.urlopen = puvodni

# složení snímku z dlaždic (jen s ImageMagickem); kniha leží pod /partial/
M = shutil.which("magick")
if M:
    W, H = 700, 520
    subprocess.run([M, "-size", f"{W}x{H}", "gradient:red-blue", "-depth", "8", os.path.join(tmp, "vzor.png")], check=True)
    stazeno = []

    def server(url):
        if "/collections/" in url:
            return HTML.encode()
        if "/partial/" not in url:
            raise urllib.error.HTTPError(url, 404, "", {}, None)
        if url.endswith(".xml"):
            return f'<IMAGE_PROPERTIES WIDTH="{W}" HEIGHT="{H}" TILESIZE="256"/>'.encode()
        L, x, y = map(int, re.search(r"TileGroup0/(\d)-(\d+)-(\d+)\.jpg$", url).groups())
        stazeno.append((L, x, y))
        z = 2 - L
        r = subprocess.run([M, os.path.join(tmp, "vzor.png"), "-resize", f"{W >> z}x{H >> z}!", "-crop",
                            f"256x256+{x * 256}+{y * 256}", "+repage", "-quality", "95", "jpg:-"], check=True, capture_output=True)
        return r.stdout

    def rozdil(a, b):
        r = subprocess.run([M, "compare", "-metric", "RMSE", a, b, "null:"], capture_output=True, text=True)
        return float(re.search(r"\(([\d.e-]+)\)", r.stderr)[1])

    zayt.get = server
    out = os.path.join(tmp, "plny.jpg")
    o = spust("snimek", "sb-1/z-9", "1", "0", out)
    check("celý snímek: rozměr a obsah (i z /partial/)", "700 520" in o and rozdil(out, os.path.join(tmp, "vzor.png")) < 0.03, o)
    check("odkaz na snímek", "https://zayt.org/collections/sb-1/z-9?p=1" in o, o)
    stazeno.clear()
    o = spust("prehled", "sb-1/z-9", "1-2", os.path.join(tmp, "p.jpg"), "0,0,0.5,0.5")
    check("přehled: popis řady a jen potřebné dlaždice", "řada 1: snímky 1, 2" in o and set(stazeno) == {(1, 0, 0)}, (o, stazeno))
    check("snímek mimo knihu", "v knize není" in spust("snimek", "sb-1/z-9", "7", "0", out))
else:
    print("–     složení snímku přeskočeno (chybí ImageMagick)")
shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} z {celkem} v pořádku")
sys.exit(0 if ok == celkem else 1)
