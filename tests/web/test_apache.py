"""Test brány pro běžný hosting s Apache (web/apache.htaccess z tools/export_web.py, `npm run pripravit-apache`).

Založí ukázkový projekt v dočasné složce, spustí export s otázkou i pro otevřený web a kontroluje apache.htaccess
(stejný otisk jako nginx.conf). Je-li k dispozici Docker, pustí oficiální Apache (httpd:2.4) nastavený jako běžný
hosting (mod_rewrite, mod_headers, AllowOverride All) nad malou kopií webu s .htaccess a zkouší skutečné odpovědi:
bez cookie 401 s přihlašovací stránkou, s otiskem web, .htaccess nejde stáhnout, bez mod_rewrite chyba 500
(brána selže zavřeně), a `npm run overit` bránu pozná.
Z kořene repozitáře:
  python3 -I tests/web/test_apache.py skills/rodokmen
"""
import json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
IMAGE = "httpd:2.4"
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:800]}", flush=True)


def export(projekt, prihlaseni):
    cesta = os.path.join(projekt, "data", "web.json")
    cfg = json.load(open(cesta, encoding="utf-8"))
    cfg["prihlaseni"] = prihlaseni
    json.dump(cfg, open(cesta, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(projekt, "tools", "export_web.py")],
                       capture_output=True, text=True, cwd=projekt)
    p = os.path.join(projekt, "web", "apache.htaccess")
    return r, (open(p, encoding="utf-8").read() if os.path.exists(p) else "")


def volny_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def dotaz(port, cesta, cookie=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{cesta}", headers={"Cookie": cookie} if cookie else {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8", "replace"), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.headers


def apache(conf, docroot):
    """Spustí httpd:2.4 s danou konfigurací nad docroot; vrátí (id kontejneru, port)."""
    port = volny_port()
    r = subprocess.run(["docker", "run", "-d", "--rm", "-p", f"127.0.0.1:{port}:80",
                        "-v", f"{conf}:/usr/local/apache2/conf/httpd.conf:ro",
                        "-v", f"{docroot}:/usr/local/apache2/htdocs:ro", IMAGE], capture_output=True, text=True)
    cid = r.stdout.strip()
    for _ in range(50):
        try:
            dotaz(port, "/prihlaseni.html")
            return cid, port
        except (urllib.error.URLError, ConnectionError, OSError):
            time.sleep(0.2)
    return cid, port


def konfigurace(d):
    """Výchozí httpd.conf z image upravený jako běžný hosting (+ varianta bez mod_rewrite)."""
    vychozi = subprocess.run(["docker", "run", "--rm", IMAGE, "cat", "/usr/local/apache2/conf/httpd.conf"],
                             capture_output=True, text=True).stdout
    hosting = (vychozi.replace("#LoadModule rewrite_module", "LoadModule rewrite_module")
               .replace("#LoadModule headers_module", "LoadModule headers_module"))
    hosting = re.sub(r'(<Directory "/usr/local/apache2/htdocs">.*?)AllowOverride None', r"\1AllowOverride All",
                     hosting, count=1, flags=re.S)
    bez = hosting.replace("LoadModule rewrite_module", "#LoadModule rewrite_module")
    cesty = []
    for nazev, text in (("hosting.conf", hosting), ("bez-rewrite.conf", bez)):
        p = os.path.join(d, nazev)
        open(p, "w", encoding="utf-8").write(text)
        cesty.append(p)
    return cesty


def docroot(projekt, htaccess, d):
    """Malá kopie webu: přihlašovací stránka z exportu, úvod, stránka osoby, obrázek, 404 a .htaccess."""
    os.makedirs(os.path.join(d, "osoba", "1"), exist_ok=True)
    os.makedirs(os.path.join(d, "img"), exist_ok=True)
    shutil.copy(os.path.join(projekt, "web", "public", "prihlaseni.html"), os.path.join(d, "prihlaseni.html"))
    open(os.path.join(d, "index.html"), "w").write("<html><body>UVOD-WEBU</body></html>")
    open(os.path.join(d, "osoba", "1", "index.html"), "w").write("<html><body>OSOBA-1</body></html>")
    open(os.path.join(d, "404.html"), "w").write("<html><body>STRANKA-404</body></html>")
    open(os.path.join(d, "img", "a.jpg"), "wb").write(b"\xff\xd8\xff\xe0JPEG")
    open(os.path.join(d, ".htaccess"), "w", encoding="utf-8").write(htaccess)
    for root, dirs, files in os.walk(d):   # kontejner běží pod jiným uživatelem
        for x in dirs:
            os.chmod(os.path.join(root, x), 0o755)
        for x in files:
            os.chmod(os.path.join(root, x), 0o644)
    os.chmod(d, 0o755)


tmp = tempfile.mkdtemp()
kontejnery = []
try:
    projekt = os.path.join(tmp, "projekt")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(SKILL, "tools", "novy_projekt.py"), projekt, "--ukazka"],
                       capture_output=True, text=True)
    check("ukázkový projekt založen", r.returncode == 0, r.stderr)
    pkg = json.load(open(os.path.join(projekt, "web", "package.json"), encoding="utf-8"))
    check("package.json: npm run pripravit-apache", "scripts/apache.mjs" in pkg["scripts"].get("pripravit-apache", ""),
          pkg["scripts"])
    check("web/public bez .htaccess (otisk nesmí na Cloudflare/Netlify)",
          not os.path.exists(os.path.join(projekt, "web", "public", ".htaccess")))

    r, s_otazkou = export(projekt, {"otazka": "Řemeslo?", "odpoved": "Kovář 1923"})
    nginx = open(os.path.join(projekt, "web", "nginx.conf"), encoding="utf-8").read()
    otisk = (re.search(r'"([0-9a-f]{64})" 1;', nginx) or [None, None])[1]
    check("s otázkou: export proběhl", r.returncode == 0, r.stderr)
    check("s otázkou: stejný otisk jako nginx.conf", otisk and f"rodokmen={otisk}(" in s_otazkou, s_otazkou[-400:])
    check("s otázkou: 401 a přihlašovací stránka", "RewriteRule ^ - [R=401,L]" in s_otazkou
          and "ErrorDocument 401 /prihlaseni.html" in s_otazkou, s_otazkou)
    check("brána bez <IfModule mod_rewrite> (selže zavřeně)", "IfModule mod_rewrite" not in s_otazkou)
    check("v .htaccess není odpověď", "kovar" not in s_otazkou.lower() and "1923" not in s_otazkou)

    r, otevreny = export(projekt, {"otevreny": True})
    check("otevřený web: export proběhl", r.returncode == 0, r.stderr)
    check("otevřený web: bez brány a bez otisku", "R=401" not in otevreny and not re.search(r"[0-9a-f]{64}", otevreny), otevreny)

    if shutil.which("docker") and subprocess.run(["docker", "info"], capture_output=True).returncode == 0:
        d = os.path.join(tmp, "apache")
        os.makedirs(d)
        hosting, bez_rewrite = konfigurace(d)
        dr = os.path.join(tmp, "htdocs")
        docroot(projekt, s_otazkou, dr)
        cid, port = apache(hosting, dr)
        kontejnery.append(cid)
        dobra, spatna = f"rodokmen={otisk}", "rodokmen=" + "0" * 64

        k, t, h = dotaz(port, "/")
        check("Apache bez cookie: 401 s přihlašovací stránkou", k == 401 and "rodokmen:" in t and "UVOD-WEBU" not in t, (k, t[:200]))
        k, t, _ = dotaz(port, "/img/a.jpg")
        check("Apache bez cookie: obrázek 401", k == 401 and "JPEG" not in t, k)
        k, t, _ = dotaz(port, "/osoba/1/")
        check("Apache bez cookie: stránka osoby 401", k == 401 and "OSOBA-1" not in t, k)
        k, t, h = dotaz(port, "/prihlaseni.html")
        check("Apache: přihlašovací stránka 200, no-store", k == 200 and "no-store" in (h.get("Cache-Control") or ""),
              (k, dict(h)))
        k, t, _ = dotaz(port, "/", spatna)
        check("Apache se špatným otiskem: 401", k == 401 and "UVOD-WEBU" not in t, k)
        k, t, h = dotaz(port, "/", dobra)
        check("Apache s otiskem: úvod webu 200", k == 200 and "UVOD-WEBU" in t, (k, t[:200]))
        check("Apache: X-Robots-Tag noindex", "noindex" in (h.get("X-Robots-Tag") or ""), dict(h))
        k, t, _ = dotaz(port, "/osoba/1/", f"jine=1; {dobra}; dalsi=2")
        check("Apache s otiskem mezi jinými cookie: stránka osoby 200", k == 200 and "OSOBA-1" in t, k)
        k, t, _ = dotaz(port, "/img/a.jpg", dobra)
        check("Apache s otiskem: obrázek 200", k == 200 and "JPEG" in t, k)
        k, t, _ = dotaz(port, "/neexistuje", dobra)
        check("Apache s otiskem: neexistující stránka 404 s 404.html", k == 404 and "STRANKA-404" in t, (k, t[:200]))
        k, t, _ = dotaz(port, "/.htaccess", dobra)
        check("Apache: .htaccess (s otiskem) nejde stáhnout", k in (401, 403) and otisk not in t, k)
        k, t, _ = dotaz(port, "/osoba/")
        check("Apache bez cookie: výpis složky ne", k == 401, k)

        o = subprocess.run(["node", os.path.join(projekt, "web", "scripts", "overit.mjs"), "--url", f"http://127.0.0.1:{port}/"],
                           capture_output=True, text=True, cwd=os.path.join(projekt, "web"))
        check("npm run overit: bránu na Apache pozná", o.returncode == 0 and "V pořádku" in o.stdout, o.stdout + o.stderr)

        cid2, port2 = apache(bez_rewrite, dr)
        kontejnery.append(cid2)
        k, t, _ = dotaz(port2, "/")
        check("Apache bez mod_rewrite: 500, ne otevřený web", k == 500 and "UVOD-WEBU" not in t, (k, t[:200]))

        docroot(projekt, otevreny, dr)
        k, t, _ = dotaz(port, "/")
        check("Apache, otevřený web: úvod bez cookie 200", k == 200 and "UVOD-WEBU" in t, (k, t[:200]))
    else:
        print("[–] Docker není k dispozici, zkouška na Apache přeskočena")
finally:
    for cid in kontejnery:
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(vysledky)} z {len(vysledky)} správně")
sys.exit(0 if all(vysledky) else 1)
