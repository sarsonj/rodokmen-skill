#!/usr/bin/env python3
"""Společný přehled „ves → fara → archiv po obdobích“ pro všechny projekty na počítači.

Ves mívá v různých dobách různé fary: do roku 1784 často jinou mateřskou faru než po josefínských lokáliích, další
změny přišly v 19. století, a i po přefaření se může roky zapisovat ve staré faře. Hranice okresu přitom neříká,
ve kterém archivu knihy jsou. Než se otevře první snímek nové vsi nebo nového období, má být jasné, kde se ves
tehdy zapisovala. Tenhle přehled to drží pro všechny projekty: co jeden projekt zjistí z katalogu archivu nebo
z rešerše, další už nehledá (sourozenci, tety a strýcové bývají z jiných vsí a jiných let).

Soubor: ~/.rodokmen_sdilene/fary.json (jinou složku nastaví proměnná RODOKMEN_SDILENE).

Použití (z kořene projektu):
  fary.py hledej <ves> [<slovo> …]   období vsi (fara, archiv, roky, knihy); bez ohledu na velikost písmen
                                    a diakritiku. Hledá i v jiných názvech vsi (německé, dnešní obec).
  fary.py mza <ves> [<ves> …]       stáhne z katalogu MZA hledání podle obce – VŠECHNY stránky (přes brzdu
                                    tools/slusne.py, 1 dotaz za 4 s; jen hledání v katalogu, žádné snímky, do limitu
                                    snímků se nepočítá), uloží je do pracovni/hledani_mza/ a převezme jako z-mza.
                                    Použij vždy, když o vsi nebo období chybí údaje nebo jsou jen částečné.
  fary.py z-mza <hledani.html> [<hledani_p2.html> …] [--zdroj "text"]
                                    převezme výsledky hledání MZA Acta Publica podle obce
                                    (…/matrika/hledani?typ=obec&search_by_obec=<ves>&page=<n>): u každé knihy
                                    fara, roky N/O/Z a rejstříků, id a obce knihy. Zapíše období pro VŠECHNY obce
                                    knih. Upozorní, když výsledky mají víc stránek, než kolik jich dostal –
                                    nedočtené stránky schovávají knihy jiných far.
  fary.py zapis <ves> <vstup.json>  přidá nebo doplní období z rešerše (web, literatura, snímek): objekt nebo
                                    seznam objektů {od, do, fara, archiv, dostupne, knihy, zdroj, overeno, pozn};
                                    stejné období (ves, fara, archiv, overeno) se sloučí
  fary.py kontrola                  zkontroluje formát
  fary.py cesta                     vypíše, kde přehled je
Každé období říká, ke které faře ves patřila (od–do) a za které roky jsou knihy dostupné – zvlášť křty, sňatky,
úmrtí a rejstříky („dostupne“, mezery zůstanou vidět). Ves se mezi farami stěhovala; když se období dvou far
překrývají (po přefaření ještě zápisy ve staré faře), výpis to ukáže jako PŘEKRYV – hledej v obou.
Formát: reference/data.md → „Společný přehled far“. Soubor celý do kontextu nečti – hledej v něm.
Jména předků ani výsledky hledání osob sem nepatří – jen fakta o farách a knihách.
"""
import html, json, os, re, shutil, sys, time, unicodedata
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:   # historie git a hlídání jmen ze společných dat, je-li nástroj v projektu
    import sdilene
except ImportError:
    sdilene = None

SLOZKA = os.environ.get("RODOKMEN_SDILENE") or os.path.join(os.path.expanduser("~"), ".rodokmen_sdilene")
SOUBOR = os.path.join(SLOZKA, "fary.json")
POLE = ["od", "do", "fara", "archiv", "dostupne", "knihy", "rejstriky", "zdroj", "overeno", "pozn"]
DRUHY = {"N": "křty", "O": "sňatky", "Z": "úmrtí", "iN": "rejstřík křtů", "iO": "rejstřík sňatků",
         "iZ": "rejstřík úmrtí"}
OVERENO = ("katalog", "web", "literatura", "snímek")


def bez_diakritiky(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t)) if not unicodedata.combining(c)).lower()


def nacti():
    if not os.path.exists(SOUBOR):
        return {}
    with open(SOUBOR, encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        sys.exit(f"{SOUBOR}: čekal jsem slovník vsí – oprav ho (předchozí stav je ve fary.json.bak).")
    return data


def uloz(data):
    os.makedirs(SLOZKA, exist_ok=True)
    if os.path.exists(SOUBOR):
        shutil.copy2(SOUBOR, SOUBOR + ".bak")
    data = {k: data[k] for k in sorted(data, key=bez_diakritiky)}
    with open(SOUBOR + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    os.replace(SOUBOR + ".tmp", SOUBOR)


class Zamek:
    """Jen jeden zápis naráz (víc projektů a pomocníků na jednom počítači)."""
    def __enter__(self):
        os.makedirs(SLOZKA, exist_ok=True)
        self.cesta = SOUBOR + ".zamek"
        for _ in range(100):
            try:
                os.close(os.open(self.cesta, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.cesta) > 60:
                        os.remove(self.cesta)
                except OSError:
                    pass
                time.sleep(0.1)
        sys.exit(f"Přehled far je zamčený ({self.cesta}) – zkus to za chvíli.")

    def __exit__(self, *a):
        try:
            os.remove(self.cesta)
        except OSError:
            pass


def do_historie(zprava):
    if sdilene and hasattr(sdilene, "do_historie"):
        sdilene.do_historie("fary", zprava)


def jmena(text):
    """Příjmení z data/osoby.py projektu v textu – do společných dat nepatří."""
    if not (sdilene and hasattr(sdilene, "jmena_v")):
        return []
    return sdilene.jmena_v(text, sdilene.prijmeni()) + sdilene.osoba_v(text, sdilene.krestni())


def poradi(o):
    return {k: o[k] for k in sorted(o, key=lambda k: (POLE.index(k) if k in POLE else len(POLE), k))}


def klic_obdobi(o):
    return (bez_diakritiky(o.get("fara", "")), bez_diakritiky(o.get("archiv", "")), o.get("overeno", ""))


def slouc_obdobi(stare, nove):
    """Stejné období (fara, archiv, ověření): roky na sjednocení, knihy a rejstříky bez opakování."""
    out = dict(stare)
    for k in ("od", "do"):
        hodnoty = [x for x in (stare.get(k), nove.get(k)) if isinstance(x, int)]
        if hodnoty:
            out[k] = min(hodnoty) if k == "od" else max(hodnoty)
    for k in ("knihy", "rejstriky"):
        seznam = list(stare.get(k) or [])
        for x in nove.get(k) or []:
            if x not in seznam:
                seznam.append(x)
        if seznam:
            out[k] = sorted(seznam, key=lambda s: [int(c) if c.isdigit() else c for c in re.split(r"(\d+)", s)])
    if stare.get("dostupne") or nove.get("dostupne"):
        out["dostupne"] = sjednot_dostupne(stare.get("dostupne") or {}, nove.get("dostupne") or {})
    for k in ("zdroj", "pozn"):
        if nove.get(k) and nove[k] not in (stare.get(k) or ""):
            out[k] = "; ".join(x for x in (stare.get(k), nove[k]) if x)
    return poradi(out)


def useky(seznam):
    """[[1706, 1747], [1747, 1767], [1784, 1801]] → [[1706, 1767], [1784, 1801]] (navazující roky spojí)."""
    out = []
    for a, b in sorted([int(x), int(y)] for x, y in seznam):
        if out and a <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def sjednot_dostupne(a, b):
    """Dostupné roky po druzích (N, O, Z, iN, iO, iZ): sjednocení úseků, mezery zůstanou vidět."""
    out = {}
    for d in [d for d in DRUHY if d in a or d in b] + sorted((set(a) | set(b)) - set(DRUHY)):
        out[d] = useky(list(a.get(d) or []) + list(b.get(d) or []))
    return out


def text_useku(u):
    return ", ".join(f"{a}–{b}" if a != b else str(a) for a, b in u)


def pridej(data, ves, obdobi, jine=()):
    """Vrátí True, když se něco změnilo."""
    ves = ves.strip()
    zaznam = data.setdefault(ves, {"obdobi": []})
    zmena = False
    for j in jine:
        if j and bez_diakritiky(j) != bez_diakritiky(ves) and j not in zaznam.setdefault("jine", []):
            zaznam["jine"].append(j)
            zmena = True
    for o in obdobi:
        i = next((i for i, s in enumerate(zaznam["obdobi"]) if klic_obdobi(s) == klic_obdobi(o)), None)
        if i is None:
            zaznam["obdobi"].append(poradi(o))
            zmena = True
        else:
            nove = slouc_obdobi(zaznam["obdobi"][i], o)
            if nove != zaznam["obdobi"][i]:
                zaznam["obdobi"][i] = nove
                zmena = True
    zaznam["obdobi"].sort(key=lambda o: (o.get("od") or 0, o.get("do") or 0, o.get("fara", "")))
    data[ves] = {k: zaznam[k] for k in ("jine", "obdobi") if k in zaznam}
    return zmena


def roky(text):
    """„1706 - 1747“ → (1706, 1747); „-“ → None."""
    r = [int(x) for x in re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", text)]
    return (min(r), max(r)) if r else None


def _text(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def parsuj_mza(obsah):
    """Řádky tabulky výsledků hledání MZA → seznam knih; a nejvyšší číslo stránky z odkazů."""
    knihy = []
    for radek in re.findall(r"<tr[^>]*>(.*?)</tr>", obsah, re.S):
        idm = re.search(r"matrika/detail/(\d+)", radek)
        bunky = re.findall(r"<td[^>]*>(.*?)</td>", radek, re.S)
        if not idm or len(bunky) < 6:
            continue
        puvodce_html = bunky[1]
        pozn = re.search(r'data-content="([^"]*)"', puvodce_html)
        puvodce = _text(re.sub(r"<small>.*", "", puvodce_html, flags=re.S))
        typ = _text(re.search(r"<em>(.*?)</em>", puvodce_html, re.S).group(1)) if "<em>" in puvodce_html else ""
        druhy, indexy = {}, {}
        for druh, b in zip("NOZ", bunky[2:5]):
            hlavni, _, maly = b.partition("<small>")
            if roky(_text(hlavni)):
                druhy[druh] = roky(_text(hlavni))
            if roky(_text(maly)):
                indexy[druh] = roky(_text(maly))
        obce_html = re.search(r'data-content="([^"]*)"', bunky[5])
        obce = []
        if obce_html:
            for nazev, jine in re.findall(r"<strong>(.*?)</strong>\s*(?:\(([^)<]*)\))?",
                                          html.unescape(obce_html.group(1))):
                obce.append((_text(nazev), [x.strip() for x in jine.split(",") if x.strip()]))
        snimky = _text(bunky[6]) if len(bunky) > 6 else ""
        knihy.append({"id": idm.group(1), "kniha": _text(bunky[0]), "fara": puvodce, "typ": typ,
                      "snimky": int(snimky) if snimky.isdigit() else None,
                      "pozn_puvodce": _text(pozn.group(1).replace("<br>", "; ")) if pozn else "",
                      "druhy": druhy, "indexy": indexy, "obce": obce})
    stranky = [int(x) for x in re.findall(r"[?&](?:amp;)?page=(\d+)", obsah)]
    return knihy, max(stranky) if stranky else 1


def popis_knihy(k):
    casti = [f"{d} {a}–{b}" for d, (a, b) in k["druhy"].items()]
    casti += [f"index {d} {a}–{b}" for d, (a, b) in k["indexy"].items()]
    sn = f", {k['snimky']} sn." if k.get("snimky") else ""
    return f"kn. {k['kniha']} {', '.join(casti)} (id {k['id']}{sn})"


def z_mza(soubory, zdroj):
    knihy, stranek, hledana = [], 1, set()
    for s in soubory:
        obsah = open(s, encoding="utf-8", errors="replace").read()
        k, n = parsuj_mza(obsah)
        knihy += k
        stranek = max(stranek, n)
        m = re.search(r"search_by_obec=([^&\"']+)", obsah)
        if m:
            from urllib.parse import unquote_plus
            hledana.add(unquote_plus(m.group(1)))
    if not knihy:
        sys.exit("V souborech jsem nenašel žádnou knihu – je to stránka výsledků hledání MZA podle obce?")
    zdroj = zdroj or ("katalog MZA Acta Publica, hledání podle obce" + (f" „{', '.join(sorted(hledana))}“" if hledana else "")
                      + time.strftime(" (%d. %m. %Y)").replace(" 0", " "))
    obdobi = {}   # (ves, fara) → období
    for k in knihy:
        for ves, jine in k["obce"]:
            o = obdobi.setdefault((ves, k["fara"]), {"jine": set(), "roky": [], "roky_i": [], "knihy": [],
                                                     "rejstriky": [], "dostupne": {}})
            o["roky"] += list(k["druhy"].values())     # rozsah období podle vlastních knih –
            o["roky_i"] += list(k["indexy"].values())  # rejstřík fary bývá starší než příslušnost vsi
            if k.get("snimky") != 0:   # kniha bez snímků není dostupná online
                for d, r in k["druhy"].items():
                    o["dostupne"].setdefault(d, []).append(list(r))
                for d, r in k["indexy"].items():
                    o["dostupne"].setdefault("i" + d, []).append(list(r))
            o["jine"].update(jine)
            if k["druhy"]:
                o["knihy"].append(popis_knihy(k))
            else:
                o["rejstriky"].append(popis_knihy(k))
            o["pozn"] = k["pozn_puvodce"]
    with Zamek():
        data = nacti()
        zmen = 0
        for (ves, fara), o in obdobi.items():
            r = o["roky"] or o["roky_i"]
            zaznam = {"od": min(a for a, _ in r), "do": max(b for _, b in r), "fara": fara, "archiv": "MZA Brno",
                      "dostupne": sjednot_dostupne(o["dostupne"], {}), "knihy": o["knihy"],
                      "rejstriky": o["rejstriky"], "zdroj": zdroj, "overeno": "katalog"}
            zaznam = {k: v for k, v in zaznam.items() if v not in ([], "", None)}
            zmen += pridej(data, ves, [zaznam], sorted(o["jine"]))
        uloz(data)
        if zmen:
            do_historie(f"Fary z katalogu MZA: {', '.join(sorted(hledana)) or 'hledání podle obce'}")
    far = sorted({k["fara"] for k in knihy})
    print(f"knih {len(knihy)}, far {len(far)} ({', '.join(far)}), obcí {len({v for v, _ in obdobi})}, změněno {zmen}")
    if stranek > len(soubory):
        print(f"POZOR: stránek výsledků je {stranek}, dostal jsem {len(soubory)} – stáhni i zbylé (&page=2 …) "
              "a spusť znovu se všemi. Na dalších stránkách bývají knihy jiných far (dřívější mateřská fara).")
    for ves in sorted(hledana):
        vypis(ves, data.get(ves) or next((z for v, z in data.items() if bez_diakritiky(v) == bez_diakritiky(ves)), None))


MZA_HLEDANI = "https://www.mza.cz/actapublica/matrika/hledani?typ=obec&search_by_obec={}&page={}"


def mza(vsi, zdroj=None):
    """Hledání MZA podle obce, všechny stránky, přes brzdu (tools/slusne.py); pak z_mza."""
    import urllib.parse
    import urllib.request
    try:
        import slusne  # noqa: F401 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
    except ImportError:
        sys.exit("Chybí tools/slusne.py (brzda) – bez ní na archiv nesahám. Stránky ulož ručně a použij z-mza.")
    slozka = os.path.join("pracovni", "hledani_mza") if os.path.isdir("pracovni") else os.path.join(SLOZKA, "hledani_mza")
    os.makedirs(slozka, exist_ok=True)
    for ves in vsi:
        soubory, stranek, n = [], 1, 1
        while n <= stranek:
            url = MZA_HLEDANI.format(urllib.parse.quote_plus(ves), n)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (rodokmen; fary.py)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                obsah = r.read().decode("utf-8", errors="replace")
            cil = os.path.join(slozka, re.sub(r"[^\w-]+", "_", ves) + f"_p{n}.html")
            with open(cil, "w", encoding="utf-8") as f:
                f.write(obsah)
            soubory.append(cil)
            stranek = max(stranek, parsuj_mza(obsah)[1])
            n += 1
        print(f"{ves}: stránek výsledků {stranek} → {slozka}")
        if not parsuj_mza(open(soubory[0], encoding="utf-8").read())[0]:
            print(f"{ves}: MZA nenašel žádnou knihu – ves je jinde (jiný archiv, jiný název?) – rešerše na webu")
            continue
        z_mza(soubory, zdroj)


_CACHE = {}


def pomucky():
    """Karty knih ze společného knihy.json (tools/knihy.py), jsou-li."""
    if "knihy" not in _CACHE:
        try:
            with open(os.path.join(SLOZKA, "knihy.json"), encoding="utf-8-sig") as f:
                _CACHE["knihy"] = json.load(f)
        except (OSError, ValueError):
            _CACHE["knihy"] = {}
    return _CACHE["knihy"]


def rejstriky_sdilene():
    """Klíče ze společného přehledu rejstříků (tools/rejstriky.py), je-li."""
    if "rejstriky" not in _CACHE:
        try:
            with open(os.path.join(SLOZKA, "rejstriky.json"), encoding="utf-8-sig") as f:
                d = json.load(f)
            _CACHE["rejstriky"] = {x.get("klic") for x in d} if isinstance(d, list) else set(d)
        except (OSError, ValueError):
            _CACHE["rejstriky"] = set()
    return _CACHE["rejstriky"]


def kratce(z):
    try:
        import knihy
        return knihy.kratce(z)
    except ImportError:
        return ""


def klic_knihy(archiv, text):
    """Klíč knihy (jako v rejstriky.json a knihy.json) z textu „kn. 9643 N 1766–1784 (id 6018, …)“."""
    m = re.search(r"\(id (\d+)", text)
    if m and "mza" in bez_diakritiky(archiv).replace("moravsky zemsky archiv", "mza"):
        return f"mza_{m.group(1)}"
    return None


def vypis(ves, z):
    if not z:
        return
    print(f"{ves}" + (f" ({', '.join(z['jine'])})" if z.get("jine") else ""))
    for o in z["obdobi"]:
        print(f"  {o.get('od', '?')}–{o.get('do', '?')}  {o.get('fara', '?')}  [{o.get('archiv', '?')}; "
              f"{o.get('overeno', '?')}]")
        for d, u in (o.get("dostupne") or {}).items():
            print(f"      dostupné {DRUHY.get(d, d)}: {text_useku(u)}")
        for k in ("knihy", "rejstriky"):
            for x in o.get(k) or []:
                print(f"      {'rejstřík ' if k == 'rejstriky' else ''}{x}")
                klic = klic_knihy(o.get("archiv", ""), x)
                if klic and klic in pomucky():
                    print(f"        ↳ pomůcky ({klic}): {kratce(pomucky()[klic]) or 'karta'} – knihy.py ukaz {klic}")
                elif klic and klic in rejstriky_sdilene():
                    print(f"        ↳ v přehledu rejstříků ({klic}) – rejstriky.py hledej {klic}")
        for k in ("pozn", "zdroj"):
            if o.get(k):
                print(f"      {k}: {o[k]}")
    for i, a in enumerate(z["obdobi"]):
        for b in z["obdobi"][i + 1:]:
            if bez_diakritiky(a.get("fara", "")) == bez_diakritiky(b.get("fara", "")):
                continue
            if all(isinstance(x, int) for x in (a.get("od"), a.get("do"), b.get("od"), b.get("do"))):
                od, do = max(a["od"], b["od"]), min(a["do"], b["do"])
                if od <= do:
                    print(f"  PŘEKRYV {od}–{do}: ves je v knihách far {a['fara']} i {b['fara']} – hledej v obou")


def hledej(slova):
    data = nacti()
    prvni, dalsi = bez_diakritiky(slova[0]), [bez_diakritiky(s) for s in slova[1:]]
    nalez = []
    for ves, z in data.items():
        nazvy = [bez_diakritiky(ves)] + [bez_diakritiky(j) for j in z.get("jine", [])]
        if any(prvni == n for n in nazvy) or any(prvni in n for n in nazvy):
            if all(s in bez_diakritiky(json.dumps(z, ensure_ascii=False)) for s in dalsi):
                nalez.append((0 if prvni == nazvy[0] else 1, ves, z))
    for _, ves, z in sorted(nalez, key=lambda x: (x[0], bez_diakritiky(x[1]))):
        vypis(ves, z)
    print(f"nalezeno vsí: {len(nalez)}" + ("" if nalez else
          " – udělej rešerši: MZA `fary.py mza <ves>` (všechny stránky katalogu, nic nestojí), jiný archiv: "
          "katalog podle VSI, všechny stránky; "
          "jinak web (farnost na Wikipedii, stránky obce) a zapiš `fary.py zapis`"))


def zapis(ves, vstup):
    with open(vstup, encoding="utf-8-sig") if vstup != "-" else sys.stdin as f:
        nova = json.load(f)
    nova = nova if isinstance(nova, list) else [nova]
    for o in nova:
        if not isinstance(o, dict) or not o.get("fara") or not o.get("archiv"):
            sys.exit("Každé období potřebuje aspoň „fara“ a „archiv“ (a mělo by mít „od“, „do“, „zdroj“, „overeno“).")
        if o.get("overeno") and o["overeno"] not in OVERENO:
            sys.exit(f"„overeno“ má být jedno z: {', '.join(OVERENO)}.")
        for k in ("od", "do"):
            if k in o and not isinstance(o[k], int):
                sys.exit(f"„{k}“ má být rok (číslo).")
        dost = o.get("dostupne", {})
        if not isinstance(dost, dict) or any(not isinstance(u, list) or any(
                not (isinstance(x, list) and len(x) == 2 and all(isinstance(r, int) for r in x)) for x in u)
                for u in dost.values()):
            sys.exit("„dostupne“ má tvar {\"N\": [[1706, 1784]], \"iN\": [[1747, 1784]], …} (druh → úseky let).")
        if dost:
            o["dostupne"] = sjednot_dostupne(dost, {})
        nalezena = jmena(json.dumps(o, ensure_ascii=False))
        if nalezena:
            sys.exit(f"V textu je příjmení z rodokmenu ({', '.join(nalezena)}) – do přehledu far patří jen fakta "
                     "o farách a knihách.")
    jine = []
    if isinstance(nova[0], dict) and "jine" in nova[0]:
        jine = nova[0].pop("jine") or []
    with Zamek():
        data = nacti()
        zmena = pridej(data, ves, [poradi(o) for o in nova], jine)
        uloz(data)
        if zmena:
            do_historie(f"Fary: {ves}")
    print(("zapsáno" if zmena else "beze změny (už bylo stejně)") + f": {ves}")
    vypis(ves, data[ves])


def chyby(data):
    out = []
    for ves, z in data.items():
        if not isinstance(z, dict) or not isinstance(z.get("obdobi"), list):
            out.append(f"{ves}: chybí seznam „obdobi“")
            continue
        for i, o in enumerate(z["obdobi"]):
            if not o.get("fara") or not o.get("archiv"):
                out.append(f"{ves}, období {i + 1}: chybí „fara“ nebo „archiv“")
            for k in ("od", "do"):
                if k in o and not isinstance(o[k], int):
                    out.append(f"{ves}, období {i + 1}: „{k}“ není rok")
    return out


def main(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    if a[0] == "hledej" and len(a) > 1:
        hledej(a[1:])
    elif a[0] == "mza" and len(a) > 1:
        mza(a[1:])
    elif a[0] == "z-mza" and len(a) > 1:
        zdroj = None
        if "--zdroj" in a:
            i = a.index("--zdroj")
            zdroj = a[i + 1] if i + 1 < len(a) else sys.exit("--zdroj potřebuje text")
            a = a[:i] + a[i + 2:]
        z_mza(a[1:], zdroj)
    elif a[0] == "zapis" and len(a) == 3:
        zapis(a[1], a[2])
    elif a[0] == "kontrola":
        data = nacti()
        vadne = chyby(data)
        print("\n".join(vadne) if vadne else f"v pořádku, {len(data)} vsí ({SOUBOR})")
        sys.exit(1 if vadne else 0)
    elif a[0] == "cesta":
        print(SOUBOR)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
