#!/usr/bin/env python3
"""Brzda proti zablokovaniu archívom: spoločný limit dopytov pre všetky procesy na jednom počítači.

Archívy blokujú IP adresu po sérii rýchlych dopytov (MZA, ZA Opava…). Nástroje v tools/ si brzdu načítajú samy
(`import slusne`). Vlastné skripty, curl a shellové skripty spúšťaj cez obal:

  python3 -I tools/slusne.py pracovni/muj_skript.py [argumenty]   -> Python skript (urllib, requests…)
  python3 -I tools/slusne.py - <<'EOF' … EOF                       -> kód v Pythone zo vstupu (heredoc), aj -c "kód"
  python3 -I tools/slusne.py curl [argumenty curl]                 -> curl s rovnakým limitom (bez -A ako „rodokmen“)
  python3 -I tools/slusne.py bash pracovni/skript.sh [argumenty]   -> shellový skript; curl vnútri ide cez brzdu
  python3 -I tools/slusne.py stav                                  -> limity a zastavené weby
  python3 -I tools/slusne.py odblokuj [web]                        -> zrušiť stopku (len keď vieš, prečo nastala)
  python3 -I tools/slusne.py zastav <web|adresa> [dôvod]           -> zapísať stopku ručne (archív odmietol prehliadač:
                                                                      403/429/503) – zastaví aj skripty a nástroje

Pravidlá (pre každý web zvlášť, spoločne pre všetky procesy aj projekty na počítači – majú jednu IP adresu):
  - dopyty (stránky, hľadanie, API) najviac 1 za 2 s (ZA Opava a digi.nacr.cz 1 za 4 s, Porta fontium 1 za 10 s aj snímky),
    obrázky a dlaždice najviac 10 za s;
    obmedzuje sa frekvencia, nie súbeh (vlákna sťahovania dlaždíc nevadia),
  - po odpovedi 429/503 (pri dopyte aj 403), po stránke „zablokované“ alebo po 3 neúspešných spojeniach za sebou
    sa web zastaví pre všetky procesy a nástroj hneď skončí (kód 3). Nič sa neopakuje, nič sa neobchádza.
    Stopka trvá 30 minút, pri druhom odmietnutí webu počas 24 h 2 hodiny, pri treťom a ďalšom 8 hodín.
  - curl, python a bash spustené z Pythonu (subprocess) idú tiež cez brzdu.
  - MZA Brno (mza.cz) skripty nepovoľuje: skriptom len hľadanie kníh (…/actapublica/matrika/hledani…,
    1 dopyt za 4 s), detail knihy a snímky len v prehliadači. Iná adresa MZA nástroj hneď ukončí (kód 3).
    Doména actapublica.eu MZA nepatrí – skripty na ňu tiež nie.
  - SOA Třeboň (digi.ceskearchivy.cz) nástroj od 2. 11. 2026 odmieta: skripty nič, len prehliadač.
  - SOA Praha (soapraha.cz, eBadatelna) nástroj od 2. 11. 2026 zakazuje (robots.txt): skripty nič, len prehliadač.
  - ZA Opava (archives.cz) od 11/2026 skripty nepúšťa (robots.txt, obrázky 403/404): skripty nič, len prehliadač.
localhost, vlastný web (Netlify, Cloudflare), GitHub a npm sa nebrzdia. V prehliadači (Playwright, Claude in Chrome) brzda
neplatí – tam aspoň 5–10 s medzi stránkami, žiadne súbežné dopyty ani slučky cez celé zväzky (SKILL.md, Šetrne k archívom).
Stav je v ~/.cache/rodokmen_slusne/ (Windows %LOCALAPPDATA%\\rodokmen_slusne), len malé súbory JSON.
"""
import http.client, io, json, os, re, shutil, socket, ssl, subprocess, sys, tempfile, threading, time
from urllib.parse import urlsplit

DOTAZ, OBRAZEK = 2.0, 0.1            # výchozí rozestup v sekundách
LIMITY = {                           # konec názvu webu: (dotaz, obrázek)
    "archives.cz": (4.0, 0.3),       # ZA Opava (digi.archives.cz, images.archives.cz) – blokuje na 30 min, obrázky po ~6 snímcích 403
    "nominatim.openstreetmap.org": (1.1, 1.1),   # pravidla Nominatimu: nejvýš 1 dotaz za s
    "mza.cz": (4.0, 4.0),            # MZA Brno – skriptem jen hledání knih (ZAKAZ níže), blokuje i za rychlé dotazy na katalog
    "digi.nacr.cz": (4.0, 4.0),      # Národní archiv (policejní přihlášky) – po pár rychlých kartách přiškrcuje podle IP
    "aron.vychodoceskearchivy.cz": (2.0, 2.0),   # ARON: celý sken (2–4 MB) jedním požadavkem; dlaždice imgx.… dál 0,1 s
    "portafontium.eu": (10.0, 10.0), # SOA Plzeň – robots.txt „Crawl-delay: 10“ (snímek IIIF je jeden požadavek)
}
ZAKAZ = {                            # konec názvu webu: (cesty povolené skriptům, hláška pro ostatní)
    suffix: (re.compile(r"/actapublica/matrika/hledani"),
             "MZA od 2. 11. 2026 nepovoľuje sťahovanie skriptom. Skriptom len hľadanie kníh "
             "(https://www.mza.cz/actapublica/matrika/hledani?typ=obec&search_by_obec=<obec>&page=<n>); detail knihy "
             "a snímky len v prehliadači Acta Publica – priblížiť zápis a uložiť snímku obrazovky (reference/portaly.md, "
             "MZA Brno). Neobchádzaj to (iná adresa, nástroj, hlavičky).")
    for suffix in ("mza.cz",)
}
ZAKAZ["actapublica.eu"] = (         # cizí doména s obsahem MZA (MZA 3. 11. 2026: „není v naší správě“)
    re.compile(r"(?!)"),
    "actapublica.eu nie je web MZA (doménu MZA nespravuje) – nepoužívaj ju. Matriky MZA sú na "
    "https://www.mza.cz/actapublica (skriptom len hľadanie kníh, snímky v prehliadači; reference/portaly.md, MZA Brno).")
ZAKAZ["digi.ceskearchivy.cz"] = (   # SOA Třeboň: od 2. 11. 2026 vrací nástroji (User-Agent „rodokmen“) 403
    re.compile(r"(?!)"),             # skriptům nic
    "SOA Třeboň od 2. 11. 2026 nástroj rodokmen odmieta (HTTP 403) – trebon.py ani vlastné skripty nepoužívaj. "
    "Matriky čítaj v prehliadači digi.ceskearchivy.cz (priblížiť a prečítať); snímky podľa podmienok archívu neukladaj – "
    "stiahne ich používateľ sám, zoznam a stránku mu pripraví tools/trebon_rucne.py (reference/portaly.md, SOA Třeboň). "
    "Neobchádzaj to (iný User-Agent, nástroj, hlavičky).")
ZAKAZ["soapraha.cz"] = (            # SOA Praha (eBadatelna): od 2. 11. 2026 robots.txt „User-agent: rodokmen / Disallow: /“, 403
    re.compile(r"(?!)"),             # skriptům nic
    "SOA Praha (eBadatelna) od 2. 11. 2026 nástroj rodokmen zakazuje (robots.txt, HTTP 403) – ebadatelna.py ani vlastné "
    "skripty nepoužívaj. Matriky čítaj v prehliadači eBadatelny: výrez zápisu zo snímky, ktorú prehliadač načítal, a snímka "
    "obrazovky (reference/portaly.md, SOA Praha). Neobchádzaj to (iný User-Agent, nástroj, hlavičky).")
ZAKAZ["archives.cz"] = (            # ZA Opava: robots.txt „Disallow: /“, od 11/2026 obrázky skriptům 403/404, jen prohlížeč
    re.compile(r"(?!)"),             # skriptům nic
    "ZA Opava (digi.archives.cz, images.archives.cz) od novembra 2026 nástroje nepúšťa (robots.txt, obrázky "
    "HTTP 403/404) – soal_zoomify.py ani vlastné skripty nepoužívaj. Čítaj v Claude in Chrome: snímka obrazovky "
    "priblíženého zápisu, celá snímka z medzipamäte prehliadača (cache.py z-chromu) – reference/portaly.md, ZA Opava. "
    "Neobchádzaj to (iný User-Agent, nástroj, hlavičky).")
for _h in ("digi.ahmp.cz", "digi-images.ahmp.cz"):   # AHMP – nový Archivní katalog: robots.txt „Disallow: /“, ochrana proti robotům
    ZAKAZ[_h] = (
        re.compile(r"(?!)"),
        "Nový Archivní katalog AHMP (digi.ahmp.cz) nástroje nepúšťa (robots.txt, ochrana proti robotom, zákaz "
        "automatizácie na úvodnej stránke). Čítaj v Claude in Chrome: snímka obrazovky priblíženého zápisu, celá snímka "
        "z medzipamäte prehliadača (cache.py z-chromu) – reference/portaly.md, AHMP. Neobchádzaj to (iný User-Agent, "
        "nástroj, hlavičky).")
VOLNE = ("localhost", "127.0.0.1", "::1", "0.0.0.0", "netlify.app", "netlify.com", "workers.dev", "cloudflare.com", "github.com",
         "githubusercontent.com", "npmjs.org", "pypi.org", "pythonhosted.org")
UA = "Mozilla/5.0 (rodokmen)"           # jak se představuje slusne.py curl (stejně jako nástroje)
STOPKY = (30 * 60, 2 * 3600, 8 * 3600)   # stopka po 1., 2. a 3. (i každém dalším) odmítnutí webu během OKNO
OKNO = 24 * 3600
BAN_TEXT = {"archives.cz": re.compile(rb"zablokov[a\xc3\xa1]n|byl[a ]+zablokov|blocked", re.I)}
OBRAZEK_RE = re.compile(r"\.(jpe?g|png|gif|webp|tiff?|jp2|bmp)(\?|$)|_files/|/tilegroup|/ximage/|zoomify|iipsrv|"
                        r"isrv8\.cgi|/iiif/|/tile|/image/|/thumb|//img\.|/referencedfiles/", re.I)   # ARON: celý sken
STAV = os.environ.get("SLUSNE_STAV") or os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache"), "rodokmen_slusne")
KOD = 3
_slozka_ = []
_slozka_zamek = threading.Lock()


def _slozka():
    """Priečinok stavu. Keď doň nejde písať (sandbox Claude Code), skúsi dočasný priečinok systému; keď ani to,
    platí brzda len vnútri tohto procesu (None)."""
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
                if d != STAV:   # stopky a limity z pôvodného priečinka sa ďalej čítajú (_stop_inde), ale nezdieľa sa zápis
                    print(f"slusne: do {STAV} nejde zapisovať – stav brzdy píšem do {d}. Stopky z pôvodného priečinka "
                          "platia ďalej, ale tempo sa s ostatnými procesmi nezdieľa: sťahuj po jednom.", file=sys.stderr)
                break
            except OSError:
                continue
        else:
            _slozka_.append(None)
            print(f"slusne: do {STAV} ani do dočasného priečinka nejde zapisovať – brzda platí len pre tento proces, "
                  "nie pre ostatné. Spúšťaj preto sťahovanie po jednom.", file=sys.stderr)
    return _slozka_[0]


class Zastaveno(SystemExit):
    """Web je zastavený. Dedí zo SystemExit: slučky `except Exception` / `except OSError` ju nezhltnú."""


def _skupina(host):
    host = (host or "").lower().strip("[]").rstrip(".")
    if not host or any(host == v or host.endswith("." + v) for v in VOLNE):
        return None, None
    for suffix, lim in LIMITY.items():
        if host == suffix or host.endswith("." + suffix):
            return suffix, lim
    return host, (DOTAZ, OBRAZEK)


def je_obrazek(url):
    return bool(OBRAZEK_RE.search(url or ""))


class _Zamek:
    """Zámok súboru, spoločný všetkým procesom (flock, na Windows msvcrt)."""
    _vlakna = threading.Lock()

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self._vlakna.acquire()
        self.f = None
        if self.path.startswith("pamet:"):
            return self
        try:
            self.f = open(self.path, "a+b")
        except OSError:
            self._vlakna.release()
            raise
        if os.name == "nt":
            import msvcrt
            while True:
                try:
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    time.sleep(0.05)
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


def _nacti(path):
    if path.startswith("pamet:"):
        return dict(_pamet.get(path, {}))
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _stop_inde(skupina):
    """Platná stopka v pôvodnom priečinku stavu, keď tento proces píše inam (sandbox): stav alebo None.

    Bez toho by web zastavený po 429 bol pre proces v sandboxe voľný."""
    d = _slozka()
    if d == STAV:
        return None
    st = _nacti(os.path.join(STAV, re.sub(r"[^a-z0-9.-]", "_", skupina) + ".json"))
    return st if st.get("stop", 0) > time.time() else None


def _uloz(path, data):
    if path.startswith("pamet:"):
        _pamet[path] = dict(data)
        return
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f)
    os.replace(tmp, path)   # atomicky – souběžné procesy nikdy nenačtou rozepsaný soubor


def _cas(t):
    lt = time.localtime(t)
    return time.strftime("%H:%M", lt) if lt[:3] == time.localtime()[:3] else f"{lt.tm_mday}. {lt.tm_mon}. {lt.tm_hour}:{lt.tm_min:02d}"


def _hlaska(skupina, st):
    do, n = _cas(st["stop"]), st.get("poradi", 1)
    return (f"slusne: {skupina} je zastavený do {do} ({st.get('duvod', '')}"
            f"{f', {n}. odmietnutie za 24 h' if n > 1 else ''}). Archív dáva najavo, že ho zaťažujeme.\n"
            f"Neskúšaj to znova skôr a nič neobchádzaj (iný nástroj, prehliadač, iný postup). Dovtedy rob inú prácu.\n"
            f"Používateľovi povedz, čo sa stalo. Stav: python3 -I tools/slusne.py stav")


_ohlaseno = set()


def _ohlas(skupina, st):
    if skupina not in _ohlaseno:   # z vláken stahování jen jednou
        _ohlaseno.add(skupina)
        print(_hlaska(skupina, st), file=sys.stderr)


def zakaz(host, url):
    """Web, ktorý skripty nepovoľuje (ZAKAZ): iná než povolená cesta -> hláška a Zastaveno (bez stopky)."""
    host = (host or "").lower().strip("[]").rstrip(".")
    for suffix, (povoleno, hlaska) in ZAKAZ.items():
        if host == suffix or host.endswith("." + suffix):
            cesta = urlsplit(url).path if "://" in url else url.split("?")[0]
            if not povoleno.match(cesta or "/"):
                print(f"slusne: {hlaska}", file=sys.stderr)
                raise Zastaveno(KOD)


def pockej(url_nebo_host, obrazek=None):
    """Pred dopytom: počká na voľný slot (rezervácia pod zámkom, čaká sa bez zámku). Zastavený web -> Zastaveno."""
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
    inde = _stop_inde(skupina)
    if inde:
        _ohlas(skupina, inde)
        raise Zastaveno(KOD)
    with _Zamek(path + ".lock"):
        st = _nacti(path)
        ted = time.time()
        if st.get("stop", 0) > ted:
            _ohlas(skupina, st)
            raise Zastaveno(KOD)
        slot = max(ted, st.get(klic, 0))
        st[klic] = slot + lim[1 if obrazek else 0]
        st.pop("stop", None)
        _uloz(path, st)
    if slot > ted:
        time.sleep(slot - ted)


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


SELHANI_OKNO = 30 * 60     # neúspešné spojenia sa rátajú „za sebou“, len keď sú od seba najviac 30 minút


def _spojeni_selhalo(host, e):
    """Neúspešné spojenie. Počítadlo je v súbore stavu (nie v pamäti): každé `slusne.py curl` je nový proces."""
    skupina, _ = _skupina(host)
    if not skupina:
        return
    path = _cesta(skupina)
    with _Zamek(path + ".lock"):
        st = _nacti(path)
        ted = time.time()
        n = (st.get("selhani", 0) if st.get("selhani_kdy", 0) > ted - SELHANI_OKNO else 0) + 1
        st.update(selhani=0 if n >= 3 else n, selhani_kdy=ted)
        _uloz(path, st)
    if n >= 3:
        zastav(host, f"3 neúspešné spojenia za sebou ({type(e).__name__}) – archív neodpovedá alebo nás zablokoval")


def _spojeni_ok(host):
    """Web odpovedal: počítadlo neúspešných spojení sa nuluje (zapisuje sa, len keď nie je nulové)."""
    skupina, _ = _skupina(host)
    if not skupina:
        return
    path = _cesta(skupina)
    if not _nacti(path).get("selhani"):
        return
    with _Zamek(path + ".lock"):
        st = _nacti(path)
        st.pop("selhani", None)
        st.pop("selhani_kdy", None)
        _uloz(path, st)


# Kramerius: 403 u stránek, OCR a obrázků neveřejného díla (autorský zákon, licence) není blokace – dílo jen není
# volně dostupné; zastavit kvůli němu celý web na hodiny by zastavilo i veřejná díla.
KRAMERIUS = re.compile(r"kramerius|(^|\.)(ndk|digitalniknihovna|ceskadigitalniknihovna)\.cz$", re.I)   # CDK: api.ceskadigitalniknihovna.cz
KRAMERIUS_DILO = re.compile(r"/(item|uuid)[/:].*/(ocr|streams|full|image|thumb|preview|foxml)|/iiif/|/ocr\b|/img\b", re.I)


def kontroluj_odpoved(host, status, obrazek, telo=None, cesta=None):
    skupina, _ = _skupina(host)
    if not skupina:
        return
    if status:              # web odpovedal (curl hlási 000, keď odpoveď neprišla)
        _spojeni_ok(host)
    if status == 403 and cesta and KRAMERIUS.search(host or "") and KRAMERIUS_DILO.search(cesta):
        print(f"slusne: HTTP 403 pri {host} – dielo nie je verejne dostupné (licencia), nejde o blokovanie; web "
              "nezastavujem. Neverejné diela sa dajú čítať len v bádateľni knižnice.", file=sys.stderr)
        return
    if status in (429, 503) or (status == 403 and not obrazek):
        zastav(host, f"HTTP {status}")
    vzor = BAN_TEXT.get(skupina)
    if vzor and telo and vzor.search(telo):
        zastav(host, "stránka hlási zablokovanie")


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
    """Štatistika pre slusne.py stav: obrázok vzatý z medzipamäte namiesto z archívu (z_disku=True), alebo stiahnutý
    z archívu a uložený do medzipamäte (z_disku=False). Volá ju aj ebadatelna.py a cache.py (snímky z prehliadača)."""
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
        return None if getattr(self, "_slusne_disk", None) else send(self, data, *a, **k)

    def connect_(self):
        if getattr(self, "_slusne_disk", None):
            return None
        try:
            return connect(self)
        except (ConnectionError, TimeoutError, socket.timeout, ssl.SSLError) as e:   # aj certifikát po platnosti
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
        except (TimeoutError, socket.timeout, ConnectionError, ssl.SSLError, http.client.BadStatusLine) as e:
            _spojeni_selhalo(_host(self), e)          # odpoveď neprišla alebo sa spojenie prerušilo (archív „visí“)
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
    """Curl, ktorý sa dá spustiť, a či vie %{stderr} (od 7.63). Na Windows po curl z Gitu aj systémový curl.exe –
    Smart App Control spúšťanie curl z Gitu blokuje (WinError 4551)."""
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
    sys.exit("slusne: curl sa nedá spustiť" + (" (" + "; ".join(chyby) + ")" if chyby else " – nie je nainštalovaný") +
             ". Na Windows pomôže v .claude/settings.json → \"env\": {\"SLUSNE_CURL\": \"C:\\\\Windows\\\\System32\\\\curl.exe\"}.")


def _bash_cesta():
    """bash na spustenie skriptu; na Windows nie C:\\Windows\\System32\\bash.exe (to je WSL, iný systém), ale Git Bash."""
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


def _curl_adresy(args):
    """Adresy v príkaze curl: [(index, adresa pre brzdu)]; adresa bez schémy dostane http:// (curl ju tak berie)."""
    out, i = [], 0
    while i < len(args):
        a = args[i]
        if a == "--url" and i + 1 < len(args):
            u = args[i + 1]
            out.append((i + 1, u if "://" in u else "http://" + u))
            i += 2
            continue
        if a.startswith("--url="):
            u = a[6:]
            out.append((i, u if "://" in u else "http://" + u))
        elif a.startswith("--"):
            if a in _CURL_HODNOTA:
                i += 1
        elif a.startswith("-") and len(a) > 1:
            k = a[1:]
            for j, c in enumerate(k):
                if c in _CURL_KRATKE:
                    if j == len(k) - 1:
                        i += 1   # hodnota je další argument
                    break        # jinak je hodnota přilepená („-ofile“)
        elif re.match(r"(?i)https?://", a):
            out.append((i, a))
        elif _HOLY_HOST.match(a):
            out.append((i, "http://" + a))
        i += 1
    return out


_CURL_DATA = {"-d", "--data", "--data-raw", "--data-binary", "--data-urlencode", "--data-ascii", "--json", "-F", "--form",
              "--form-string", "-X", "--request", "-T", "--upload-file"}
_CURL_TAJNE = {"-u", "--user", "-b", "--cookie", "--oauth2-bearer"}
_CURL_PRESMERUJ = ("-L", "--location", "--location-trusted")
MAX_SKOKOV = 10


def _curl_jednotky(args):
    """Argumenty curl po jednotkách [prepínač alebo None pre adresu, hodnota alebo None]; zlúčené krátke prepínače
    („-sSLo súbor“) rozloží, aby sa dal jeden z nich vybrať."""
    out, i = [], 0
    while i < len(args):
        a = args[i]
        if a.startswith("--"):
            if "=" in a and a.split("=", 1)[0] in _CURL_HODNOTA | {"--url"}:
                out.append([a.split("=", 1)[0], a.split("=", 1)[1]])
            elif a in _CURL_HODNOTA | {"--url"} and i + 1 < len(args):
                out.append([a, args[i + 1]])
                i += 1
            else:
                out.append([a, None])
        elif a.startswith("-") and len(a) > 1:
            k = a[1:]
            for j, c in enumerate(k):
                if c in _CURL_KRATKE:
                    if j < len(k) - 1:
                        out.append(["-" + c, k[j + 1:]])      # hodnota prilepená („-ofile“)
                    elif i + 1 < len(args):
                        out.append(["-" + c, args[i + 1]])
                        i += 1
                    else:
                        out.append(["-" + c, None])
                    break
                out.append(["-" + c, None])
        else:
            out.append([None, a])
        i += 1
    return out


def _curl_zloz(jednotky):
    out = []
    for o, v in jednotky:
        out.extend(x for x in (o, v) if x is not None)
    return out


def _curl(args):
    real, umi_stderr = _najdi_curl()
    if not any(a in ("-A", "--user-agent") or a.startswith("--user-agent=") or re.match(r"(?i)\s*user-agent\s*:", a)
               for a in args):
        args = ["-A", UA, *args]   # představit se jako nástroje; výchozí „curl/…“ některé archivy odmítají (403)
    urls = [u for _, u in _curl_adresy(args)]
    if len(urls) > 1:   # curl by je poslal hned za sebou, brzda by nestihla čekat ani zastavit
        print("slusne: jeden curl = jedna adresa. Viac snímok sťahuj postupne (každú zvlášť cez brzdu).", file=sys.stderr)
        return 2
    globoff = any(a in ("-g", "--globoff") or (re.match(r"-[a-zA-Z]+$", a) and "g" in a) for a in args)
    if urls and not globoff and re.search(r"[\[\]{}]", urls[0]):   # rozsah [1-200] / {a,b} = mnoho dotazů naráz
        print("slusne: rozsahy [..] a {..} v adrese nejdú (curl by ich stiahol všetky naraz). Sťahuj snímky postupne, "
              "alebo ak je zátvorka v adrese doslova, pridaj -g.", file=sys.stderr)
        return 2
    for u in urls:
        pockej(u)
    # vlastní -w: brzda ho spojí se svou značkou (curl použije jen poslední -w); -w @soubor a starý curl beze značky
    znacka = "%{stderr}\n@@slusne %{http_code} %{url_effective} %{redirect_url}\n"
    w_poz = [i for i, a in enumerate(args) if a in ("-w", "--write-out") or a.startswith("--write-out=")]
    vlastni = None
    if w_poz:
        i = w_poz[-1]
        vlastni = args[i][len("--write-out="):] if args[i].startswith("--write-out=") else (args[i + 1] if i + 1 < len(args) else "")
        if not vlastni.startswith("@"):
            args = [a for j, a in enumerate(args) if j not in w_poz and not (j - 1 in w_poz and not args[j - 1].startswith("--write-out="))]
    if not umi_stderr or (vlastni or "").startswith("@"):
        extra = []
    else:
        extra = ["-w", (vlastni or "") + znacka]
    # Presmerovania (-L) nesleduje curl sám: každý skok ide cez zákaz, stopku a tempo cieľového webu. Inak by
    # „curl -L https://hocičo/odkaz“ stiahol stránku zo zakázaného alebo zastaveného archívu.
    jednotky = _curl_jednotky(args)
    sleduj = any(o in _CURL_PRESMERUJ for o, _ in jednotky)
    doverne = any(o == "--location-trusted" for o, _ in jednotky)
    if sleduj and urls:
        if not extra:
            print("slusne: presmerovania (-L) nejdú spolu s „-w @súbor“ ani so starým curl (pred 7.63) – brzda by "
                  "nevidela, kam presmerovanie vedie. Zadaj cieľovú adresu priamo.", file=sys.stderr)
            return 2
        jednotky = [j for j in jednotky if j[0] not in _CURL_PRESMERUJ]
        meno = os.path.basename(urlsplit(urls[0]).path)
        for j in jednotky:     # -O by pri každom skoku uložil súbor pod iným menom; curl -L berie meno z prvej adresy
            if j[0] in ("-O", "--remote-name") and meno:
                j[0], j[1] = "-o", meno
    aktualna = urls[0] if urls else None
    for skok in range(MAX_SKOKOV + 1):
        p = _bez_prepisu(subprocess.run, [real, *(_curl_zloz(jednotky) if sleduj and urls else args), *extra],
                         stderr=subprocess.PIPE, stdout=subprocess.PIPE if sleduj and urls else None)
        err = p.stderr.decode("utf-8", "replace").replace("\r\n", "\n")   # curl na Windows píše do stderr \r\n
        kody = re.findall(r"^@@slusne (\d+) (\S*) ?(\S*)$", err, re.M)
        sys.stderr.write(re.sub(r"\n?@@slusne \d+ \S* ?\S*\n", "", err))
        for kod, url, _ in kody:
            kontroluj_odpoved(urlsplit(url).hostname, int(kod), je_obrazek(url), cesta=urlsplit(url).path)
        if p.returncode in (7, 28, 35, 52, 56, 60) and aktualna:   # nepripojil sa / timeout / TLS / prerušené spojenie
            _spojeni_selhalo(urlsplit(aktualna).hostname, ConnectionError(f"curl kód {p.returncode}"))
        ciel = kody[-1][2] if kody and 300 <= int(kody[-1][0]) < 400 else ""
        if not (sleduj and urls and ciel and p.returncode == 0):
            break
        if skok == MAX_SKOKOV:
            print(f"slusne: viac než {MAX_SKOKOV} presmerovaní za sebou – končím.", file=sys.stderr)
            return 47
        if not re.match(r"(?i)https?://", ciel):
            print(f"slusne: presmerovanie na adresu, ktorú brzda nepozná ({ciel[:80]}) – končím.", file=sys.stderr)
            return 1
        pockej(ciel)                       # zákaz, stopka a tempo cieľového webu (Zastaveno = kód 3)
        iny_web = (urlsplit(ciel).hostname or "").lower() != (urlsplit(aktualna).hostname or "").lower()
        nove = []
        for o, v in jednotky:
            if int(kody[-1][0]) in (301, 302, 303) and o in _CURL_DATA:
                continue                   # ako curl -L: po 301/302/303 sa ide ďalej metódou GET bez dát
            if iny_web and not doverne and (o in _CURL_TAJNE or (
                    o in ("-H", "--header") and re.match(r"(?i)\s*(authorization|cookie)\s*:", v or ""))):
                continue                   # prihlasovacie údaje sa na iný web neposielajú (ako curl -L)
            if (o is None and v == aktualna) or (o is None and "http://" + v == aktualna) or (o == "--url" and (
                    v == aktualna or "http://" + v == aktualna)):
                v = ciel
            nove.append([o, v])
        jednotky, aktualna = nove, ciel
    if sleduj and urls and p.stdout:
        sys.stdout.flush()
        sys.stdout.buffer.write(p.stdout)
        sys.stdout.flush()
    return p.returncode


def _posix(p):
    """Cesta pre Git Bash: C:\\Users\\x → /c/Users/x (mimo Windows bez zmeny)."""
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
    print(f"Limity: dopyt 1 za {DOTAZ:g} s, obrázok 1 za {OBRAZEK:g} s; zvlášť: " +
          ", ".join(f"{k} {v[0]:g}/{v[1]:g} s" for k, v in LIMITY.items()))
    print("Skripty nepovoľujú: " + ", ".join(ZAKAZ) + " (len prehliadač; pri MZA skriptom hľadanie kníh, pozri --help)")
    d = _slozka()
    print("Stav:", d or "len v pamäti procesu (do priečinka nejde zapisovať)")
    priecinky = [d] if d else []
    if d != STAV and os.path.isdir(STAV):
        print(f"  (do {STAV} nejde zapisovať; stopky odtiaľ platia tiež a sú vypísané nižšie)")
        priecinky.append(STAV)
    nic, ted = True, time.time()
    for dd in priecinky:
        try:
            mena = sorted(os.listdir(dd))
        except OSError:
            continue
        for f in mena:
            if not f.endswith(".json"):
                continue
            st = _nacti(os.path.join(dd, f))
            odm = [t for t in st.get("odmitnuti", []) if t > ted - OKNO]
            if st.get("stop", 0) > ted:
                nic = False
                print(f"  ZASTAVENÉ {f[:-5]} do {_cas(st['stop'])} – {st.get('duvod', '')} (od {st.get('kdy', '?')}, "
                      f"{st.get('poradi', 1)}. odmietnutie za 24 h)")
            elif odm:
                dalsi = STOPKY[min(len(odm) + 1, len(STOPKY)) - 1]
                delka = f"{dalsi // 60} min" if dalsi < 3600 else f"{dalsi // 3600} h"
                print(f"  {f[:-5]}: odmietnutí za 24 h {len(odm)} (posledné {_cas(odm[-1])}), ďalšia stopka by trvala {delka}")
    if nic:
        print("  žiadny web nie je zastavený")
    _stav_mezipameti(d)


def _stav_mezipameti(d):
    """Koľko obrázkov sa stiahlo z archívu a koľkokrát sa namiesto ďalšieho stiahnutia vzali z disku (tools/cache.py)."""
    weby = [(f[:-5], _nacti(os.path.join(d, f))) for f in sorted(os.listdir(d)) if f.endswith(".json")] if d else []
    weby = [(w, st) for w, st in weby if st.get("z_mezipameti") or st.get("stazeno")]
    if not weby:
        return
    od = min(st.get("pocitano_od", "?") for _, st in weby)
    print(f"Medzipamäť obrázkov (tools/cache.py), počítané od {od}:")
    sz = sd = mz = md = 0
    for w, st in weby:
        z, d_, m1, m2 = st.get("stazeno", 0), st.get("z_mezipameti", 0), st.get("stazeno_mb", 0), st.get("usetreno_mb", 0)
        sz, sd, mz, md = sz + z, sd + d_, mz + m1, md + m2
        print(f"  {w}: z archívu {z}× ({_mb(m1)}), z disku {d_}× ({_mb(m2)}){_podil(z, d_)}")
    if len(weby) > 1:
        print(f"  spolu: z archívu {sz}× ({_mb(mz)}), z disku {sd}× ({_mb(md)}){_podil(sz, sd)}")


def _mb(m):
    return f"{m:.0f} MB" if m >= 10 else f"{m:.1f} MB"


def _podil(z, d):
    """Podiel dopytov na obrázky, ktoré archív vďaka medzipamäti nedostal."""
    return f" – ušetrených {100 * d / (z + d):.0f} % sťahovaní" if z + d else ""


def _odblokuj(web=None):
    d = _slozka()
    for f in os.listdir(d) if d else []:
        if f.endswith(".json") and (not web or f[:-5] in (web, _skupina(web)[0])):
            path = os.path.join(d, f)
            with _Zamek(path + ".lock"):
                st = _nacti(path)
                if st.pop("stop", None):
                    print("odblokované:", f[:-5])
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
            sys.exit("slusne.py zastav <web alebo adresa> [dôvod], napr. zastav ebadatelna.soapraha.cz \"HTTP 403 v prehliadači\"")
        web = urlsplit(rest[0] if "//" in rest[0] else "//" + rest[0]).hostname
        if not _skupina(web)[0]:
            sys.exit(f"slusne: {rest[0]} brzda nestráži (vlastný web, localhost…) – nie je čo zastaviť")
        zastav(web, "ručne: " + (" ".join(rest[1:]) or "archív odmietol prehliadač"))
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
