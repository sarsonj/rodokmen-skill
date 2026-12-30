#!/usr/bin/env python3
"""Místo na disku: záloha textů, úklid obrázků a konverzací. Bez --proved nic nemění, jen vypíše, co by udělal.

Použití (z kořene projektu):
  uklid.py stav                              -> co kolik zabírá (projekt, mezipaměť, konverzace)
  uklid.py zaloha [--proved]                 -> texty z pracovni/ (výsledky pomocníků, seznamy, skripty) uloží do
                                                historie projektu; obrázky ne. Na GitHub pak: git push
  uklid.py obrazky [--dny 2] [--nechat mza,trebon,ahmp] [--proved]
                                             -> smaže obrázky v pracovni/, které nejsou jmenované v žádném textu,
                                                nejsou stopa (ne_*, nalez_*) ani čerstvé a jdou stáhnout znovu
  uklid.py png [--dny 2] [--proved]          -> velké PNG v pracovni/ převede na JPG 90 % (převod, kontrola, teprve
                                                pak smaže PNG); jmenované v textech nechá
  uklid.py konverzace                        -> konverzace Claude Code k tomuto projektu a jejich velikost
  uklid.py konverzace <id> --archiv          -> uloží celý text konverzace i pomocníků bez snímků do
                                                archiv_konverzaci/<datum>_<id>.tar.gz a ověří ho
  uklid.py konverzace <id> --smazat [--proved]
                                             -> smaže přepis z disku; jen s ověřeným archivem, nikdy běžící nebo
                                                čerstvou (24 h) konverzaci

Snímky v konverzaci zaberou desítkykrát víc než text: obrázek načtený do konverzace se do přepisu uloží dvakrát
a snímek z prohlížeče navíc jako soubor. Zápisy, výřezy a zdroje jsou v projektu, snímky jdou otevřít znovu.
Obrázky, které uživatel vložil přímo do zprávy, archiv uloží jako soubory.
"""
import base64, collections, glob, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, time

for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PRAC = os.path.join(ROOT, "pracovni")
ARCHIV = os.path.join(ROOT, "archiv_konverzaci")
CLAUDE = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
TEXTY = (".md", ".txt", ".json", ".py", ".sh", ".tsv", ".csv", ".patch", ".ts", ".js")
OBRAZKY = (".jpg", ".jpeg", ".png", ".jp2", ".tif", ".webp")
MAX_TEXT = 2_000_000                      # větší „text“ bývá stažená data, ne výsledek
B64 = re.compile(rb"[A-Za-z0-9+/]{3000}")  # obrázek zabalený v json (z prohlížeče) do historie nepatří
# vložený snímek (JPG, PNG, GIF, WebP) nebo PDF; jiný dlouhý text zůstane
SNIMEK = re.compile(rb'"(?:/9j/|iVBOR|R0lGOD|UklGR|JVBER)[A-Za-z0-9+/=]{2000,}"')
NAHRADA = b'"[snimek vynechan]"'


def mb(n):
    return f"{n / 1e6:.1f} MB" if n < 1e9 else f"{n / 1e9:.2f} GB"


def soubory(koren):
    """Všechny běžné soubory pod složkou (odkazy jinam se nesledují)."""
    for d, ds, fs in os.walk(koren):
        ds[:] = [x for x in ds if not os.path.islink(os.path.join(d, x))]
        for f in fs:
            p = os.path.join(d, f)
            if not os.path.islink(p) and os.path.isfile(p):
                yield p


def velikost(cesta):
    if os.path.isfile(cesta):
        return os.path.getsize(cesta)
    return sum(os.path.getsize(p) for p in soubory(cesta))


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


# ---------- záloha textů ----------
def zaloha(proved):
    vzit, vynechat = [], []
    for p in sorted(soubory(PRAC)):
        casti = rel(p).split("/")[1:]
        if any(c.startswith(".") or c in ("node_modules", "__pycache__") for c in casti):
            continue
        if os.path.splitext(p)[1].lower() not in TEXTY:
            continue
        with open(p, "rb") as f:
            data = f.read(MAX_TEXT + 1)
        (vynechat if len(data) > MAX_TEXT or B64.search(data) else vzit).append(p)
    print(f"Texty v pracovni/: {len(vzit)} souborů, {mb(sum(map(os.path.getsize, vzit)))}")
    for p in vynechat:
        print(f"  vynechávám (příliš velké nebo obsahuje obrázek): {rel(p)} {mb(os.path.getsize(p))}")
    if not vzit:
        return
    if not proved:
        return print("Jen výpis. Uložit do historie: uklid.py zaloha --proved")
    seznam = "\0".join(map(rel, vzit)).encode()
    git = ["git", "-C", ROOT]
    od = ["--pathspec-from-file=-", "--pathspec-file-nul"]
    subprocess.run(git + ["--literal-pathspecs", "add", "-f"] + od, input=seznam, check=True)
    zmena = subprocess.run(git + ["diff", "--cached", "--quiet", "--", "pracovni"]).returncode
    if not zmena:
        return print("Vše už v historii je.")
    # commit jen těchto souborů – rozpracovaná data jiné konverzace se nepřiberou
    subprocess.run(git + ["--literal-pathspecs", "commit", "-q", "-m", "Zaloha textu z pracovni/"] + od,
                   input=seznam, check=True)
    print("Uloženo do historie. Druhá kopie mimo počítač vznikne až příkazem: git push")


# ---------- obrázky v pracovni/ ----------
def texty_projektu():
    kusy = []
    for koren in (os.path.join(ROOT, "data"), PRAC):
        for p in soubory(koren):
            if p.lower().endswith(TEXTY + (".html",)):
                with open(p, encoding="utf-8", errors="ignore") as f:
                    kusy.append(f.read())
    for p in glob.glob(os.path.join(ROOT, "*.md")):
        with open(p, encoding="utf-8", errors="ignore") as f:
            kusy.append(f.read())
    text = "\n".join(kusy)
    return set(re.findall(r"[\w\-]+", text)), set(re.findall(r"[\w.\-]+\.(?:jpe?g|png|jp2|tif|webp)", text))


def jmenovany(jmeno, kmen, slova, jmena):
    """Je obrázek v nějakém textu? Holé číslo („15.jpg“) nebo krátké jméno jen s příponou, jinak by se našlo vždy."""
    return jmeno in jmena or (len(kmen) >= 4 and re.search(r"[^\W\d_]", kmen) is not None and kmen in slova)


def kandidati(dny, nechat, pripony):
    (slova, jmena), ted = texty_projektu(), time.time()
    vzit, duvod = [], collections.Counter()
    for p in soubory(PRAC):
        jmeno = os.path.basename(p)
        kmen, pripona = os.path.splitext(jmeno)
        if pripona.lower() not in pripony:
            continue
        if any(n and n in rel(p).lower() for n in nechat):
            duvod["hůř se stahuje znovu"] += 1
        elif jmeno.startswith(("ne_", "nalez_")):
            duvod["stopa ne_/nalez_"] += 1
        elif jmenovany(jmeno, kmen, slova, jmena):
            duvod["jmenovaný v textu"] += 1
        elif ted - os.path.getmtime(p) < dny * 86400:
            duvod[f"mladší než {dny} dny"] += 1
        else:
            vzit.append(p)
    return sorted(vzit), duvod


def vypis_slozky(vzit):
    s = collections.defaultdict(lambda: [0, 0])
    for p in vzit:
        k = os.path.dirname(rel(p))
        s[k][0] += 1
        s[k][1] += os.path.getsize(p)
    for k, (n, b) in sorted(s.items(), key=lambda x: -x[1][1])[:25]:
        print(f"  {mb(b):>10}  {n:5}×  {k}/")
    if len(s) > 25:
        print(f"  … a dalších {len(s) - 25} složek")


def obrazky(dny, nechat, proved):
    with open(os.path.join(ROOT, "data", "zaznamy.json"), encoding="utf-8") as f:
        z = json.load(f)
    klice = [x.get("klic") for x in z] if isinstance(z, list) else list(z)
    bez = [k for k in klice if k and not os.path.exists(os.path.join(ROOT, "zdroje", k + ".jpg"))]
    vzit, duvod = kandidati(dny, nechat, OBRAZKY)
    print(f"Ke smazání: {len(vzit)} obrázků, {mb(sum(map(os.path.getsize, vzit)))}")
    vypis_slozky(vzit)
    print("Nechávám:", ", ".join(f"{k} {v}×" for k, v in duvod.items()) or "–")
    if bez:
        print(f"POZOR: {len(bez)} zápisů nemá snímek ve zdroje/ (např. {', '.join(bez[:3])}) – u nich ověř, že to je záměr.")
    if not proved:
        return print("Jen výpis. Smazat: přidej --proved (až to uživatel schválí)")
    for p in vzit:
        os.remove(p)
    print("Smazáno.")


def magick():
    m = (shutil.which("magick") or next(iter(sorted(glob.glob(r"C:\Program Files\ImageMagick*\magick.exe"))), None)
         or (os.name != "nt" and shutil.which("convert")))
    if not m:
        sys.exit("Chybí ImageMagick (příkaz magick), viz reference/instalace.md.")
    return m


def rozmer(m, p):
    r = subprocess.run([m, p, "-format", "%w %h", "info:"], capture_output=True, text=True)
    return r.stdout.split() if r.returncode == 0 and not r.stderr.strip() else None


def png(dny, proved):
    vzit, duvod = kandidati(dny, (), (".png",))
    vzit = [p for p in vzit if os.path.getsize(p) > 200_000]
    print(f"PNG k převodu na JPG: {len(vzit)}, {mb(sum(map(os.path.getsize, vzit)))}")
    vypis_slozky(vzit)
    if not proved:
        return print("Jen výpis (úspora bývá kolem 60 %). Převést: přidej --proved (až to uživatel schválí)")
    m, usetreno, preskoceno = magick(), 0, 0
    for p in vzit:
        cil = os.path.splitext(p)[0] + ".jpg"
        docasny = cil + ".tmp.jpg"
        if os.path.exists(cil):
            preskoceno += 1
            continue
        subprocess.run([m, p, "-quality", "90", docasny], capture_output=True)
        a = rozmer(m, p)
        if not a or not os.path.exists(docasny) or rozmer(m, docasny) != a or os.path.getsize(docasny) >= os.path.getsize(p):
            if os.path.exists(docasny):
                os.remove(docasny)
            preskoceno += 1
            continue
        shutil.copystat(p, docasny)
        os.replace(docasny, cil)
        usetreno += os.path.getsize(p) - os.path.getsize(cil)
        os.remove(p)
    print(f"Převedeno {len(vzit) - preskoceno}, přeskočeno {preskoceno}, ušetřeno {mb(usetreno)}")


# ---------- konverzace ----------
def slozka_konverzaci():
    return os.path.join(CLAUDE, "projects", re.sub(r"[^A-Za-z0-9]", "-", ROOT))


def bezi():
    """Konverzace, jejichž program právě běží (i nečinný), a tahle konverzace."""
    ids = {os.environ.get("CLAUDE_CODE_SESSION_ID")}
    for f in glob.glob(os.path.join(CLAUDE, "sessions", "*.json")):
        try:
            with open(f, encoding="utf-8") as h:
                d = json.load(h)
            if os.name != "nt":
                os.kill(int(d["pid"]), 0)   # signál 0 = jen dotaz, jestli proces žije
            ids.add(d.get("sessionId"))
        except ProcessLookupError:
            pass
        except (OSError, ValueError, KeyError, TypeError):
            try:
                ids.add(d.get("sessionId"))   # nejasný stav = ber ji jako běžící
            except (NameError, AttributeError):
                pass
    return ids - {None}


def casti(sid):
    """Soubory konverzace: přepis a složka s pomocníky a výstupy nástrojů."""
    k = slozka_konverzaci()
    s = os.path.join(k, sid)
    return [os.path.join(k, sid + ".jsonl")] + (sorted(soubory(s)) if os.path.isdir(s) else [])


def konverzace():
    k = slozka_konverzaci()
    return sorted((os.path.basename(p)[:-6] for p in glob.glob(os.path.join(k, "*.jsonl"))),
                  key=lambda s: os.path.getmtime(os.path.join(k, s + ".jsonl")))


def zacatek(sid):
    with open(os.path.join(slozka_konverzaci(), sid + ".jsonl"), "rb") as f:
        for i, l in enumerate(f):
            m = re.search(rb'"timestamp":"(20\d\d-\d\d-\d\d)', l)
            if m:
                return m[1].decode()
            if i > 200:
                break
    return "neznamo"


def cesta_archivu(sid):
    return os.path.join(ARCHIV, f"{zacatek(sid)}_{sid[:8]}.tar.gz")


def najdi(zadane):
    s = [x for x in konverzace() if x.startswith(zadane)]
    if len(s) != 1 or len(zadane) < 6:
        sys.exit(f"Konverzace „{zadane}“ {'není' if not s else 'není jednoznačná'} – aspoň 6 znaků z: uklid.py konverzace")
    return s[0]


def ocisti(p):
    """Přepis bez vložených snímků -> (cesta k dočasnému souboru v paměti, otisk, počet snímků)."""
    ven, h, n = io.BytesIO(), hashlib.sha256(), 0
    with open(p, "rb") as f:
        for radek in f:
            radek, k = SNIMEK.subn(NAHRADA, radek)
            n += k
            h.update(radek)
            ven.write(radek)
    return ven, h.hexdigest(), n


def vlozene(p):
    """Obrázky, které uživatel vložil přímo do zprávy (ne výsledky nástrojů)."""
    with open(p, "rb") as f:
        for radek in f:
            if b'"type":"image"' not in radek or b'"type":"user"' not in radek:
                continue
            try:
                d = json.loads(radek)
            except ValueError:
                continue
            obsah = (d.get("message") or {}).get("content")
            if d.get("type") != "user" or not isinstance(obsah, list):
                continue
            for b in obsah:
                src = b.get("source") or {} if isinstance(b, dict) and b.get("type") == "image" else {}
                if src.get("data"):
                    yield base64.b64decode(src["data"]), (src.get("media_type") or "image/jpeg").split("/")[-1]


def polozky(sid):
    """(jméno v archivu, obsah, otisk, počet vynechaných snímků) všeho kromě snímků z prohlížeče."""
    k = slozka_konverzaci()
    for p in casti(sid):
        if p.lower().endswith(OBRAZKY):
            continue
        ven, otisk, n = ocisti(p)
        yield os.path.relpath(p, k).replace(os.sep, "/"), ven, otisk, n
    videno = set()
    for data, typ in vlozene(os.path.join(k, sid + ".jsonl")):
        o = hashlib.sha256(data).hexdigest()
        if o not in videno:
            videno.add(o)
            yield f"{sid}/vlozene_uzivatelem/{len(videno):03}.{typ}", io.BytesIO(data), o, 0


def over_archiv(sid):
    """Archiv je úplný, když se každý soubor po rozbalení shoduje s tím, co je teď na disku (bez snímků)."""
    cesta = cesta_archivu(sid)
    if not os.path.exists(cesta):
        return "archiv neexistuje"
    v_archivu = {}
    try:
        with tarfile.open(cesta, "r:gz") as t:
            for m in t:
                v_archivu[m.name] = hashlib.sha256(t.extractfile(m).read()).hexdigest()
    except (OSError, EOFError, tarfile.TarError) as e:
        return f"archiv nejde přečíst ({e})"
    for jmeno, _, otisk, _ in polozky(sid):
        if v_archivu.get(jmeno) != otisk:
            return f"nesedí {jmeno} (konverzace od archivace pokračovala?)"
    return None


def archivuj(sid):
    os.makedirs(ARCHIV, exist_ok=True)
    cesta, snimku, n = cesta_archivu(sid), 0, 0
    with tarfile.open(cesta + ".tmp", "w:gz", compresslevel=6) as t:
        for jmeno, ven, _, k in polozky(sid):
            info = tarfile.TarInfo(jmeno)
            info.size, info.mtime = ven.tell() or len(ven.getvalue()), int(time.time())
            ven.seek(0)
            t.addfile(info, ven)
            snimku += k
            n += 1
    os.replace(cesta + ".tmp", cesta)
    chyba = over_archiv(sid)
    if chyba:
        sys.exit(f"CHYBA: {chyba}. Konverzaci nemaž.")
    print(f"Archiv {rel(cesta)}: {mb(os.path.getsize(cesta))}, {n} souborů, vynecháno {snimku} vložených snímků. Ověřeno.")


def smaz(sid, proved):
    if sid in bezi():
        sys.exit("Tahle konverzace je otevřená (běží její program). Nejdřív ji zavři.")
    vse = casti(sid)
    if time.time() - max(map(os.path.getmtime, vse)) < 86400:
        sys.exit("Konverzace se změnila za posledních 24 hodin. Smaž ji až zítra.")
    chyba = over_archiv(sid)
    if chyba:
        sys.exit(f"Nemažu: {chyba}. Nejdřív: uklid.py konverzace {sid[:8]} --archiv")
    print(f"Ke smazání: konverzace {sid[:8]}, {len(vse)} souborů, {mb(sum(map(os.path.getsize, vse)))}. Archiv textu ověřen.")
    if not proved:
        return print("Jen výpis. Smazat: přidej --proved (až to uživatel schválí). Z přepisu už pak nepůjde pokračovat.")
    os.remove(vse[0])
    shutil.rmtree(os.path.join(slozka_konverzaci(), sid), ignore_errors=False) if len(vse) > 1 else None
    print("Smazáno.")


def prehled():
    zive, celkem = bezi(), 0
    if not konverzace():
        return print("Žádné konverzace k tomuto projektu na disku nejsou.")
    for sid in konverzace():
        vse = casti(sid)
        b = sum(map(os.path.getsize, vse))
        obr = sum(os.path.getsize(p) for p in vse if p.lower().endswith(OBRAZKY))
        celkem += b
        posledni = time.strftime("%d. %m. %Y", time.localtime(os.path.getmtime(vse[0])))
        stav_ = "otevřená" if sid in zive else "archiv je" if os.path.exists(cesta_archivu(sid)) else "bez archivu"
        print(f"  {sid[:8]}  od {zacatek(sid)}, naposledy {posledni}  {mb(b):>9} (z toho soubory snímků {mb(obr)})  {stav_}")
    print(f"Celkem {mb(celkem)}")


# ---------- přehled ----------
def stav():
    obr = txt = 0
    for p in soubory(PRAC):
        if p.lower().endswith(OBRAZKY):
            obr += os.path.getsize(p)
        else:
            txt += os.path.getsize(p)
    print(f"pracovni/: obrázky {mb(obr)}, ostatní {mb(txt)}")
    for s in ("zdroje", "vyrezy", "dokumenty", ".git", "web", "archiv_konverzaci"):
        if os.path.isdir(os.path.join(ROOT, s)):
            print(f"{s}/: {mb(velikost(os.path.join(ROOT, s)))}")
    print("Konverzace Claude Code:")
    prehled()
    print("Mezipaměť snímků: python3 -I tools/cache.py stav")
    print(f"Volno na disku: {mb(shutil.disk_usage(ROOT).free)}")


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__.strip())
    prepinace = {"--proved", "--archiv", "--smazat"}
    volby, zbytek, i = set(), [], 0
    dny, nechat = 2.0, "mza,trebon,ahmp"
    while i < len(a):
        if a[i] in ("--dny", "--nechat") and i + 1 < len(a):
            if a[i] == "--dny":
                try:
                    dny = float(a[i + 1])
                except ValueError:
                    sys.exit("--dny chce číslo")
            else:
                nechat = a[i + 1]
            i += 2
            continue
        if a[i].startswith("--"):
            if a[i] not in prepinace:
                sys.exit(f"Neznámý přepínač {a[i]}. Nápověda: uklid.py --help")
            volby.add(a[i])
        else:
            zbytek.append(a[i])
        i += 1
    proved, dny_txt = "--proved" in volby, int(dny) if dny == int(dny) else dny
    prikaz = zbytek[0] if zbytek else ""
    if prikaz == "stav":
        stav()
    elif prikaz == "zaloha":
        zaloha(proved)
    elif prikaz == "obrazky":
        obrazky(dny_txt, [x.strip().lower() for x in nechat.split(",")], proved)
    elif prikaz == "png":
        png(dny_txt, proved)
    elif prikaz == "konverzace" and len(zbytek) == 1:
        prehled()
    elif prikaz == "konverzace" and len(zbytek) == 2 and "--archiv" in volby:
        archivuj(najdi(zbytek[1]))
    elif prikaz == "konverzace" and len(zbytek) == 2 and "--smazat" in volby:
        smaz(najdi(zbytek[1]), proved)
    else:
        sys.exit(__doc__.strip())


if __name__ == "__main__":
    main()
