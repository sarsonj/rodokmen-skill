#!/usr/bin/env python3
"""Matriky a úřední knihy (gruntovní/pozemkové knihy, urbáře) SOA Plzeň na portálu Porta fontium bez prohlížeče.

Použití (z kořene projektu `python3 -I tools/portafontium.py …`, na Windows `python -I -X utf8 tools/portafontium.py …`):
  portafontium.py fara <fara>                -> knihy fary: kniha | obce | roky a druhy (* N, oo O, + Z, i index) | popis
                                                <fara> = část adresy římskokatolické fary, např. „dolni-bela“
                                                (https://www.portafontium.eu/contents/register/soap-pn/cirkev-rimskokatolicka/dolni-bela);
  portafontium.py obec <obec>                -> knihy s obcí v popisu, seskupené podle fary (i historické názvy obce;
                                                stejnojmenné obce jiných far vyřaď podle sloupce obcí)
  portafontium.py info <kniha>               -> popis knihy (signatura, druh, text desky…) a počet snímků
                                                <kniha> = část adresy knihy, např. „dolni-bela-17“; úřední
                                                (gruntovní) kniha = archiv/fond/kniha z adresy …/amtsbuch/…,
                                                např. „soap-kt/am-kolinec/k05“ (nebo celá adresa) – i u dalších příkazů
  portafontium.py snimek <kniha> <snímek> <vystup.jpg> [nahled] [x0,y0,x1,y1]
                                             -> snímek v plném rozlišení (IIIF, jeden požadavek); „nahled“ = 1/4;
                                                x0,y0,x1,y1 = jen výřez (zlomky 0..1)
  portafontium.py link <kniha> <snímek>      -> trvalý odkaz na snímek (pole „odkaz“ v zaznamy.json)
  portafontium.py svazek <kniha>             -> zapíše svazek do data/svazky.json (klíč pf_<kniha>)
Sčítání lidu 1857–1921 (sčítací operáty SOA Plzeň a okresních archivů, reference/scitani.md):
  portafontium.py scitani                    -> přehled: archiv | soudní okres | roky
  portafontium.py scitani <obec> [okres]     -> rok | obec (i osada jiné obce) | domů | id prvního domu | id souhrnu
                                                okres = SOUDNÍ okres (např. „Plánice“); bez něj projde všech ~32 okresů
                                                (jen poslední rok, asi 6 minut – stránky se ukládají, podruhé hned)
  portafontium.py domy <id>                  -> čísla popisná sady: čp. | id stránky domu; tentýž dům v jiných letech
  info / snimek / link / svazek <id> …       -> totéž co u knih, místo <kniha> číslo stránky domu (id z „domy“)
Úřední knihy (gruntovní knihy, urbáře) najdeš v prohlížeči: portafontium.eu → Vyhledávání → Úřední knihy
(Místo = obec, Typ knihy = pozemková kniha); adresu knihy pak předej příkazům výše.
Snímek = pořadové číslo náhledu v prohlížeči portálu (1, 2, 3…). Stránky knih se ukládají do pracovni/.cache_pf/.
Ber ohled na server: stahuj jen snímky, které čteš.
"""
import html, http.client, json, os, re, ssl, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):   # nápověda místo pádu
    sys.exit(__doc__.strip())
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
import cache  # noqa: E402 – sdílená mezipaměť obrázků (tools/cache.py): výřez a náhled z uloženého snímku
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

BASE = "https://www.portafontium.eu"
ARCHIV = "soap-pn"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "pracovni", ".cache_pf")
UA = {"User-Agent": "Mozilla/5.0 (rodokmen)"}   # bez prohlížečového User-Agentu portál vrací 403
PAUZA = 0.5   # s před každým požadavkem – ohled na server i při volání ve smyčce

# Server portálu posílá jen svůj certifikát bez mezilehlého (prohlížeče a curl si ho dohledají, Python ne →
# CERTIFICATE_VERIFY_FAILED). Mezilehlý certifikát GEANT TLS RSA 1 (vydal HARICA TLS RSA Root CA 2021, platí do 2039,
# SHA-256 5B:67:8D:C4:…:A5:FB:8C:79, z http://crt.harica.gr/HARICA-GEANT-TLS-R1.cer) přidáme jen jako článek řetězce:
# bez PARTIAL_CHAIN se z něj kotva důvěry nestane, ověření pořád musí skončit u systémového kořenového certifikátu.
GEANT_TLS_RSA_1 = """
-----BEGIN CERTIFICATE-----
MIIGBTCCA+2gAwIBAgIQFNV782kiKCGaVWf6kWUbIjANBgkqhkiG9w0BAQsFADBs
MQswCQYDVQQGEwJHUjE3MDUGA1UECgwuSGVsbGVuaWMgQWNhZGVtaWMgYW5kIFJl
c2VhcmNoIEluc3RpdHV0aW9ucyBDQTEkMCIGA1UEAwwbSEFSSUNBIFRMUyBSU0Eg
Um9vdCBDQSAyMDIxMB4XDTI1MDEwMzExMTUwMFoXDTM5MTIzMTExMTQ1OVowYDEL
MAkGA1UEBhMCR1IxNzA1BgNVBAoMLkhlbGxlbmljIEFjYWRlbWljIGFuZCBSZXNl
YXJjaCBJbnN0aXR1dGlvbnMgQ0ExGDAWBgNVBAMMD0dFQU5UIFRMUyBSU0EgMTCC
AaIwDQYJKoZIhvcNAQEBBQADggGPADCCAYoCggGBAKEEaZSzEzznAPk8IEa17GSG
yJzPTj4cwRY7/vcq2BPT5+IRGxQtaCdgLXIEl2cdPdIkj2eyakFmgMjAtyeju8V8
dRayQCD/bWjJ7thDlowgLljQaXirxnYbT8bzRHAhCZqBakYgi5KWw9dANLyDHGpX
UdY259ab0lWEaFE5Uu6IzQSMJOAy4l/Twym8GUiy0qMDEBFSlm31C9BXpdHKKAlh
vIjMiKoDeTWl5vZaLB2MMRGY1yW2ftPgIP0/MkX1uFITlvHmmMTngxplH1nybEIJ
FiwHg1KiLk1TprcZgeO2gxE5Lz3wTFWrsUlAzrh5xWmscWkjNi/4BpeuiT5+NExF
czboLnXOfjuci/7bsnPi1/aZN/iKNbJRnngFoLaKVMmqCS7Xo34f+BITatryQZFE
u2oDKExQGlxDBCfYMLgLucX/onpLzUSgeQITNLx6i5tGGbUYH+9Dy3GI66L/5tPj
qzlOsydki8ZYGE5SBJeWCZ2IrhUe0WzZ2b6Zhk6JAQIDAQABo4IBLTCCASkwEgYD
VR0TAQH/BAgwBgEB/wIBADAfBgNVHSMEGDAWgBQKSCOmYKSSCjPqk1vFV+olTb0S
7jBNBggrBgEFBQcBAQRBMD8wPQYIKwYBBQUHMAKGMWh0dHA6Ly9jcnQuaGFyaWNh
LmdyL0hBUklDQS1UTFMtUm9vdC0yMDIxLVJTQS5jZXIwEQYDVR0gBAowCDAGBgRV
HSAAMB0GA1UdJQQWMBQGCCsGAQUFBwMCBggrBgEFBQcDATBCBgNVHR8EOzA5MDeg
NaAzhjFodHRwOi8vY3JsLmhhcmljYS5nci9IQVJJQ0EtVExTLVJvb3QtMjAyMS1S
U0EuY3JsMB0GA1UdDgQWBBSGAXI/jKlw4jEGUxbOAV9becg8OzAOBgNVHQ8BAf8E
BAMCAYYwDQYJKoZIhvcNAQELBQADggIBABkssjQzYrOo4GMsKegaChP16yNe6Sck
cWBymM455R2rMeuQ3zlxUNOEt+KUfgueOA2urp4j6TlPbs/XxpwuN3I1f09Luk5b
+ZgRXM7obE6ZLTerVQWKoTShyl34R2XlK8pEy7+67Ht4lcJzt+K6K5gEuoPSGQDP
ef+fUfmXrFcgBMcMbtfDb9dubFKNZZxo5nAXiqhFMOIyByag3H+tOTuH8zuId9pH
RDsUpAIHJ9/W2WBfLcKav7IKRlNBRD/sPBy903J9WHPKwl8kQSDA+aa7XCYk7bJt
Eyf+7GM9F5cZ7+YyknXqnv/rtQEkTKZdQo5Us18VFe9qqj94tXbLdk7PejJYNB4O
Zlli44Ld7rtqfFlUych7gIxFOmiyxMQQYrYmUi+74lEZvfoNhuref0CupuKpz6O3
dLv6kO9T10uNdDBoBQTkge3UzHafTIe3R2o3ujXKUGPwyc9m7/FETyKLUCwSU/5O
AVOeBCU8QtkKKjM8AmbpKpe3pHWcyq3R7B3LmIALkMPTydyDfxen65IDqREbVq8N
xjhkJThUz40JqOlN6uqKqeDISj/IoucYwsqW24AlO7ZzNmohQmMi8ep23H4hBSh0
GBTe2XvkuzaNf92syK8l2HzO+13GLCjzYLTPvXTO9UpK8DGyfGZOuamuwbAnbNpE
3RfjV9IaUQGJ
-----END CERTIFICATE-----
"""
SSL_CTX = ssl.create_default_context()
SSL_CTX.verify_flags &= ~getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0)
SSL_CTX.load_verify_locations(cadata=GEANT_TLS_RSA_1)


def get(url, binary=False):
    url = url if url.startswith("http") else BASE + url
    err = None
    wait = 0
    for attempt in range(4):
        time.sleep(wait or PAUZA)
        wait = 2 * (attempt + 1)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120, context=SSL_CTX) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                sys.exit(f"Porta fontium: stránka nenalezena (404): {url}")
            if e.code == 429:   # moc požadavků – počkat (podle Retry-After) a zkusit znovu
                ra = e.headers.get("Retry-After", "")
                wait = min(int(ra), 120) if ra.isdigit() else 30 * (attempt + 1)
                err = e
                continue
            if e.code < 500:   # 4xx se opakováním nespraví
                sys.exit(f"Porta fontium odmítl požadavek ({e.code}): {url}")
            err = e
        except (OSError, http.client.HTTPException) as e:   # i useknutý přenos (IncompleteRead)
            err = e
    sys.exit(f"Porta fontium neodpovídá ({err}): {url}")


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")).strip()


def adresa(kniha):
    """(kniha, cesta na portálu): matrika „dolni-bela-17“ → /register/soap-pn/…, úřední kniha
    „soap-kt/am-kolinec/k05“ (i celá adresa …/amtsbuch/…) → /amtsbuch/soap-kt/am-kolinec/k05."""
    k = kniha.split("?")[0].split("#")[0].strip("/")
    if k.isdigit():   # číslo = stránka domu ze sčítání lidu (/iipimage/<id>)
        return k, f"/iipimage/{k}"
    if "amtsbuch/" in k:
        k = k.split("amtsbuch/", 1)[1].strip("/")
        if k.count("/") != 2:
            sys.exit(f"Adresa úřední knihy „{kniha}“ musí končit …/amtsbuch/<archiv>/<fond>/<kniha>.")
    elif k.count("/") == 2 and not k.startswith(("http", "www.", "register")):
        pass   # archiv/fond/kniha
    else:
        return k.split("/")[-1], f"/register/{ARCHIV}/{k.split('/')[-1]}"
    return k, f"/amtsbuch/{k}"


def kniha_page(kniha):
    kniha, url = adresa(kniha)
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, ("census_" if kniha.isdigit() else "") + kniha.replace("/", "_") + ".html")
    if os.path.exists(path):
        return kniha, open(path, encoding="utf-8").read()
    page = get(url)
    if "data-iip-path" in page:   # kešuj jen opravdovou stránku knihy se snímky
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
    return kniha, page


def _cislo_domu(page):
    """Číslo popisné stránky domu ze sčítání: v seznamu domů je zvýrazněné, titulek ho u prvního domu nemá."""
    m = re.search(r"<big>\s*Nr\.\s*([^<]+?)\s*</big>", page) or re.search(r"Nr\.\s*([^<|]+?)\s*(?:\||</title>)", page)
    return m.group(1).strip() if m else ""


def info(kniha):
    kniha, page = kniha_page(kniha)
    fields = {}
    for m in re.finditer(r'<div class="field-label">(.*?)</div>\s*<div class="field-items">(.*?)</div>\s*</div>', page, re.S):
        lab, val = text(m.group(1)).rstrip(":"), text(m.group(2))
        if val and lab not in fields:
            fields[lab] = val
    if kniha.isdigit():   # stránka domu ze sčítání: název „Census 1921 Neprochovy (…), Nr. 12“ a okresy
        m = re.search(r"<title>(.*?)(?:\s*\|[^|<]*)?</title>", page, re.S)
        if m:
            fields["Název"] = text(m.group(1))
            cp = _cislo_domu(page)
            if cp and "Nr." not in fields["Název"]:   # titulek prvního domu sady číslo neuvádí
                fields["Název"] += f", Nr. {cp}"
        m = re.search(r"Politický okres:.*?</div>", page, re.S)
        if m:
            fields["Okres"] = text(m.group(0)).replace(" ,", ",")
    scans = re.findall(r'data-iip-path="([^"]+)"', page)
    # odkaz patří ke snímku, jehož náhled obaluje (<a href="/iipimage/…"><img data-iip-path="…">) – ne podle pořadí,
    # jinak by jiný odkaz na stránce posunul párování a citace by vedla na vedlejší snímek
    pary = dict((s, a) for a, s in re.findall(
        r'<a\s[^>]*?href="(/iipimage/\d+/[^"]+)"[^>]*>\s*<img\s[^>]*?data-iip-path="([^"]+)"', page))
    links = [pary.get(s, "") for s in scans]
    return kniha, fields, scans, links


def scan(kniha, n):
    kniha, fields, scans, links = info(kniha)
    if not str(n).isdigit():
        sys.exit(f"číslo snímku musí být celé číslo od 1 (zadáno „{n}“)")
    n = int(n)
    if not 1 <= n <= len(scans):
        sys.exit(f"{kniha}: snímek {n} neexistuje (kniha má {len(scans)} snímků)")
    path, link = scans[n - 1], links[n - 1]
    stem = os.path.splitext(os.path.basename(path))[0]
    if not link or link.rsplit("/", 1)[-1] != stem:   # odkaz musí nést stejné jméno souboru jako snímek
        sys.exit(f"{kniha}: k snímku {n} ({stem}) se nepodařilo najít jeho odkaz – portál asi změnil stránku. "
                 "Odkaz neuváděj, nahlas to (poznamky_pro_skill.md).")
    return kniha, fields, path, link


def snimek(kniha, n, out, nahled=False, crop=None):
    kniha, _, path, link = scan(kniha, n)
    if crop:
        x0, y0, x1, y1 = crop
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            sys.exit("výřez x0,y0,x1,y1 musí být zlomky 0–1 a x0 < x1, y0 < y1")
    iiif = f"/fcgi-bin/iipsrv.fcgi?IIIF={urllib.parse.quote(path)}"
    # celý snímek je po prvním stažení ve sdílené mezipaměti (brzda slusne.py, tools/cache.py) – výřez a náhled z něj
    ulozeny = cache.najdi_url(BASE + iiif + "/full/full/0/default.jpg") if (crop or nahled) else None
    if ulozeny and cache.odvod(ulozeny, out, crop, 4 if nahled else 1):
        print("z mezipaměti, bez stahování:", ulozeny)
    else:
        region = "full" if not crop else "pct:" + ",".join(
            f"{v * 100:.3f}" for v in (crop[0], crop[1], crop[2] - crop[0], crop[3] - crop[1]))
        data = get(f"{iiif}/{region}/{'pct:25' if nahled else 'full'}/0/default.jpg", binary=True)
        if not data.startswith(b"\xff\xd8"):
            sys.exit("Porta fontium nevrátil obrázek JPEG (zkus to později)")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "wb") as f:
            f.write(data)
    print(out, f"{os.path.getsize(out) // 1024} kB", "odkaz:", BASE + link)


def fara(slug):
    slug = slug.strip("/").split("/")[-1]
    # „Mýto“ → „myto“, „Dolní Bělá“ → „dolni-bela“ (adresa fary na portálu je bez diakritiky)
    slug = unicodedata.normalize("NFKD", slug).encode("ascii", "ignore").decode().lower().replace(" ", "-")
    url = f"/contents/register/{ARCHIV}/cirkev-rimskokatolicka/{slug}"
    out, n = [], 0
    while True:   # seznam knih je po 40 na stránku
        page = get(url + (f"?page={n}" if n else ""))
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
            m = re.search(r'href="/register/[^/]+/([^"]+)"[^>]*>([^<]+)</a>', row)
            if not m:
                continue
            cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            out.append((m.group(1), [c for c in cells if c and c != ">"]))
        n += 1
        if f'{slug}?page={n}"' not in page:
            return out


def obec(nazev):
    """Knihy, v jejichž popisu je obec (i historické a podobné názvy) – vyhledávání matrik portálu podle místa."""
    url = "/searching/register?search_api_views_fulltext_1=" + urllib.parse.quote(nazev.strip())
    out, n = [], 0
    while True:   # výsledky po 40 na stránku
        page = get(url + (f"&page={n}" if n else ""))
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
            m = re.search(r'href="/register/[^/]+/([^"]+)"', row)
            if not m:
                continue
            cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            out.append((m.group(1), [c for c in cells if c and c != ">"]))
        n += 1
        if not re.search(rf"[?&](?:amp;)?page={n}\b", page) or n > 50:
            return out


def _rok(s):
    m = re.search(r"\d{4}", s)
    return int(m.group()) if m else 9999


def vypis_obec(knihy):
    """Knihy seskupené podle fary (nebo úřadu), fary i knihy podle začátku let – přechod obce mezi farami je vidět."""
    skupiny = {}
    for k, c in knihy:   # c = archiv | název knihy | obce | roky a druhy | popis
        nazev = re.sub(r"\s+\S*\d+\w*$", "", c[1]) if len(c) > 1 else k
        skupiny.setdefault((nazev, re.sub(r"-\d+\w*$", "", k)), []).append((k, c[2:]))
    for (nazev, slug), kn in sorted(skupiny.items(), key=lambda g: min(_rok(" ".join(c)) for _, c in g[1])):
        print(f"{nazev} (fara {slug})")
        for k, c in sorted(kn, key=lambda x: _rok(x[1][1] if len(x[1]) > 1 else "")):
            print(" ", k, "|", " | ".join(zkrat(x, 160) for x in c))
        print()
    print("Pozor: portál hledá i historické a podobné názvy – podle sloupce obcí vyřaď stejnojmenné obce jiných far.\n"
          "Obec mohla v různých letech patřit k různým farám (viz roky); knihy okresních úřadů jsou civilní matriky.")


def zkrat(s, n=300):
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


# --- sčítání lidu (sčítací operáty 1857–1921) ---
# kód archivu v adrese sady → archiv, který operáty uchovává
ARCHIVY_SCITANI = {"amp": "Archiv města Plzně", "soap-ch": "SOkA Cheb", "soap-do": "SOkA Domažlice",
                   "soap-kt": "SOkA Klatovy", "soap-pj": "SOkA Plzeň-jih", "soap-pn": "SOA Plzeň",
                   "soap-ps": "SOkA Plzeň-sever", "soap-ro": "SOkA Rokycany", "soap-tc": "SOkA Tachov"}


def _bez_diakritiky(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def _stranka(url, nazev):
    """Stránka přehledu / okresu ze sčítání – mění se zřídka, proto se ukládá do mezipaměti."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, nazev + ".html")
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    page = get(url)
    if "/census/" in page or "/iipimage/" in page:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
    return page


def scitani_prehled():
    """[(archiv, okres, [roky])] – soudní okresy s digitalizovanými sadami (tabulka na /contents/census)."""
    page = _stranka("/contents/census", "census_prehled")
    okresy = {}
    for arch, rok, okres in re.findall(r'href="/census/([^/"]+)/(\d{4})/([^"?/]+)', page):
        okresy.setdefault((arch, okres), set()).add(int(rok))
    if not okresy:
        sys.exit("Porta fontium: přehled sčítání (/contents/census) nemá očekávaný tvar – portál se asi změnil. "
                 "Hledej v prohlížeči a nahlas to (poznamky_pro_skill.md).")
    return [(a, o, sorted(r)) for (a, o), r in sorted(okresy.items())]


def scitani_okres(arch, rok, okres):
    """Obce a osady jednoho soudního okresu a roku: [(název, domů, id prvního domu, id souhrnu)]."""
    page = _stranka(f"/census/{arch}/{rok}/{okres}", f"census_{arch}_{rok}_{okres}")
    out, videno = [], set()
    # česká část stránky („domů“; německá opakuje totéž s „Häuser“): odkaz na první dům, počet domů, souhrn
    for m in re.finditer(r'<a href="/iipimage/(\d+)[^"]*" title="([^"]*)">[^<]*</a>\s*\((\d+) (?:domů|domy|dům)'
                         r'(?:,\s*<a href="/iipimage/(\d+)[^"]*">souhrn)?', page):
        if m.group(1) not in videno:
            videno.add(m.group(1))
            out.append((text(m.group(2)), int(m.group(3)), m.group(1), m.group(4) or ""))
    # obec jen se souhrnem, bez archů domů: „Ústaleč (<a …>souhrn</a>)“
    for nazev, souhrn in re.findall(r'(?:<br\s*/?>|<td[^>]*>)\s*([^<>()]+?)\s*\(<a href="/iipimage/(\d+)[^"]*">souhrn<', page):
        if souhrn not in videno:
            videno.add(souhrn)
            out.append((text(nazev), 0, "", souhrn))
    return out


def _sedi(nazev, hledana):
    """Obec „Neprochovy“ sedí na „Neprochovy (Neprachow)“ i na osadu „Těchonice - Neprochovy (…)“."""
    casti = re.split(r"\s+-\s+|\s*[(),]\s*", nazev)
    return _bez_diakritiky(hledana) in [_bez_diakritiky(c) for c in casti if c.strip()]


def scitani(obec, okres=None):
    prehled = scitani_prehled()
    if okres:
        ok = _bez_diakritiky(okres).replace(" ", "-")
        okresy = [x for x in prehled if x[1] in (ok, "okres-" + ok) or x[1].endswith("-" + ok)]
        if not okresy:
            sys.exit(f"Soudní okres „{okres}“ v přehledu sčítání není. Okresy: "
                     + ", ".join(sorted({o.replace("okres-", "") for _, o, _ in prehled})))
    else:
        print(f"Prohledávám poslední rok všech {len(prehled)} soudních okresů (asi {len(prehled) * 11 // 60 + 1} min, "
              "stránky se ukládají) – příště zadej soudní okres.", file=sys.stderr)
        okresy = []
        for arch, o, roky in prehled:
            if any(_sedi(n, obec) for n, *_ in scitani_okres(arch, roky[-1], o)):
                okresy.append((arch, o, roky))
    nalez = []
    for arch, o, roky in okresy:
        for rok in roky:
            for nazev, domu, prvni, souhrn in scitani_okres(arch, rok, o):
                if _sedi(nazev, obec):
                    nalez.append((rok, nazev, domu, prvni, souhrn, f"{arch}/{o}"))
    if not nalez:
        sys.exit(f"Obec „{obec}“ ve sčítání na Porta fontium nenalezena"
                 + (f" (soudní okres {okres})" if okres else "")
                 + ". Zkus jiný tvar názvu, německý název nebo obec, pod kterou osada patřila; sčítání je jen pro okresy "
                   "z přehledu (portafontium.py scitani).")
    for rok, nazev, domu, prvni, souhrn, kde in sorted(nalez):
        print(rok, "|", nazev, "|", f"{domu} domů" if domu else "jen souhrn", "|", prvni or "–", "|",
              f"souhrn {souhrn}" if souhrn else "–", "|", kde)
    roky_okresu = sorted({r for *_, roky in okresy for r in roky})
    chybi = [r for r in roky_okresu if r not in {x[0] for x in nalez}]
    if chybi:
        print("Okres má sady i z let", ", ".join(map(str, chybi)), "– obec v nich není (nedochováno, nebo jiný název).")
    print("Domy sady: portafontium.py domy <id prvního domu>")


def domy(id_):
    _, page = kniha_page(id_)
    cp = _cislo_domu(page)
    seznam = [(cp, id_)] if cp else []
    seznam += [(c.strip(), i) for i, c in re.findall(r'<a href="/iipimage/(\d+)[^"]*">\s*Nr\.\s*([^<]+)</a>', page)]
    if not seznam:
        sys.exit(f"Stránka {id_} nemá seznam domů – je to opravdu stránka domu ze sčítání (id z „scitani“)?")
    klic = lambda c: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", c[0])]
    for cp, i in sorted(dict(seznam).items(), key=klic):
        print(f"čp. {cp} | {i}")
    roky = re.findall(r'<a href="/iipimage/(\d+)[^"]*">\s*(\d{4})\s*</a>', page)
    if roky:
        print(f"Tentýž dům (čp. {seznam[0][0]}) v jiných letech:", ", ".join(f"{r} -> {i}" for i, r in roky))


def svazek(kniha):
    kniha, fields, scans, _ = info(kniha)
    path = os.path.join(ROOT, "data", "svazky.json")
    d = json.load(open(path, encoding="utf-8-sig")) if os.path.exists(path) else {}
    if kniha.isdigit():   # dům ze sčítání lidu
        kod = scans[0].split("/")[1] if scans and scans[0].count("/") > 1 else ""
        klic = "pf_" + kniha
        archiv = f"{ARCHIVY_SCITANI.get(kod, 'SOA Plzeň')} – sčítací operáty"
        sig = re.sub(r"^Census", "Sčítání lidu", fields.get("Název", kniha)).replace("Nr.", "čp.")
        typ = ""
        popis = fields.get("Okres", "")
        url = f"{BASE}/iipimage/{kniha}"
    elif "/" in kniha:   # úřední kniha: archiv a fond z popisu knihy
        klic = "pf_" + kniha.replace("/", "_")
        archiv = " – ".join(x for x in (fields.get("Archiv", ""), fields.get("Název fondu", "")) if x)
        sig = fields.get("Signatura – ev./ukl. j. č.", kniha)
        typ = fields.get("Typ knihy", "")
        popis = "; ".join(x for x in (fields.get("Datace", ""), fields.get("Místo", ""),
                                      fields.get("Původní nadpis", "")) if x)
        url = f"{BASE}/amtsbuch/{kniha}"
    else:
        klic, archiv = f"pf_{kniha}", "SOA Plzeň – Sbírka matrik západních Čech"
        sig, typ = fields.get("Signatura", kniha), fields.get("Typ", "")
        popis = "; ".join(x for x in (fields.get("Místo", ""), fields.get("Text desky", "")) if x)
        url = f"{BASE}/register/{ARCHIV}/{kniha}"
    d[klic] = {"archiv": archiv, "portal": "Porta fontium", "svazek": f"{sig}, {typ}".strip(", "),
               "popis": popis[:300], "snimku": len(scans), "url": url}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print(klic, "->", d[klic]["svazek"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "fara" and len(a) > 1:
        knihy = fara(a[1])
        if not knihy:
            sys.exit(f"Fara „{a[1]}“ nenalezena nebo nemá knihy – zkontroluj část adresy (např. dolni-bela). "
                     f"Stejnojmenné fary mají příponu okresu (plana-ps, radnice-ro): správnou adresu ukáže "
                     f"portafontium.py obec \"{a[1]}\".")
        for k, c in knihy:
            print(k, "|", " | ".join(zkrat(x) for x in c[1:]))
    elif a[0] == "obec" and len(a) > 1:
        knihy = obec(" ".join(a[1:]))
        if not knihy:
            sys.exit(f"Obec „{' '.join(a[1:])}“ v popisu knih nenalezena – zkus jiný tvar názvu (Stajanovice × "
                     "Stojanovice, německý název) nebo sousední obec.")
        vypis_obec(knihy)
    elif a[0] == "info" and len(a) > 1:
        k, f, s, _ = info(a[1])
        for lab, val in f.items():
            print(f"{lab}: {val}")
        print("snímků:", len(s))
    elif a[0] == "snimek" and len(a) > 3:
        rest = a[4:]
        crop = None
        for x in rest:
            if "," in x:
                try:
                    crop = tuple(float(v) for v in x.split(","))
                except ValueError:
                    crop = ()
                if len(crop) != 4:   # špatný výřez nesmí potichu stáhnout celou stránku
                    sys.exit(f"výřez „{x}“ zadej jako čtyři čísla x0,y0,x1,y1 (zlomky 0–1)")
        snimek(a[1], a[2], a[3], "nahled" in rest, crop)
    elif a[0] == "link" and len(a) > 2:
        print(BASE + scan(a[1], a[2])[3])
    elif a[0] == "svazek" and len(a) > 1:
        svazek(a[1])
    elif a[0] == "scitani" and len(a) == 1:
        for arch, o, roky in scitani_prehled():
            print(arch, "|", o.replace("okres-", ""), "|", ", ".join(map(str, roky)))
    elif a[0] == "scitani" and len(a) in (2, 3):
        scitani(a[1], a[2] if len(a) > 2 else None)
    elif a[0] == "domy" and len(a) > 1 and a[1].isdigit():
        domy(a[1])
    else:
        sys.exit(__doc__)
