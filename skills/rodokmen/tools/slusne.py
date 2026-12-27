#!/usr/bin/env python3
"""Brzda proti zablokování archivem: společný limit dotazů pro všechny procesy na jednom počítači.

Archivy blokují IP adresu po sérii rychlých dotazů (MZA, ZA Opava…). Nástroje v tools/ si brzdu načítají samy
(`import slusne`). Vlastní skripty, curl a shellové skripty spouštěj přes obal:

  python3 -I tools/slusne.py pracovni/muj_skript.py [argumenty]   -> Python skript (urllib, requests…)
  python3 -I tools/slusne.py - <<'EOF' … EOF                       -> kód v Pythonu ze vstupu (heredoc), i -c "kód"
  python3 -I tools/slusne.py curl [argumenty curl]                 -> curl se stejným limitem (bez -A jako „rodokmen“)
  python3 -I tools/slusne.py bash pracovni/skript.sh [argumenty]   -> shellový skript; curl uvnitř jde přes brzdu
  python3 -I tools/slusne.py stav                                  -> limity a zastavené weby
  python3 -I tools/slusne.py odblokuj [web]                        -> zrušit stopku (jen když víš, proč nastala)
  python3 -I tools/slusne.py zastav <web|adresa> [důvod]           -> zapsat stopku ručně (archiv odmítl prohlížeč:
                                                                      403/429/503) – zastaví i skripty a nástroje

Pravidla (pro každý web zvlášť, společně pro všechny procesy i projekty na počítači – mají jednu IP adresu):
  - dotazy (stránky, hledání, API) nejvýš 1 za 2 s (ZA Opava a digi.nacr.cz 1 za 4 s, Porta fontium a Slovakiana 1 za 10 s i snímky),
    obrázky a dlaždice nejvýš 10 za s;
    omezuje se frekvence, ne souběh (vlákna stahování dlaždic nevadí),
  - po odpovědi 429/503 (u dotazu i 403), po stránce „zablokováno“ nebo po 3 nepovedených spojeních za sebou
    se web zastaví pro všechny procesy a nástroj hned skončí (kód 3). Nic se neopakuje, nic se neobchází.
    Stopka trvá 30 minut, při druhém odmítnutí webu během 24 h 2 hodiny, při třetím a dalším 8 hodin.
  - curl, python a bash spuštěné z Pythonu (subprocess) jdou taky přes brzdu.
  - MZA Brno (mza.cz) skripty nepovoluje: skriptem jen hledání knih (…/actapublica/matrika/hledani…,
    1 dotaz za 4 s), detail knihy a snímky jen v prohlížeči. Jiná adresa MZA nástroj hned ukončí (kód 3).
    Doména actapublica.eu MZA nepatří – skripty na ni taky ne.
  - SOA Třeboň (digi.ceskearchivy.cz) nástroj od 2. 11. 2026 odmítá: skripty nic, jen prohlížeč.
  - SOA Praha (soapraha.cz, eBadatelna) nástroj od 2. 11. 2026 zakazuje (robots.txt): skripty nic, jen prohlížeč.
  - ZA Opava (archives.cz) od 11/2026 skripty nepouští (robots.txt, obrázky 403/404): skripty nic, jen prohlížeč.
localhost, vlastní web (Netlify, Cloudflare), GitHub a npm se nebrzdí. V prohlížeči (Playwright, Claude in Chrome) brzda neplatí –
tam aspoň 10 s mezi stránkami, žádné souběžné dotazy ani smyčky přes celé svazky (SKILL.md, Šetrně k archivům).
Stav je v ~/.cache/rodokmen_slusne/ (Windows %LOCALAPPDATA%\\rodokmen_slusne), jen malé soubory JSON.
"""
import http.client, io, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time
from urllib.parse import urlsplit

DOTAZ, OBRAZEK = 2.0, 0.1            # výchozí rozestup v sekundách
LIMITY = {                           # konec názvu webu: (dotaz, obrázek)
    "kramerius.cbvk.cz": (10.0, 10.0),   # krajské Krameriusy (JVK, SVK Plzeň): po ~15 dotazech za 20 min 403 na hodinu (#189)
    "kramerius.svkpk.cz": (10.0, 10.0),
    "archives.cz": (4.0, 0.3),       # ZA Opava (digi.archives.cz, images.archives.cz) – blokuje na 30 min, obrázky po ~6 snímcích 403
    "nominatim.openstreetmap.org": (1.1, 1.1),   # pravidla Nominatimu: nejvýš 1 dotaz za s
    "mza.cz": (4.0, 4.0),            # MZA Brno – skriptem jen hledání knih (ZAKAZ níže), blokuje i za rychlé dotazy na katalog
    "digi.nacr.cz": (4.0, 4.0),      # Národní archiv (policejní přihlášky) – po pár rychlých kartách přiškrcuje podle IP
    "aron.vychodoceskearchivy.cz": (2.0, 2.0),   # ARON: celý sken (2–4 MB) jedním požadavkem; dlaždice imgx.… dál 0,1 s
    "portafontium.eu": (10.0, 10.0), # SOA Plzeň – robots.txt „Crawl-delay: 10“ (snímek IIIF je jeden požadavek)
    "slovakiana.sk": (10.0, 10.0),   # Slovakiana (SNA) – robots.txt „Crawl-delay: 10“, platí i pro API wcm.… a snímky content.…
}
ZAKAZ = {                            # konec názvu webu: (cesty povolené skriptům, hláška pro ostatní)
    suffix: (re.compile(r"/actapublica/matrika/hledani"),
             "MZA od 2. 11. 2026 nepovoluje stahování skriptem. Skriptem jen hledání knih "
             "(https://www.mza.cz/actapublica/matrika/hledani?typ=obec&search_by_obec=<obec>&page=<n>); detail knihy "
             "a snímky jen v prohlížeči Acta Publica – přiblížit zápis a uložit snímek obrazovky (reference/portaly.md, "
             "MZA Brno). Neobcházej to (jiná adresa, nástroj, hlavičky).")
    for suffix in ("mza.cz",)
}
ZAKAZ["actapublica.eu"] = (         # cizí doména s obsahem MZA (MZA 3. 11. 2026: „není v naší správě“)
    re.compile(r"(?!)"),
    "actapublica.eu není web MZA (doménu MZA nespravuje) – nepoužívej ji. Matriky MZA jsou na "
    "https://www.mza.cz/actapublica (skriptem jen hledání knih, snímky v prohlížeči; reference/portaly.md, MZA Brno).")
ZAKAZ["digi.ceskearchivy.cz"] = (   # SOA Třeboň: od 2. 11. 2026 vrací nástroji (User-Agent „rodokmen“) 403
    re.compile(r"(?!)"),             # skriptům nic
    "SOA Třeboň od 2. 11. 2026 nástroj rodokmen odmítá (HTTP 403) – trebon.py ani vlastní skripty nepoužívej. "
    "Matriky čti v prohlížeči digi.ceskearchivy.cz: přiblížit zápis a uložit snímek obrazovky (reference/portaly.md, "
    "SOA Třeboň). Neobcházej to (jiný User-Agent, nástroj, hlavičky).")
ZAKAZ["soapraha.cz"] = (            # SOA Praha (eBadatelna): od 2. 11. 2026 robots.txt „User-agent: rodokmen / Disallow: /“, 403
    re.compile(r"(?!)"),             # skriptům nic
    "SOA Praha (eBadatelna) od 2. 11. 2026 nástroj rodokmen zakazuje (robots.txt, HTTP 403) – ebadatelna.py ani vlastní "
    "skripty nepoužívej. Matriky čti v prohlížeči eBadatelny: výřez zápisu ze snímku, který prohlížeč načetl, a snímek "
    "obrazovky (reference/portaly.md, SOA Praha). Neobcházej to (jiný User-Agent, nástroj, hlavičky).")
ZAKAZ["archives.cz"] = (            # ZA Opava: robots.txt „Disallow: /“, od 11/2026 obrázky skriptům 403/404, jen prohlížeč
    re.compile(r"(?!)"),             # skriptům nic
    "ZA Opava (digi.archives.cz, images.archives.cz) od listopadu 2026 nástroje nepouští (robots.txt, obrázky "
    "HTTP 403/404) – soal_zoomify.py ani vlastní skripty nepoužívej. Čti v Claude in Chrome: snímek obrazovky "
    "přiblíženého zápisu, celý snímek z mezipaměti prohlížeče (cache.py z-chromu) – reference/portaly.md, ZA Opava. "
    "Neobcházej to (jiný User-Agent, nástroj, hlavičky).")
for _h in ("digi.ahmp.cz", "digi-images.ahmp.cz"):   # AHMP – nový Archivní katalog: robots.txt „Disallow: /“, ochrana proti robotům
    ZAKAZ[_h] = (
        re.compile(r"(?!)"),
        "Nový Archivní katalog AHMP (digi.ahmp.cz) nástroje nepouští (robots.txt, ochrana proti robotům, zákaz "
        "automatizace na úvodní stránce). Čti v Claude in Chrome: snímek obrazovky přiblíženého zápisu, celý snímek "
        "z mezipaměti prohlížeče (cache.py z-chromu) – reference/portaly.md, AHMP. Neobcházej to (jiný User-Agent, "
        "nástroj, hlavičky).")
VOLNE = ("localhost", "127.0.0.1", "::1", "0.0.0.0", "netlify.app", "netlify.com", "workers.dev", "cloudflare.com", "github.com",
         "githubusercontent.com", "npmjs.org", "pypi.org", "pythonhosted.org")
UA = "Mozilla/5.0 (rodokmen)"           # jak se představuje slusne.py curl (stejně jako nástroje)
STOPKY = (30 * 60, 2 * 3600, 8 * 3600)   # stopka po 1., 2. a 3. (i každém dalším) odmítnutí webu během OKNO
OKNO = 24 * 3600
BAN_TEXT = {"archives.cz": re.compile(rb"zablokov[a\xc3\xa1]n|byl[a ]+zablokov|blocked", re.I)}
OBRAZEK_RE = re.compile(r"\.(jpe?g|png|gif|webp|tiff?|jp2|bmp)(\?|$)|_files/|/tilegroup|/ximage/|zoomify|iipsrv|"
                        r"isrv8\.cgi|/iiif/|/tile|/image/|/thumb|//img\.|/referencedfiles/", re.I)   # ARON: celý sken
OBRAZEK_DOTAZ = re.compile(r"iipsrv|isrv8\.cgi|[?&](iiif|fif|zoomify|deepzoom)=", re.I)   # obrázkový server volaný v dotazu
STAV = os.environ.get("SLUSNE_STAV") or os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache"), "rodokmen_slusne")
KOD = 3
ZAMEK_S = 60                          # déle na zámek stavu nečekat (drží se jen zlomek sekundy)
CEKANI = 3600                         # delší fronta = vrácené hodiny počítače, ne skutečné čekání
_slozka_ = []
_slozka_zamek = threading.Lock()


def _slozka():
    """Složka stavu. Když do ní nejde psát (sandbox Claude Code), zkusí dočasnou složku systému; když ani to,
    platí brzda jen uvnitř tohoto procesu (None)."""
    with _slozka_zamek:   # první dotaz z víc vláken najednou: zkouška jen jednou (na Windows by si soubory překážely)
        return _slozka_bez_zamku()


def _slozka_bez_zamku():
    if not _slozka_:
        for d in dict.fromkeys([STAV, os.path.join(tempfile.gettempdir(), "rodokmen_slusne")]):
            try:
                os.makedirs(d, exist_ok=True)
                t = os.path.join(d, f".zkouska_{os.getpid()}_{threading.get_ident()}")
                open(t, "w").close()
                os.remove(t)
                _slozka_.append(d)
                break
            except OSError:
                continue
        else:
            _slozka_.append(None)
            print(f"slusne: do {STAV} ani do dočasné složky nejde zapisovat – brzda platí jen pro tento proces, "
                  "ne pro ostatní. Spouštěj proto stahování po jednom.", file=sys.stderr)
    return _slozka_[0]


class Zastaveno(SystemExit):
    """Web je zastavený. Dědí ze SystemExit: smyčky `except Exception` / `except OSError` ji nespolknou."""


def _skupina(host):
    host = (host or "").lower().strip("[]").rstrip(".")
    if not host or any(host == v or host.endswith("." + v) for v in VOLNE):
        return None, None
    for suffix, lim in LIMITY.items():
        if host == suffix or host.endswith("." + suffix):
            return suffix, lim
    return host, (DOTAZ, OBRAZEK)


def je_obrazek(url):
    """Rozhoduje cesta: „/search?q=foto.jpg“ je hledání, ne obrázek, a má pauzu dotazu."""
    cesta, otaznik, dotaz = (url or "").partition("#")[0].partition("?")   # část za # na server neodchází
    return bool(OBRAZEK_RE.search(cesta) or OBRAZEK_DOTAZ.search(otaznik + dotaz))


class _Zamek:
    """Zámek souboru, společný všem procesům (flock, na Windows msvcrt)."""
    _vlakna = threading.Lock()

    def __init__(self, path):
        self.path = path

    def _nejde(self, proc):
        print(f"slusne: zámek stavu {self.path} nejde získat ({proc}). Bez něj brzda nehlídá pauzy ani stopky, "
              "proto na web nic neposílám.", file=sys.stderr)
        raise Zastaveno(KOD)

    def __enter__(self):
        konec = time.monotonic() + ZAMEK_S
        if not self._vlakna.acquire(timeout=ZAMEK_S):
            self._nejde("drží ho jiné vlákno")
        self.f = None
        if self.path.startswith("pamet:"):
            return self
        try:
            self.f = open(self.path, "a+b")
        except OSError:
            self._vlakna.release()
            raise
        if os.name == "nt":
            import errno, msvcrt
            while True:
                try:
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)   # LK_LOCK by čekal až 10 s bez ohledu na konec
                    break
                except OSError as e:   # jen EACCES a EDEADLK znamenají „drží ho někdo jiný“
                    if e.errno in (errno.EACCES, errno.EDEADLK) and time.monotonic() < konec:
                        time.sleep(0.05)
                        continue
                    self.f.close()
                    self._vlakna.release()
                    self._nejde(e)
        else:
            import fcntl
            fcntl.flock(self.f.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        try:
            if self.f and os.name == "nt":
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
            if self.f:
                self.f.close()
        finally:
            self._vlakna.release()


def _cesta(skupina):
    d = _slozka()
    return os.path.join(d, re.sub(r"[^a-z0-9.-]", "_", skupina) + ".json") if d else "pamet:" + skupina


_pamet = {}


def _cely_stav(st):
    """Má stav tvar, který brzda zapisuje? NaN, null nebo text místo času by stopku tiše zrušily."""
    cas = lambda x: type(x) in (int, float) and 0 <= x < 1e11
    return (isinstance(st, dict) and all(cas(st[k]) for k in ("stop", "dalsi_obrazek", "dalsi_dotaz") if k in st)
            and type(st.get("poradi", 1)) is int
            and isinstance(st.get("odmitnuti", []), list) and all(map(cas, st.get("odmitnuti", []))))


def _nacti(path):
    if path.startswith("pamet:"):
        return dict(_pamet.get(path, {}))
    try:
        for pokus in range(40):
            try:
                with open(path, encoding="utf-8") as f:
                    st = json.load(f)
                break
            except PermissionError:   # Windows: jiný proces soubor právě vyměňuje, nebo ho drží antivir
                if pokus == 39:
                    raise
                time.sleep(0.025)
        if not _cely_stav(st):
            raise ValueError("nemá tvar stavu brzdy")
        return st
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:   # mohla v něm být stopka: jako prázdný ho brát nejde
        web = os.path.basename(path)[:-len(".json")]
        print(f"slusne: stav webu {web} nejde přečíst ({e}), může v něm být stopka. Dotazy na něj stojí, dokud ho neodložíš: "
              f"python3 -I tools/slusne.py odblokuj {web}", file=sys.stderr)
        raise Zastaveno(KOD)


def _uloz(path, data):
    if path.startswith("pamet:"):
        _pamet[path] = dict(data)
        return
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f)
    for pokus in range(40):   # atomicky – souběžné procesy nikdy nenačtou rozepsaný soubor
        try:
            os.replace(tmp, path)
            return
        except PermissionError:   # Windows: stav má právě otevřený proces, který ho čte bez zámku (pockej po čekání)
            if pokus == 39:
                raise
            time.sleep(0.025)


def _cas(t):
    lt = time.localtime(t)
    return time.strftime("%H:%M", lt) if lt[:3] == time.localtime()[:3] else f"{lt.tm_mday}. {lt.tm_mon}. {lt.tm_hour}:{lt.tm_min:02d}"


def _hlaska(skupina, st):
    do, n = _cas(st["stop"]), st.get("poradi", 1)
    return (f"slusne: {skupina} je zastavený do {do} ({st.get('duvod', '')}"
            f"{f', {n}. odmítnutí za 24 h' if n > 1 else ''}). Archiv dává najevo, že ho zatěžujeme.\n"
            f"Nezkoušej to znovu dřív a nic neobcházej (jiný nástroj, prohlížeč, jiný postup). Do té doby dělej jinou práci.\n"
            f"Uživateli řekni, co se stalo. Stav: python3 -I tools/slusne.py stav")


_ohlaseno = set()


def _ohlas(skupina, st):
    if skupina not in _ohlaseno:   # z vláken stahování jen jednou
        _ohlaseno.add(skupina)
        print(_hlaska(skupina, st), file=sys.stderr)


def zakaz(host, url):
    """Web, který skripty nepovoluje (ZAKAZ): jiná než povolená cesta -> hláška a Zastaveno (bez stopky)."""
    host = (host or "").lower().strip("[]").rstrip(".")
    for suffix, (povoleno, hlaska) in ZAKAZ.items():
        if host == suffix or host.endswith("." + suffix):
            cesta = urlsplit(url).path if "://" in url else url.split("?")[0]
            if not povoleno.match(cesta or "/"):
                print(f"slusne: {hlaska}", file=sys.stderr)
                raise Zastaveno(KOD)


def pockej(url_nebo_host, obrazek=None):
    """Před dotazem: počká na volný slot (rezervace pod zámkem, čeká se bez zámku). Zastavený web -> Zastaveno."""
    host = urlsplit(url_nebo_host).hostname if "://" in url_nebo_host else url_nebo_host
    if "://" in url_nebo_host:
        zakaz(host, url_nebo_host)
    skupina, lim = _skupina(host)
    if not skupina:
        return
    if obrazek is None:
        obrazek = je_obrazek(url_nebo_host)
    klic = "dalsi_obrazek" if obrazek else "dalsi_dotaz"
    path = _cesta(skupina)
    with _Zamek(path + ".lock"):
        st = _nacti(path)
        ted = time.time()
        if st.get("stop", 0) > ted:
            nejdele = ted + STOPKY[min(max(st.get("poradi", len(STOPKY)), 1), len(STOPKY)) - 1]
            # Hodiny se vrátily o víc než den: stopka nemá trvat měsíce. O méně ne – mohly jít špatně jen chvíli a zkrácená
            # stopka by po jejich srovnání zmizela.
            if st["stop"] > nejdele + OKNO:
                st["stop"] = nejdele
                _uloz(path, st)
            _ohlas(skupina, st)
            raise Zastaveno(KOD)
        slot = max(ted, st.get(klic, 0))
        if slot - ted > CEKANI:
            slot = ted
        st[klic] = slot + lim[1 if obrazek else 0]
        st.pop("stop", None)
        _uloz(path, st)
    if slot > ted:
        time.sleep(slot - ted)
        # Během čekání mohl web zastavit jiný proces nebo vlákno. Čte se bez zámku (zápis je atomický): zámek by na Windows
        # čekal i celou vteřinu, dotaz by odešel pozdě a sešel se s dalším, který odchází včas.
        st = _nacti(path)
        if st.get("stop", 0) > time.time():
            _ohlas(skupina, st)
            raise Zastaveno(KOD)


def _stopka(host):
    """Platí teď pro web stopka? Navázání spojení může trvat a zastavit ho mezitím mohl jiný proces."""
    skupina, _ = _skupina(host)
    if skupina:
        st = _nacti(_cesta(skupina))
        if st.get("stop", 0) > time.time():
            _ohlas(skupina, st)
            raise Zastaveno(KOD)


def zastav(host, duvod):
    skupina, _ = _skupina(host)
    if not skupina:
        return
    path = _cesta(skupina)
    with _Zamek(path + ".lock"):
        st = _nacti(path)
        ted = time.time()
        if st.get("stop", 0) <= ted:   # už zastavený web = odpověď na souběžný dotaz, ne nové odmítnutí
            odm = [t for t in st.get("odmitnuti", []) if t > ted - OKNO] + [ted]
            st.update(stop=ted + STOPKY[min(len(odm), len(STOPKY)) - 1], duvod=duvod,
                      kdy=time.strftime("%Y-%m-%d %H:%M"), odmitnuti=odm, poradi=len(odm))
            _uloz(path, st)
    _ohlas(skupina, st)
    raise Zastaveno(KOD)


_selhani = {}


def _spojeni_selhalo(host, e):
    skupina, _ = _skupina(host)
    if not skupina:
        return
    _selhani[skupina] = _selhani.get(skupina, 0) + 1
    if _selhani[skupina] >= 3:
        zastav(host, f"3 nepovedená spojení za sebou ({type(e).__name__}) – archiv neodpovídá nebo nás zablokoval")


# Kramerius: 403 u stránek, OCR a obrázků neveřejného díla (autorský zákon, licence) není blokace – dílo jen není
# volně dostupné; zastavit kvůli němu celý web na hodiny by zastavilo i veřejná díla.
KRAMERIUS = re.compile(r"kramerius|(^|\.)(ndk|digitalniknihovna|ceskadigitalniknihovna)\.cz$", re.I)   # CDK: api.ceskadigitalniknihovna.cz
KRAMERIUS_DILO = re.compile(r"/(item|uuid)[/:].*/(ocr|streams|full|image|thumb|preview|foxml)|/iiif/|/ocr\b|/img\b", re.I)


def kontroluj_odpoved(host, status, obrazek, telo=None, cesta=None):
    skupina, _ = _skupina(host)
    if not skupina:
        return
    _selhani.pop(skupina, None)
    if status == 403 and cesta and KRAMERIUS.search(host or "") and KRAMERIUS_DILO.search(cesta):
        print(f"slusne: HTTP 403 u {host} – dílo není veřejně dostupné (licence), nejde o blokaci; web nezastavuji. "
              "Neveřejná díla jdou číst jen v badatelně knihovny.", file=sys.stderr)
        return
    if status in (429, 503) or (status == 403 and not obrazek):
        zastav(host, f"HTTP {status}")
    vzor = BAN_TEXT.get(skupina)
    if vzor and telo and vzor.search(telo):
        zastav(host, "stránka hlásí zablokování")


# --- brzda pro http.client: pokryje urllib, requests i vlastní skripty bez úprav --------------------------------
def _host(conn):
    return getattr(conn, "_tunnel_host", None) or conn.host


try:   # sdílená mezipaměť obrázků (tools/cache.py); bez ní brzda funguje dál, jen bez úspory
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cache as _mezipamet
except Exception:   # noqa: BLE001 – starší projekt bez cache.py
    _mezipamet = None
finally:
    sys.path.pop(0)


def _plna_url(conn, url):
    if "://" in url:
        return url
    https = isinstance(conn, getattr(http.client, "HTTPSConnection", ()))
    port = getattr(conn, "_tunnel_port", None) or conn.port
    vychozi = 443 if https else 80
    return f"{'https' if https else 'http'}://{_host(conn)}{'' if not port or port == vychozi else f':{port}'}{url}"


def zapocti(host, velikost, z_disku=True):
    """Statistika pro slusne.py stav: obrázek vzatý z mezipaměti místo z archivu (z_disku=True), nebo stažený
    z archivu a uložený do mezipaměti (z_disku=False). Volá ji i ebadatelna.py a cache.py (snímky z prohlížeče)."""
    skupina, _ = _skupina(host)
    if not skupina:
        return
    pocet, mb = ("z_mezipameti", "usetreno_mb") if z_disku else ("stazeno", "stazeno_mb")
    path = _cesta(skupina)
    try:
        with _Zamek(path + ".lock"):
            st = _nacti(path)
            st[pocet] = st.get(pocet, 0) + 1
            st[mb] = round(st.get(mb, 0) + velikost / 1024 ** 2, 2)
            st.setdefault("pocitano_od", time.strftime("%Y-%m-%d"))
            _uloz(path, st)
    except OSError:
        pass


_zapocti = zapocti


class _Soubor:   # „socket“ pro odpověď z mezipaměti
    def __init__(self, data):
        self.data = data

    def makefile(self, *a, **k):
        return io.BytesIO(self.data)


def _odpoved_z_disku(path):
    data = open(path, "rb").read()
    typ = {".jpg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".tif": "image/tiff",
           ".webp": "image/webp"}.get(os.path.splitext(path)[1], "application/octet-stream")
    hlava = (f"HTTP/1.1 200 OK\r\nContent-Type: {typ}\r\nContent-Length: {len(data)}\r\n"
             "X-Rodokmen: mezipamet\r\n\r\n").encode()
    r = http.client.HTTPResponse(_Soubor(hlava + data), method="GET")
    r.begin()
    return r, len(data)


def _zapni():
    C = http.client.HTTPConnection
    if getattr(C, "_slusne", False):
        return
    put, get, connect = C.putrequest, C.getresponse, C.connect
    putheader, endheaders, send = C.putheader, C.endheaders, C.send
    PRIMO = (C, getattr(http.client, "HTTPSConnection", C))   # odpověď z disku jen pro urllib (ne urllib3 a spol.)

    def putrequest(self, method, url, *a, **k):
        self._slusne_obr = je_obrazek(url)
        self._slusne_cesta = url
        self._slusne_disk = self._slusne_ulozit = None
        zakaz(_host(self), url)
        if _mezipamet and method == "GET" and self._slusne_obr and _skupina(_host(self))[0]:
            plna = _plna_url(self, url)
            ulozeny = _mezipamet.najdi_url(plna) if type(self) in PRIMO else None
            if ulozeny:   # z mezipaměti: na archiv nejde nic, ani čekání brzdy
                self._slusne_disk = ulozeny
                return None
            self._slusne_ulozit = plna
        pockej(_host(self), self._slusne_obr)
        return put(self, method, url, *a, **k)

    def putheader_(self, *a, **k):
        return None if getattr(self, "_slusne_disk", None) else putheader(self, *a, **k)

    def endheaders_(self, *a, **k):
        return None if getattr(self, "_slusne_disk", None) else endheaders(self, *a, **k)

    def send_(self, data, *a, **k):
        if getattr(self, "_slusne_disk", None):
            return None
        if self.sock is None and self.auto_open:   # spojit tady (u https i TLS) a stopku přečíst těsně před odesláním
            self.connect()
            try:
                _stopka(_host(self))
            except Zastaveno:
                self.close()
                raise
        return send(self, data, *a, **k)

    def connect_(self):
        if getattr(self, "_slusne_disk", None):
            return None
        try:
            connect(self)
        except (ConnectionRefusedError, ConnectionResetError, TimeoutError, socket.timeout) as e:
            _spojeni_selhalo(_host(self), e)
            raise

    def getresponse(self):
        ulozeny = getattr(self, "_slusne_disk", None)
        if ulozeny:
            self._slusne_disk = None
            r, velikost = _odpoved_z_disku(ulozeny)
            _zapocti(_host(self), velikost)
            return r
        try:
            r = get(self)
        except (TimeoutError, socket.timeout) as e:   # spojení vzniklo, ale odpověď nepřišla (archiv „visí“)
            _spojeni_selhalo(_host(self), e)
            raise
        host, obr = _host(self), getattr(self, "_slusne_obr", False)
        telo = None
        skupina, _ = _skupina(host)
        if skupina in BAN_TEXT and r.status == 200 and "html" in (r.getheader("Content-Type") or ""):
            telo = r.read()             # přečíst a vrátit zpět, aby volající dostal celé tělo
            r.fp, r.length, r.chunked, r.will_close = io.BytesIO(telo), len(telo), False, True
        kontroluj_odpoved(host, r.status, obr, telo, getattr(self, "_slusne_cesta", None))
        plna = getattr(self, "_slusne_ulozit", None)
        if plna and r.status == 200 and not r.getheader("Content-Encoding"):
            delka = r.getheader("Content-Length")
            data = r.read()             # obrázek uložit a vrátit volajícímu celý
            r.fp, r.length, r.chunked, r.will_close = io.BytesIO(data), len(data), False, True
            delka = int(delka) if delka and delka.strip().isdigit() else None
            if _mezipamet.uloz_url(plna, data, delka):   # jen úplný obrázek (délka, značka konce)
                zapocti(host, len(data), z_disku=False)
        return r

    C.putrequest, C.getresponse, C.connect, C._slusne = putrequest, getresponse, connect_, True
    C.putheader, C.endheaders, C.send = putheader_, endheaders_, send_


# --- brzda pro podprocesy: curl, python a bash spuštěné z Pythonu (úpravu http.client nedědí) ---------------------
_primo = threading.local()   # volání skutečného curl a bash z této brzdy se nepřepisuje


def _prepis(argv):
    jm = os.path.basename(str(argv[0])).lower()
    jm = jm[:-4] if jm.endswith(".exe") else jm
    me = [sys.executable, "-I", "-X", "utf8", os.path.abspath(__file__)]
    if jm == "curl":
        return me + ["curl", *argv[1:]]
    if jm in ("bash", "sh") and len(argv) > 1:
        return me + ["bash", *argv[1:]]
    if re.fullmatch(r"python[\d.]*|pythonw[\d.]*|py", jm):
        i = 1
        while i < len(argv):
            a = str(argv[i])
            if a in ("-X", "-W"):
                i += 2
                continue
            if a == "-m":
                return argv
            if a in ("-c", "-") or not a.startswith("-"):
                break
            i += 1
        if i < len(argv) and os.path.basename(str(argv[i])) != "slusne.py":
            return argv[:i] + [os.path.abspath(__file__)] + argv[i:]
    return argv


def _hlidej_podprocesy():
    P = subprocess.Popen
    if getattr(P, "_slusne", False):
        return
    init = P.__init__

    def init_(self, args, *a, **k):
        if isinstance(args, (list, tuple)) and args and not k.get("shell") and not getattr(_primo, "ano", False):
            args = _prepis(list(args))
        init(self, args, *a, **k)

    P.__init__, P._slusne = init_, True


def _bez_prepisu(fce, *a, **k):
    _primo.ano = True
    try:
        return fce(*a, **k)
    finally:
        _primo.ano = False


_zapni()
_hlidej_podprocesy()


# --- obal pro skripty, curl a bash ---------------------------------------------------------------------------------
def _najdi_curl():
    """Curl, který jde spustit, a jestli umí %{stderr} (od 7.63). Na Windows po Git curl i systémový curl.exe –
    Smart App Control spouštění curl z Gitu blokuje (WinError 4551)."""
    kandidati = [os.environ.get("SLUSNE_CURL"), shutil.which("curl")]
    if os.name == "nt":
        kandidati.append(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe"))
    chyby = []
    for c in dict.fromkeys(k for k in kandidati if k):
        try:
            v = _bez_prepisu(subprocess.run, [c, "--version"], capture_output=True, text=True).stdout
        except OSError as e:
            chyby.append(f"{c}: {e}")
            continue
        m = re.match(r"curl (\d+)\.(\d+)", v)
        return c, bool(m) and (int(m.group(1)), int(m.group(2))) >= (7, 63)
    sys.exit("slusne: curl nejde spustit" + (" (" + "; ".join(chyby) + ")" if chyby else " – není nainstalovaný") +
             ". Na Windows pomůže v .claude/settings.json → \"env\": {\"SLUSNE_CURL\": \"C:\\\\Windows\\\\System32\\\\curl.exe\"}.")


def _bash_cesta():
    """bash k spuštění skriptu; na Windows ne C:\\Windows\\System32\\bash.exe (to je WSL, jiný systém), ale Git Bash."""
    if os.name != "nt":
        return shutil.which("bash") or "bash"
    for d in os.environ.get("PATH", "").split(os.pathsep):
        b = os.path.join(d, "bash.exe")
        if os.path.isfile(b) and "system32" not in b.lower() and "windowsapps" not in b.lower():
            return b
    git = shutil.which("git")
    if git:
        for b in (os.path.join(os.path.dirname(os.path.dirname(git)), "bin", "bash.exe"),
                  os.path.join(os.path.dirname(git), "bash.exe")):
            if os.path.isfile(b):
                return b
    return "bash"


# přepínače curlu, které berou hodnotu (ta pak není adresa); krátké se dají slučovat („-sSLo soubor“)
_CURL_HODNOTA = {"--output", "--header", "--user-agent", "--data", "--data-raw", "--data-binary", "--data-urlencode",
                 "--data-ascii", "--json", "--referer", "--user", "--proxy", "--write-out", "--cookie", "--cookie-jar",
                 "--request", "--upload-file", "--form", "--form-string", "--max-time", "--range", "--config",
                 "--connect-timeout", "--retry", "--retry-delay", "--retry-max-time", "--limit-rate", "--continue-at",
                 "--output-dir", "--resolve", "--connect-to", "--cacert", "--capath", "--cert", "--key", "--dump-header",
                 "--speed-limit", "--speed-time", "--max-filesize", "--max-redirs", "--time-cond", "--interface",
                 "--proto", "--proto-redir", "--stderr", "--trace", "--trace-ascii", "--etag-save", "--etag-compare"}
_CURL_KRATKE = set("oHAdeuxwbcXTFmrKCDEYyz")
_HOLY_HOST = re.compile(r"(?i)^[a-z0-9-]+(\.[a-z0-9-]+)+\.?(:\d+)?([/?#].*)?$")   # www.mza.cz/… bez https://


def _curl_volby(args):
    """Jeden průchod příkazem curl: [(přepínač, hodnota, i, j)] – args[i], u krátkého j-tý znak. Adresa má přepínač „“,
    přepínač bez hodnoty None. Hodnota (i „--stderr“ za -o) se za přepínač nebere; za „--“ jsou už jen adresy."""
    out, i, jen_adresy = [], 0, False
    dalsi = lambda i: args[i] if i < len(args) else ""
    while i < len(args):
        a, zde = args[i], i
        if jen_adresy or not a.startswith("-") or a == "-":
            out.append(("", a, zde, 0))
        elif a == "--":
            jen_adresy = True
        elif a.startswith("--"):
            jm, rovna, h = a.partition("=")
            if not rovna:
                h = None
                if jm in _CURL_HODNOTA or jm == "--url":
                    i += 1
                    h = dalsi(i)
            out.append((jm, h, zde, 0))
        else:
            for j, c in enumerate(a[1:], 1):
                if c in _CURL_KRATKE:   # hodnota je přilepená („-ofile“), nebo další argument
                    h = a[j + 1:]
                    if not h:
                        i += 1
                        h = dalsi(i)
                    out.append(("-" + c, h, zde, j))
                    break
                out.append(("-" + c, None, zde, j))
        i += 1
    return out


def _curl_adresy(args):
    """Adresy v příkazu curl pro brzdu; adresa bez schématu dostane http:// (curl ji tak bere)."""
    return [h if "://" in h else "http://" + h for p, h, _, _ in _curl_volby(args)
            if p == "--url" and h or p == "" and (re.match(r"(?i)https?://", h) or _HOLY_HOST.match(h))]


def _bez_w(args, volby):
    """Příkaz bez vlastních -w („-sw FORMÁT“ → „-s“)."""
    pryc, args = set(), list(args)
    for p, _, i, j in volby:
        if p in ("-w", "--write-out"):
            if not (args[i][j + 1:] if j else "=" in args[i]):   # hodnota je další argument
                pryc.add(i + 1)
            if j > 1:
                args[i] = args[i][:j]
            else:
                pryc.add(i)
    return [a for i, a in enumerate(args) if i not in pryc]


def _curl(args):
    real, umi_stderr = _najdi_curl()
    if not any(a in ("-A", "--user-agent") or a.startswith("--user-agent=") or re.match(r"(?i)\s*user-agent\s*:", a)
               for a in args):
        args = ["-A", UA, *args]   # představit se jako nástroje; výchozí „curl/…“ některé archivy odmítají (403)
    urls, volby = _curl_adresy(args), _curl_volby(args)
    if len(urls) > 1:   # curl by je poslal hned za sebou, brzda by nestihla čekat ani zastavit
        print("slusne: jeden curl = jedna adresa. Víc snímků stahuj postupně (každý zvlášť přes brzdu).", file=sys.stderr)
        return 2
    globoff = any(p in ("-g", "--globoff") for p, *_ in volby)   # „-oimg“ není -g
    if urls and not globoff and re.search(r"[\[\]{}]", urls[0]):   # rozsah [1-200] / {a,b} = mnoho dotazů naráz
        print("slusne: rozsahy [..] a {..} v adrese nejdou (curl by je stáhl všechny naráz). Stahuj snímky postupně, "
              "nebo je-li závorka v adrese doslova, přidej -g.", file=sys.stderr)
        return 2
    if any(p == "--stderr" for p, *_ in volby):
        print("slusne: --stderr nejde, brzda by z hlášek curlu nepoznala odmítnutí archivu. Použij 2> soubor.", file=sys.stderr)
        return 2
    # vlastní -w: brzda ho spojí se svou značkou (curl použije jen poslední -w); starý curl je beze značky
    # \n jako zpětné lomítko + n: curl ho v -w sám převede na nový řádek a argument nemá skutečný konec řádku –
    # ten by se přes curl.cmd/.bat (i podvržený curl v testu na Windows) nepředal a značka by se usekla
    znacka = r"%{stderr}\n@@slusne %{http_code} %{url_effective}\n%{stdout}"   # první: za %{onerror} by po úspěchu nevyšla
    vlastni = ([h for p, h, *_ in volby if p in ("-w", "--write-out")] or [None])[-1]
    if vlastni is not None:
        if vlastni.startswith("@"):
            print("slusne: -w @soubor nejde, brzda by nepoznala odmítnutí archivu. Napiš formát přímo do příkazu.", file=sys.stderr)
            return 2
        args = _bez_w(args, volby)
    for u in urls:
        pockej(u)
    extra = ["-w", znacka + (vlastni or "")] if umi_stderr else ["-w", vlastni] if vlastni else []
    p = _bez_prepisu(subprocess.run, [real, *args, *extra], stderr=subprocess.PIPE)
    err = p.stderr.decode("utf-8", "replace").replace("\r\n", "\n")   # curl na Windows píše do stderr \r\n
    kody = re.findall(r"^@@slusne (\d+) (\S*)$", err, re.M)
    sys.stderr.write(re.sub(r"\n?@@slusne \d+ \S*\n", "", err))
    for kod, url in kody:
        kontroluj_odpoved(urlsplit(url).hostname, int(kod), je_obrazek(url), cesta=urlsplit(url).path)
    if p.returncode in (7, 28, 35, 56) and urls:   # nepřipojil se / timeout / spojení přerušeno
        _spojeni_selhalo(urlsplit(urls[0]).hostname, ConnectionError(f"curl kód {p.returncode}"))
    return p.returncode


def _posix(p):
    """Cesta pro Git Bash: C:\\Users\\x → /c/Users/x (mimo Windows beze změny)."""
    if os.name != "nt":
        return p
    p = p.replace("\\", "/")
    return "/" + p[0].lower() + p[2:] if re.match(r"[A-Za-z]:", p) else p


def _bash(args):
    shim = tempfile.mkdtemp(prefix="slusne_")
    try:
        me = os.path.abspath(__file__)
        with open(os.path.join(shim, "curl"), "w", encoding="utf-8", newline="\n") as f:
            py, me_ = sys.executable.replace("\\", "/"), me.replace("\\", "/")   # Git Bash: lomítka místo zpětných
            f.write(f'#!/bin/sh\nexec "{py}" -I -X utf8 "{me_}" curl "$@"\n')
        os.chmod(os.path.join(shim, "curl"), 0o755)
        # Git\bin\bash.exe (z PowerShellu jiný bash není) si PATH přestaví a skutečný curl by byl před náhradním.
        # BASH_ENV načte každý neinteraktivní bash (i vnořený `bash -c`) až potom, takže náhradní curl vrátí dopředu.
        with open(os.path.join(shim, "env.sh"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f'PATH="{_posix(shim)}:$PATH"; export PATH\n')
        try:
            skutecny = _najdi_curl()[0]   # skutečný curl, který jde spustit (náhradní je v PATH první)
        except SystemExit:
            skutecny = ""                 # skript curl možná nepotřebuje; když ano, hlášku vypíše náhradní curl
        env = dict(os.environ, SLUSNE_CURL=skutecny,
                   PATH=shim + os.pathsep + os.environ.get("PATH", ""), BASH_ENV=_posix(os.path.join(shim, "env.sh")))
        return _bez_prepisu(subprocess.run, [_bash_cesta(), *args], env=env).returncode
    finally:
        shutil.rmtree(shim, ignore_errors=True)


def _skript(args):
    import runpy
    if args[0] in ("-", "-c"):   # kód ze vstupu (heredoc) nebo z argumentu
        kod = sys.stdin.read() if args[0] == "-" else (args[1] if len(args) > 1 else "")
        sys.argv = [args[0], *args[2 if args[0] == "-c" else 1:]]
        exec(compile(kod, "<stdin>" if args[0] == "-" else "<string>", "exec"), {"__name__": "__main__"})
        return 0
    if args[0] == "-m":
        sys.argv = args[1:]
        runpy.run_module(args[1], run_name="__main__", alter_sys=True)
    else:
        sys.argv = list(args)
        sys.path.insert(0, os.path.dirname(os.path.abspath(args[0])))
        runpy.run_path(args[0], run_name="__main__")
    return 0


def _stav():
    print(f"Limity: dotaz 1 za {DOTAZ:g} s, obrázek 1 za {OBRAZEK:g} s; zvlášť: " +
          ", ".join(f"{k} {v[0]:g}/{v[1]:g} s" for k, v in LIMITY.items()))
    print("Skripty nepovolují: " + ", ".join(ZAKAZ) + " (jen prohlížeč; u MZA skriptem hledání knih, viz --help)")
    d = _slozka()
    print("Stav:", d or "jen v paměti procesu (do složky nejde zapisovat)")
    nic, ted = True, time.time()
    for f in sorted(os.listdir(d)) if d else []:
        if f.endswith(".json"):
            try:
                st = _nacti(os.path.join(d, f))
            except Zastaveno:
                nic = False
                continue
            odm = [t for t in st.get("odmitnuti", []) if t > ted - OKNO]
            if st.get("stop", 0) > ted:
                nic = False
                print(f"  ZASTAVENO {f[:-5]} do {_cas(st['stop'])} – {st.get('duvod', '')} (od {st.get('kdy', '?')}, "
                      f"{st.get('poradi', 1)}. odmítnutí za 24 h)")
            elif odm:
                dalsi = STOPKY[min(len(odm) + 1, len(STOPKY)) - 1]
                delka = f"{dalsi // 60} min" if dalsi < 3600 else f"{dalsi // 3600} h"
                print(f"  {f[:-5]}: odmítnutí za 24 h {len(odm)} (poslední {_cas(odm[-1])}), další stopka by trvala {delka}")
    if nic:
        print("  žádný web není zastavený")
    _stav_mezipameti(d)


def _stav_mezipameti(d):
    """Kolik obrázků se stáhlo z archivu a kolikrát se místo dalšího stažení vzaly z disku (tools/cache.py)."""
    weby = []
    for f in sorted(os.listdir(d)) if d else []:
        if f.endswith(".json"):
            try:
                weby.append((f[:-5], _nacti(os.path.join(d, f))))
            except Zastaveno:   # ohlásil ho už _stav()
                pass
    weby = [(w, st) for w, st in weby if st.get("z_mezipameti") or st.get("stazeno")]
    if not weby:
        return
    od = min(st.get("pocitano_od", "?") for _, st in weby)
    print(f"Mezipaměť obrázků (tools/cache.py), počítáno od {od}:")
    sz = sd = mz = md = 0
    for w, st in weby:
        z, d_, m1, m2 = st.get("stazeno", 0), st.get("z_mezipameti", 0), st.get("stazeno_mb", 0), st.get("usetreno_mb", 0)
        sz, sd, mz, md = sz + z, sd + d_, mz + m1, md + m2
        print(f"  {w}: z archivu {z}× ({_mb(m1)}), z disku {d_}× ({_mb(m2)}){_podil(z, d_)}")
    if len(weby) > 1:
        print(f"  celkem: z archivu {sz}× ({_mb(mz)}), z disku {sd}× ({_mb(md)}){_podil(sz, sd)}")


def _mb(m):
    return f"{m:.0f} MB" if m >= 10 else f"{m:.1f} MB"


def _podil(z, d):
    """Podíl dotazů na obrázky, které archiv díky mezipaměti nedostal."""
    return f" – ušetřeno {100 * d / (z + d):.0f} % stažení" if z + d else ""


def _odblokuj(web=None):
    d = _slozka()
    for f in os.listdir(d) if d else []:
        if f.endswith(".json") and (not web or f[:-5] in (web, _skupina(web)[0])):
            path = os.path.join(d, f)
            with _Zamek(path + ".lock"):
                try:
                    st = _nacti(path)
                except Zastaveno:
                    os.replace(path, path + ".poskozeny")
                    print(f"poškozený stav odložen: {path}.poskozeny")
                    continue
                if st.pop("stop", None):
                    print("odblokováno:", f[:-5])
                    st["odmitnuti"] = st.get("odmitnuti", [])[:-1]   # byla to naše chyba – do prodlužování se nepočítá
                _uloz(path, st)


def main(argv):
    for s in (sys.stdout, sys.stderr):   # hlášky česky i na Windows bez -X utf8 (např. z curl() v ahmp_search.sh)
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdin, "reconfigure"):   # kód ze vstupu („slusne.py -“) je UTF-8, na Windows ne cp1250
        sys.stdin.reconfigure(encoding="utf-8-sig")
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "--stav":   # tvar ze starší brzdy scripts/slusne.py
        cmd = "stav"
    if cmd == "stav":
        return _stav()
    if cmd == "odblokuj":
        return _odblokuj(rest[0] if rest else None)
    if cmd == "zastav":   # odmítnutí, které brzda sama nevidí (prohlížeč) – stejná stopka jako u skriptů
        if not rest:
            sys.exit("slusne.py zastav <web nebo adresa> [důvod], např. zastav ebadatelna.soapraha.cz \"HTTP 403 v prohlížeči\"")
        web = urlsplit(rest[0] if "//" in rest[0] else "//" + rest[0]).hostname
        if not _skupina(web)[0]:
            sys.exit(f"slusne: {rest[0]} brzda nehlídá (vlastní web, localhost…) – není co zastavit")
        zastav(web, "ručně: " + (" ".join(rest[1:]) or "archiv odmítl prohlížeč"))
    if cmd == "curl":
        return _curl(rest)
    if cmd in ("bash", "sh"):
        return _bash(rest)
    if re.match(r"(python3?|py)(\.exe)?$", os.path.basename(cmd)):   # „slusne.py python3 x.py“ = „slusne.py x.py“
        cmd, rest = rest[0], rest[1:]
        if cmd == "-I" and rest:
            cmd, rest = rest[0], rest[1:]
    return _skript([cmd, *rest])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
