"""Test tools/nasadit_ftp.py – nahratie webu cez FTP a SFTP proti dočasným serverom na tomto počítači.

Z koreňa repozitára, Pythonom s knižnicami pyftpdlib, asyncssh a paramiko
(napr. python3 -m venv /tmp/t && /tmp/t/bin/pip install pyftpdlib asyncssh paramiko):
  /tmp/t/bin/python -I tests/nasadenie/test_ftp.py skills/ck-pedigree/tools
  … --instalacia   navyše skúsi, že nástroj spustený Pythonom BEZ paramiko si ho sám nainštaluje do .venv-nasadenie
                   (potrebuje internet, trvá desiatky sekúnd)
Servery (FTP, SFTP a web na kontrolu ochrany) bežia len na 127.0.0.1 a len počas testu. Chýbajúca knižnica
preskočí len svoju časť. Nikam inam sa nepripája (okrem --instalacia).
"""
import asyncio, http.server, json, logging, os, re, shutil, subprocess, sys, tempfile, threading, time

TOOLS = os.path.abspath(sys.argv[1])
PY = [sys.executable, "-I", "-X", "utf8"]
HESLO = "tajne heslo 123"
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {str(detail)[-1500:]}"))


def projekt():
    tmp = tempfile.mkdtemp(prefix="nasadenie_")
    os.makedirs(os.path.join(tmp, "tools"))
    shutil.copy(os.path.join(TOOLS, "nasadit_ftp.py"), os.path.join(tmp, "tools"))
    os.makedirs(os.path.join(tmp, "data"))
    json.dump({"nazev": "Test", "prihlaseni": {"otazka": "Pes?", "odpoved": "Alik"}},
              open(os.path.join(tmp, "data", "web.json"), "w", encoding="utf-8"))
    os.utime(os.path.join(tmp, "data", "web.json"), (time.time() - 3600, time.time() - 3600))
    dist = os.path.join(tmp, "web", "dist")
    for rel, obsah in {".htaccess": "RewriteCond %{HTTP_COOKIE} !(^|;)rodokmen=abc\n",
                       "prihlaseni.html": "<script>document.cookie = 'rodokmen=' + x</script>",
                       "index.html": "index", "404.html": "404", "stary.html": "stary",
                       "osoba/1/index.html": "osoba", "img/a.jpg": "x" * 200000}.items():
        p = os.path.join(dist, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(obsah)
    return tmp


def env_subor(tmp, meno, riadky):
    p = os.path.join(tmp, meno)
    open(p, "w", encoding="utf-8").write("\n".join(riadky) + "\n")
    return p


def spust(tmp, *args, py=None):
    r = subprocess.run((py or PY) + ["tools/nasadit_ftp.py", *args], cwd=tmp, capture_output=True, text=True,
                       timeout=300)
    r.vystup = r.stdout + r.stderr
    return r


def subory(koren):
    out = set()
    for k, _, mena in os.walk(koren):
        for m in mena:
            out.add(os.path.relpath(os.path.join(k, m), koren).replace(os.sep, "/"))
    return out


# ---------- web na kontrolu ochrany ----------
class Web(http.server.BaseHTTPRequestHandler):
    chraneny = True   # stránky a obrázky webu
    brana = True      # skúšobná adresa pred nahratím zvyšku webu (rodokmen-skuska-ochrany.jpg)

    def do_GET(self):
        ok = Web.brana if "skuska-ochrany" in self.path else Web.chraneny
        kod, telo = ((401, "<script>document.cookie = 'rodokmen=' + x</script>") if ok else (200, "verejne"))
        self.send_response(kod)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(telo.encode())

    def log_message(self, *a):
        pass


web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Web)
threading.Thread(target=web.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{web.server_address[1]}"

# ---------- bez servera ----------
tmp = projekt()
try:
    r = spust(tmp, "--skusobne")
    ma("--skusobne bez .env: len plán, nič sa nepripája", r.returncode == 0 and "Nahrať: 7" in r.vystup
       and "Skúšobný beh" in r.vystup, r.vystup)
    os.rename(os.path.join(tmp, "web", "dist", ".htaccess"), os.path.join(tmp, "ht.bak"))
    r = spust(tmp, "--skusobne")
    ma("web bez .htaccess s otázkou → odmietne (bol by verejný)", r.returncode != 0 and "verejný" in r.vystup, r.vystup)
    os.rename(os.path.join(tmp, "ht.bak"), os.path.join(tmp, "web", "dist", ".htaccess"))
    r = spust(tmp, "--help")
    ma("--help: vypíše nápovedu, nič nenahráva (ani nehľadá .env)", r.returncode == 0 and "Prepínače:" in r.vystup
       and "Chýba súbor" not in r.vystup, r.vystup)
    for zly in ("--skusobné", "--skusobne=1", "nahraj"):
        r = spust(tmp, zly)
        ma(f"neznámy prepínač „{zly}“ → stop, nič sa nespustí", r.returncode == 2 and "Neznámy prepínač" in r.vystup, r.vystup)
    # otvorený web (audit 008, N11): len s plnou ochranou žijúcich a nie zo staršieho buildu
    shutil.copy(os.path.join(TOOLS, "zijuci.py"), os.path.join(tmp, "tools"))
    wj = os.path.join(tmp, "data", "web.json")
    for rezim, smie in ((None, False), ("vypnuta", False), ("vyberova", False), ("plna", True)):
        json.dump(dict(prihlaseni=dict(otevreny=True), **({"ochrana_zijucich": rezim} if rezim else {})),
                  open(wj, "w", encoding="utf-8"))
        os.utime(wj, (time.time() - 3600, time.time() - 3600))
        r = spust(tmp, "--skusobne")
        ma(f"otvorený web, ochrana {rezim}: {'prejde' if smie else 'stop'}", (r.returncode == 0) is smie
           and (smie or "otvorený komukoľvek" in r.vystup), r.vystup)
    os.utime(wj, (time.time() + 60, time.time() + 60))
    r = spust(tmp, "--skusobne")
    ma("otvorený web: nastavenie novšie než build → stop", r.returncode != 0 and "novšie než hotový web" in r.vystup, r.vystup)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------- FTP ----------
try:
    from pyftpdlib.authorizers import DummyAuthorizer
    from pyftpdlib.handlers import FTPHandler
    from pyftpdlib.servers import FTPServer
except ImportError:
    ma("FTP časť preskočená – chýba pyftpdlib", True)
else:
    koren = tempfile.mkdtemp(prefix="ftp_server_")
    os.makedirs(os.path.join(koren, "www"))
    open(os.path.join(koren, "www", "cudzi.txt"), "w").write("nie môj")
    auth = DummyAuthorizer()
    auth.add_user("skuska", HESLO, koren, perm="elradfmwMT")
    FTPHandler.authorizer = auth
    server = FTPServer(("127.0.0.1", 0), FTPHandler)
    port = server.address[1]
    logging.disable(logging.INFO)   # pyftpdlib inak vypisuje každý príkaz
    stop = threading.Event()

    def beh():   # server vo vlákne; zastaví ho stop (close_all z iného vlákna by vyhodil chybu)
        while not stop.is_set():
            server.serve_forever(timeout=0.2, blocking=False)
        server.close_all()
    vlakno = threading.Thread(target=beh, daemon=True)
    vlakno.start()
    tmp = projekt()
    zaklad = ["FTP_HOST=127.0.0.1", f"FTP_PORT={port}", "FTP_USER=skuska", f'FTP_PASSWORD="{HESLO}"', "FTP_DIR=/www"]
    env = env_subor(tmp, "ftp.env", zaklad + ["FTP_TLS=0", f"WEB_URL={URL}"])
    www = os.path.join(koren, "www")
    try:
        r = spust(tmp, "--env", env)
        ma("FTP: prvé nahratie + kontrola ochrany (401)", r.returncode == 0 and "OK: úvodná stránka" in r.vystup
           and subory(www) == subory(os.path.join(tmp, "web", "dist")) | {"cudzi.txt"}, r.vystup)
        ma("FTP: heslo sa nikde nevypíše", HESLO not in r.vystup)
        dist = os.path.join(tmp, "web", "dist")
        open(os.path.join(dist, "index.html"), "w").write("index 2")
        os.remove(os.path.join(dist, "stary.html"))
        open(os.path.join(dist, "novy.html"), "w").write("novy")
        r = spust(tmp, "--env", env, "--bez-overenia")
        ma("FTP: len zmenené (2) a zmazané (1)", r.returncode == 0 and "Nahrať: 2" in r.vystup
           and "zmazať zo servera: 1" in r.vystup and "stary.html" not in subory(www)
           and open(os.path.join(www, "index.html")).read() == "index 2", r.vystup)
        ma("FTP: cudzí súbor na serveri ostal", os.path.exists(os.path.join(www, "cudzi.txt")))
        ma("FTP: nezostali dočasné súbory", not [f for f in subory(www) if f.endswith(".nahrava")], subory(www))
        r = spust(tmp, "--env", env)
        ma("FTP: bez zmien → nie je čo nahrať", r.returncode == 0 and "nie je čo nahrať" in r.vystup, r.vystup)
        open(os.path.join(dist, "index.html"), "w").write("index 3")
        r = spust(tmp, "--env", env_subor(tmp, "zle.env", zaklad[:3] + ['FTP_PASSWORD="zle"', "FTP_TLS=0", f"WEB_URL={URL}"]))
        ma("FTP: zlé heslo → 530, nič nenahrá", r.returncode != 0 and "530" in r.vystup
           and open(os.path.join(www, "index.html")).read() == "index 2", r.vystup)
        r = spust(tmp, "--env", env_subor(tmp, "bez.env", zaklad[:3]))
        ma("FTP: chýba heslo → vypíše len názvy kľúčov", r.returncode != 0 and "FTP_PASSWORD" in r.vystup
           and "FTP_HOST" in r.vystup and "127.0.0.1" not in r.vystup, r.vystup)
        r = spust(tmp, "--env", env_subor(tmp, "tls.env", zaklad + [f"WEB_URL={URL}"]))
        ma("FTP: server bez FTPS → zrozumiteľná chyba", r.returncode != 0 and "FTPS" in r.vystup, r.vystup)
        r = spust(tmp, "--env", env, "--help")
        ma("FTP: --help s platným .env nič nenahrá", r.returncode == 0 and "Prepínače:" in r.vystup
           and open(os.path.join(www, "index.html")).read() == "index 2", r.vystup)
        Web.brana = Web.chraneny = False
        r = spust(tmp, "--env", env)
        ma("FTP: server nevracia rodinnú otázku → STOP pred nahratím zvyšku, kód 2", r.returncode == 2 and "STOP" in r.vystup
           and "NENAHRAL" in r.vystup and open(os.path.join(www, "index.html")).read() == "index 2", r.vystup)
        Web.brana = True
        r = spust(tmp, "--env", env)
        ma("FTP: web po nahratí bez ochrany → varovanie a kód 2", r.returncode == 2 and "VEREJNÝ" in r.vystup, r.vystup)
        Web.chraneny = True
        open(os.path.join(dist, "index.html"), "w").write("index 4")
        mrtva = env_subor(tmp, "mrtva.env", zaklad + ["FTP_TLS=0", "WEB_URL=http://127.0.0.1:9"])
        r = spust(tmp, "--env", mrtva)
        ma("FTP: adresa webu neodpovedá → STOP, zvyšok nenahrá", r.returncode == 2 and "STOP" in r.vystup
           and open(os.path.join(www, "index.html")).read() == "index 3", r.vystup)
        bezurl = env_subor(tmp, "bezurl.env", zaklad + ["FTP_TLS=0"])
        r = spust(tmp, "--env", bezurl)
        ma("FTP: bez WEB_URL → odmietne nahrať (nedá sa overiť ochrana)", r.returncode == 2 and "chýba adresa webu" in r.vystup
           and open(os.path.join(www, "index.html")).read() == "index 3", r.vystup)
        r = spust(tmp, "--env", bezurl, "--bez-overenia")
        ma("FTP: bez WEB_URL s --bez-overenia → nahrá a pripomenie ručnú kontrolu", r.returncode == 0 and "neoveril" in r.vystup
           and open(os.path.join(www, "index.html")).read() == "index 4", r.vystup)
        # iný priečinok na serveri: záznam o nahratí neplatí – nahrá všetko vrátane .htaccess a nič nemaže
        os.makedirs(os.path.join(koren, "www2"))
        open(os.path.join(koren, "www2", "stary.html"), "w").write("cudzí súbor rovnakého mena")
        ine = env_subor(tmp, "ine.env", [x for x in zaklad if not x.startswith("FTP_DIR")]
                        + ["FTP_DIR=/www2", "FTP_TLS=0", f"WEB_URL={URL}"])
        r = spust(tmp, "--env", ine)
        www2 = os.path.join(koren, "www2")
        ma("FTP: iný priečinok → nahrá celý web vrátane .htaccess, nič nemaže", r.returncode == 0 and "išlo inam" in r.vystup
           and subory(dist) <= subory(www2) and ".htaccess" in subory(www2)
           and os.path.exists(os.path.join(www2, "stary.html")), r.vystup + str(sorted(subory(www2))))
        r = spust(tmp, "--env", ine)
        ma("FTP: druhé nahratie do nového priečinka → nie je čo nahrať", r.returncode == 0 and "nie je čo nahrať" in r.vystup,
           r.vystup)
    finally:
        stop.set()
        vlakno.join(5)
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(koren, ignore_errors=True)

# ---------- SFTP ----------
try:
    import asyncssh
    import paramiko  # noqa: F401 – nástroj ho použije v tom istom Pythone
except ImportError:
    asyncssh = None
    ma("SFTP časť preskočená – chýba asyncssh alebo paramiko", True)


class SftpServer:
    """asyncssh SFTP server vo vlákne; restart() s iným kľúčom na tom istom porte."""

    def __init__(self, koren):
        self.koren, self.loop, self.server, self.port = koren, asyncio.new_event_loop(), None, 0
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    def start(self, kluc):
        class S(asyncssh.SSHServer):
            def begin_auth(self, u): return True
            def password_auth_supported(self): return True
            def validate_password(self, u, p): return u == "skuska" and p == HESLO

        async def a():
            return await asyncssh.listen("127.0.0.1", self.port, server_host_keys=[kluc], server_factory=S,
                                         sftp_factory=lambda ch: asyncssh.SFTPServer(ch, chroot=self.koren))
        self.server = asyncio.run_coroutine_threadsafe(a(), self.loop).result(10)
        self.port = self.server.sockets[0].getsockname()[1]

    def stop(self):
        async def a():
            self.server.close()
            await self.server.wait_closed()
        asyncio.run_coroutine_threadsafe(a(), self.loop).result(10)


if asyncssh:
    koren = tempfile.mkdtemp(prefix="sftp_server_")
    os.makedirs(os.path.join(koren, "www"))
    www = os.path.join(koren, "www")
    srv = SftpServer(koren)
    srv.start(asyncssh.generate_private_key("ssh-ed25519"))
    tmp = projekt()
    env = env_subor(tmp, "sftp.env", ["SFTP_HOST=127.0.0.1", f"SFTP_PORT={srv.port}", "SFTP_USER=skuska",
                                       f'SFTP_PASSWORD="{HESLO}"', "SFTP_DIR=/www", f"WEB_URL={URL}"])
    try:
        r = spust(tmp, "--env", env)
        ma("SFTP: neznámy kľúč servera → odtlačok, nič nenahrá", r.returncode != 0 and "SHA256:" in r.vystup
           and not subory(www), r.vystup)
        sha = re.search(r"SHA256:[A-Za-z0-9+/]{43}", r.vystup).group()
        kh = os.path.join(tmp, "web", ".sftp_known_hosts")
        r = spust(tmp, "--env", env, "--prijmi-kluc")
        ma("SFTP: --prijmi-kluc bez odtlačku → odmietne", r.returncode == 2 and not subory(www) and not os.path.exists(kh), r.vystup)
        r = spust(tmp, "--env", env, "--prijmi-kluc", "SHA256:" + "A" * 43)
        ma("SFTP: --prijmi-kluc s iným odtlačkom → kľúč neuloží, nič nenahrá", r.returncode != 0 and "iný kľúč" in r.vystup
           and not subory(www) and not os.path.exists(kh), r.vystup)
        r = spust(tmp, "--env", env, "--prijmi-kluc", sha)
        ma("SFTP: --prijmi-kluc → uloží kľúč a nahrá web", r.returncode == 0 and "šifrované SFTP" in r.vystup
           and subory(www) == subory(os.path.join(tmp, "web", "dist"))
           and os.path.exists(os.path.join(tmp, "web", ".sftp_known_hosts")), r.vystup)
        ma("SFTP: heslo sa nikde nevypíše", HESLO not in r.vystup)
        dist = os.path.join(tmp, "web", "dist")
        open(os.path.join(dist, "index.html"), "w").write("index 2")
        os.remove(os.path.join(dist, "stary.html"))
        r = spust(tmp, "--env", env, "--bez-overenia")
        ma("SFTP: zmena + zmazanie (bez --prijmi-kluc, kľúč je známy)", r.returncode == 0 and "Nahrať: 1" in r.vystup
           and "stary.html" not in subory(www) and open(os.path.join(www, "index.html")).read() == "index 2", r.vystup)
        open(os.path.join(dist, "index.html"), "w").write("index 3")
        zle = env_subor(tmp, "zle.env", open(env).read().replace(HESLO, "zle").splitlines())
        r = spust(tmp, "--env", zle)
        ma("SFTP: zlé heslo → odmietne", r.returncode != 0 and "odmietol prihlásenie" in r.vystup, r.vystup)
        srv.stop()
        srv.start(asyncssh.generate_private_key("ssh-ed25519"))      # iný kľúč, ten istý port
        r = spust(tmp, "--env", env)
        ma("SFTP: zmenený kľúč servera → zastaví, nič nepošle", r.returncode != 0 and "ZMENIL" in r.vystup
           and open(os.path.join(www, "index.html")).read() == "index 2", r.vystup)
    finally:
        srv.stop()
        shutil.rmtree(tmp, ignore_errors=True)

    if "--instalacia" in sys.argv:
        holy = next((p for p in (shutil.which("python3"), "/usr/bin/python3", shutil.which("python"))
                     if p and subprocess.run([p, "-c", "import paramiko"], capture_output=True).returncode != 0), None)
        if not holy:
            ma("--instalacia: nenašiel som Python bez paramiko – preskočené", True)
        else:
            shutil.rmtree(www, ignore_errors=True)
            os.makedirs(www)
            srv.start(asyncssh.generate_private_key("ssh-ed25519"))
            tmp = projekt()
            env = env_subor(tmp, "sftp.env", ["SFTP_HOST=127.0.0.1", f"SFTP_PORT={srv.port}", "SFTP_USER=skuska",
                                               f'SFTP_PASSWORD="{HESLO}"', "SFTP_DIR=/www"])
            try:
                r = spust(tmp, "--env", env, "--bez-overenia", py=[holy, "-I"])
                sha = re.search(r"SHA256:[A-Za-z0-9+/]{43}", r.vystup).group()
                r = spust(tmp, "--env", env, "--prijmi-kluc", sha, "--bez-overenia", py=[holy, "-I"])
                ma("--instalacia: paramiko sa nainštaloval do .venv-nasadenie a web je nahratý",
                   r.returncode == 0 and os.path.isdir(os.path.join(tmp, ".venv-nasadenie")) and subory(www), r.vystup)
            finally:
                srv.stop()
                shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(koren, ignore_errors=True)

web.shutdown()
print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
