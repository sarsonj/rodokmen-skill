#!/usr/bin/env python3
"""Nahratie hotového webu (web/dist) na vlastný hosting cez SFTP, FTPS alebo FTP – synchronizácia (ck-pedigree).

Spúšťa sa z priečinka web/:  npm run nasadit-ftp   (= export s --nasazeni, build a tento nástroj)
Ručne z koreňa projektu:    python3 -I tools/nasadit_ftp.py [prepínače]   (Windows: python -I -X utf8 …)
Postup a vysvetlenie: reference/web.md → „Vlastný hosting cez FTP/SFTP“.

Prístupové údaje sú v súbore .env v koreni projektu (je v .gitignore). Vypĺňa ho používateľ sám; nástroj hodnoty
NIKDY nevypisuje a Claude ich nečíta.
  FTP_HOST          server                                   (aj SFTP_HOST, FTP_SERVER)
  FTP_USER          používateľ                               (aj SFTP_USER, FTP_USERNAME, FTP_LOGIN)
  FTP_PASSWORD      heslo – netreba pri SSH kľúči            (aj SFTP_PASSWORD, FTP_PASS, FTP_PWD)
  FTP_DIR           priečinok webu na serveri – nepovinné, inak priečinok po prihlásení
                                                             (aj SFTP_DIR, FTP_PATH, FTP_REMOTE_DIR)
  FTP_PORT          port – nepovinné (aj SFTP_PORT); predvolený 22 pri SFTP, inak 21
  FTP_PROTOKOL      sftp / ftps / ftp – nepovinné; bez neho SFTP, keď je port 22 alebo sú v .env kľúče SFTP_…,
                    inak FTPS
  SFTP_KEY          cesta k súkromnému SSH kľúču namiesto hesla (aj SSH_KEY); heslo ku kľúču SFTP_KEY_HESLO
  FTP_TLS           len FTP: 1 = šifrované FTPS (predvolené), 0 = obyčajné FTP (heslo ide sieťou nešifrovane)
  FTP_TLS_OVERENIE  len FTPS: 0 = neoverovať certifikát servera (len v núdzi)
  FTP_TLS12         len FTPS: 1 = obmedziť šifrovanie na TLS 1.2 (pri chybe 522/425 pri prenose)
  WEB_URL           adresa webu (https://…) – po nahratí overí, že ho chráni rodinná otázka

SFTP potrebuje knižnicu paramiko: pri prvom použití ju nástroj sám nainštaluje do .venv-nasadenie v projekte
(jednorazovo, potrebuje internet) a odvtedy sa spúšťa v ňom.

Kľúč servera (SFTP): pri prvom spojení nástroj kľúč servera nepozná – vypíše jeho odtlačok a skončí. Používateľ ho
porovná s údajom hostingu a až potom spustí znova s --prijmi-kluc SHA256:<odtlačok od hostingu> (Claude ho nesmie
potvrdiť sám). Kľúč sa uloží len pri presnej zhode odtlačku, do web/.sftp_known_hosts, a odvtedy sa pri každom spojení overuje; zmenený kľúč = zastavenie, nič sa nepošle.

Čo robí:
  * nahrá len súbory zmenené od posledného nahratia (porovnáva s web/.ftp_stav.json); záznam platí len pre server
    a priečinok, kam sa naposledy nahrávalo – pri inom serveri alebo priečinku nahrá všetko a nič nemaže,
  * súbory, ktoré z webu zmizli, zmaže zo servera – len tie, ktoré tam predtým nahral sám (cudzie nechá),
  * najprv nahrá .htaccess a prihlaseni.html, aby web nebol ani chvíľu bez ochrany,
  * pred nahratím odmietne web bez .htaccess s rodinnou otázkou (okrem webu nastaveného ako otvorený),
  * každý súbor nahrá pod dočasným menom a až potom premenuje (návštevník nedostane polovičný súbor),
  * pri výpadku sa pripojí znova; po prerušení stačí spustiť znova – pokračuje, kde skončil,
  * web s rodinnou otázkou potrebuje WEB_URL (alebo --url): hneď po nahratí .htaccess a prihlaseni.html overí, že
    server rodinnú otázku naozaj vracia, a až potom nahrá zvyšok; ak nie, skončí kódom 2 a zvyšok webu nenahrá,
  * nakoniec overí, že úvodná stránka aj obrázok bez prihlásenia vracajú rodinnú otázku (401); ak nie, skončí
    kódom 2 s varovaním, že web je verejný; ak sa kontrola nedala vykonať (sieť), skončí kódom 3.

Prepínače:
  --skusobne       nepripojí sa a nič nenahrá – len vypíše, čo by nahral a zmazal (.env nečíta)
  --vsetko         nahrá všetko znova (napr. keď sa na serveri niečo stratilo)
  --nemazat        súbory, ktoré z webu zmizli, nechá na serveri
  --bez-overenia   nekontroluje ochranu webu (ani pred nahratím zvyšku, ani po ňom) – len keď web ešte nemá adresu;
                   potom ho over v anonymnom okne prehliadača
  -h, --help       vypíše túto nápovedu a nič nerobí
  --url ADRESA     adresa webu na kontrolu ochrany (namiesto WEB_URL)
  --prijmi-kluc SHA256:…  (SFTP) uloží ešte neznámy kľúč servera, len keď má presne tento odtlačok (od hostingu)
  --env CESTA      iný súbor s prístupovými údajmi (testy)
  --dist CESTA     iný priečinok s webom (testy; stav a kľúč servera sa ukladajú vedľa neho)
"""
import base64
import ftplib
import hashlib
import json
import os
import posixpath
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, ".venv-nasadenie")
VENV_PY = os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")
PRVE = [".htaccess", "prihlaseni.html", "404.html"]   # ochrana webu ide na server ako prvá
BRANA = re.compile(r"document\.cookie\s*=\s*'rodokmen=")  # prihlasovacia stránka (ako web/scripts/overit.mjs)
DOCASNA = ".nahrava"


def tvar(n, jeden, dva_styri, pat):
    """Slovenský tvar podľa počtu: 1 súbor, 2–4 súbory, 5 (a 0) súborov."""
    return jeden if n == 1 else dva_styri if 2 <= n <= 4 else pat


def koniec(sprava, kod=1):
    print(sprava)
    sys.exit(kod)


def argument(meno):
    if meno in sys.argv:
        i = sys.argv.index(meno)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
        koniec(f"Za {meno} chýba hodnota.")
    return None


class Trvala(Exception):
    """Chyba, pri ktorej nepomôže znova sa pripojiť (zlé meno súboru, chýbajúce právo…)."""


# ---------- prístupové údaje ----------

def nacitaj_env(cesta):
    if not os.path.isfile(cesta):
        koniec(f"Chýba súbor s prístupovými údajmi {cesta} (FTP_HOST, FTP_USER, FTP_PASSWORD, prípadne FTP_DIR).")
    env = {}
    for riadok in open(cesta, encoding="utf-8"):
        r = riadok.strip()
        if not r or r.startswith("#") or "=" not in r:
            continue
        if r.startswith("export "):
            r = r[7:]
        k, v = r.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        env[k] = v
    return env


def hodnota(env, *mena, povinne=True, predvolene=None):
    for m in mena:
        if env.get(m):
            return env[m]
    if povinne:
        najdene = ", ".join(sorted(env)) or "žiadne"
        koniec(f"V .env chýba {mena[0]} (prípadne {', '.join(mena[1:])}). Nájdené kľúče: {najdene} (hodnoty nevypisujem).")
    return predvolene


def nastavenia(env):
    ano = lambda h: str(h).strip().lower() not in ("0", "nie", "no", "false", "off", "")
    port = hodnota(env, "FTP_PORT", "SFTP_PORT", povinne=False)
    protokol = (hodnota(env, "FTP_PROTOKOL", "FTP_PROTOCOL", "PROTOKOL", povinne=False, predvolene="") or "").lower()
    tls = ano(hodnota(env, "FTP_TLS", povinne=False, predvolene="1"))
    if not protokol:
        if port == "22" or any(k.startswith("SFTP_") for k in env):
            protokol = "sftp"
        else:
            protokol = "ftps" if tls else "ftp"
    if protokol not in ("sftp", "ftps", "ftp"):
        koniec(f"FTP_PROTOKOL musí byť sftp, ftps alebo ftp (je „{protokol}“).")
    kluc = hodnota(env, "SFTP_KEY", "SSH_KEY", "FTP_KEY", povinne=False, predvolene="")
    return {
        "protokol": protokol,
        "host": hodnota(env, "FTP_HOST", "SFTP_HOST", "FTP_SERVER"),
        "user": hodnota(env, "FTP_USER", "SFTP_USER", "FTP_USERNAME", "FTP_LOGIN"),
        "heslo": hodnota(env, "FTP_PASSWORD", "SFTP_PASSWORD", "FTP_PASS", "FTP_PWD", povinne=not kluc, predvolene=None),
        "kluc": os.path.expanduser(kluc) if kluc else "",
        "kluc_heslo": hodnota(env, "SFTP_KEY_HESLO", "SFTP_KEY_PASSPHRASE", povinne=False, predvolene=None),
        "dir": hodnota(env, "FTP_DIR", "SFTP_DIR", "FTP_PATH", "FTP_REMOTE_DIR", povinne=False, predvolene=""),
        "port": int(port or (22 if protokol == "sftp" else 21)),
        "overenie": ano(hodnota(env, "FTP_TLS_OVERENIE", povinne=False, predvolene="1")),
        "tls12": ano(hodnota(env, "FTP_TLS12", povinne=False, predvolene="0")),
        "url": argument("--url") or hodnota(env, "WEB_URL", povinne=False, predvolene=""),
    }


# ---------- miestny web ----------

def kontrola_pred(dist):
    if not os.path.isfile(os.path.join(dist, "index.html")):
        koniec(f"V {dist} nie je hotový web – najprv: cd web && npm run data -- --nasazeni && npm run build")
    web = json.load(open(os.path.join(ROOT, "data", "web.json"), encoding="utf-8-sig"))
    otvoreny = bool((web.get("prihlaseni") or {}).get("otevreny"))
    if otvoreny:   # otvorený web len s plnou ochranou žijúcich (tools/zijuci.py)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import zijuci
        chyba = zijuci.otvoreny_bez_ochrany(web)
        if chyba:
            koniec("CHYBA: " + chyba)
    else:
        ht = os.path.join(dist, ".htaccess")
        if not os.path.isfile(ht) or "rodokmen=" not in open(ht, encoding="utf-8").read():
            koniec("CHYBA: v priečinku webu chýba .htaccess s rodinnou otázkou – na serveri by bol web verejný.\n"
                   "Najprv: cd web && npm run data -- --nasazeni && npm run build")
        if not os.path.isfile(os.path.join(dist, "prihlaseni.html")):
            koniec("CHYBA: chýba prihlaseni.html – najprv: cd web && npm run data -- --nasazeni && npm run build")
    data = os.path.join(ROOT, "data")
    zmeny = [os.path.getmtime(os.path.join(data, f)) for f in os.listdir(data) if f.endswith((".py", ".json"))]
    if zmeny and max(zmeny) > os.path.getmtime(os.path.join(dist, "index.html")):
        if otvoreny:   # starší web mohol vzniknúť ešte bez ochrany žijúcich
            koniec("CHYBA: údaje alebo nastavenie v data/ sú novšie než hotový web a web je otvorený komukoľvek. "
                   "Najprv: cd web && npm run data -- --nasazeni && npm run build")
        print("POZOR: údaje v data/ sú novšie než hotový web – nahrávam starší stav. Aktuálny web: "
              "cd web && npm run data -- --nasazeni && npm run build")
    return otvoreny


def lokalne_subory(dist):
    subory = {}
    for koren, priecinky, mena in os.walk(dist):
        priecinky.sort()
        for meno in sorted(mena):
            if meno in (".DS_Store", "Thumbs.db") or meno.endswith(DOCASNA):
                continue
            cesta = os.path.join(koren, meno)
            rel = os.path.relpath(cesta, dist).replace(os.sep, "/")
            h = hashlib.sha256()
            with open(cesta, "rb") as f:
                for blok in iter(lambda: f.read(1 << 20), b""):
                    h.update(blok)
            subory[rel] = {"sha256": h.hexdigest(), "velkost": os.path.getsize(cesta)}
    return subory


def nacitaj_stav(cesta):
    """(súbory, server) z posledného nahratia. server = „protokol://host:port/priečinok“, kam sa nahrávalo."""
    if os.path.isfile(cesta):
        try:
            d = json.load(open(cesta, encoding="utf-8"))
            return d.get("subory", {}), d.get("server") or ""
        except (ValueError, OSError, AttributeError):
            print(f"POZOR: {cesta} sa nedá prečítať – nahrám všetko znova.")
    return {}, ""


def uloz_stav(cesta, subory, server):
    docasny = cesta + ".tmp"
    with open(docasny, "w", encoding="utf-8") as f:
        json.dump({"server": server, "ulozene": time.strftime("%Y-%m-%d %H:%M:%S"), "subory": subory},
                  f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(docasny, cesta)


def mb(bajty):
    return f"{bajty / 1048576:.1f} MB"


# ---------- FTP / FTPS ----------

class FTPS(ftplib.FTP_TLS):
    """FTPS, ktoré pre dátové spojenie znova použije TLS reláciu (vyžaduje to napr. vsftpd alebo ProFTPD)."""

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(conn, server_hostname=self.host, session=self.sock.session)
        return conn, size


class FtpSpojenie:
    PRECHODNE = (ftplib.error_temp, ftplib.error_reply, OSError, EOFError)

    def __init__(self, cfg):
        self.cfg = cfg
        self.ftp = None

    def popis(self):
        return "šifrované FTPS" if self.cfg["protokol"] == "ftps" else "NEŠIFROVANÉ FTP"

    def pripoj(self):
        cfg = self.cfg
        if cfg["protokol"] == "ftps":
            ctx = ssl.create_default_context()
            if not cfg["overenie"]:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
            if cfg["tls12"]:
                ctx.maximum_version = ssl.TLSVersion.TLSv1_2
            ftp = FTPS(context=ctx, timeout=60)
        else:
            ftp = ftplib.FTP(timeout=60)
        try:
            ftp.connect(cfg["host"], cfg["port"])
            ftp.login(cfg["user"], cfg["heslo"])
            if cfg["protokol"] == "ftps":
                ftp.prot_p()
        except ssl.SSLCertVerificationError as e:
            koniec(f"Certifikát FTP servera sa nedá overiť ({e.verify_message}).\n"
                   "  • Ak píše „unable to get local issuer certificate“: na Macu spusti „Install Certificates.command“\n"
                   "    z priečinka Python v Aplikáciách a skús znova.\n"
                   "  • Ak certifikát patrí inému názvu servera: daj do FTP_HOST názov z certifikátu (spýtaj sa hostingu),\n"
                   "    alebo v núdzi FTP_TLS_OVERENIE=0 (šifrované, ale bez overenia servera).")
        except ftplib.error_perm as e:
            if str(e).startswith("530"):
                koniec("Server odmietol prihlásenie (530) – skontroluj FTP_USER a FTP_PASSWORD v .env.")
            if cfg["protokol"] == "ftps" and str(e)[:3] in ("500", "502", "504", "534"):
                koniec(f"Server zrejme nepodporuje šifrované FTPS ({str(e)[:60]}).\n"
                       "Ak server vie SFTP (port 22), daj do .env FTP_PROTOKOL=sftp. "
                       "FTP_TLS=0 použi len ak to inak nejde – heslo potom ide sieťou nešifrovane.")
            koniec(f"Server odmietol spojenie: {e}")
        except (OSError, EOFError) as e:
            koniec(f"Spojenie so serverom {cfg['host']}:{cfg['port']} zlyhalo: {e}")
        if cfg["dir"]:
            try:
                ftp.cwd(cfg["dir"])
            except ftplib.error_perm as e:
                koniec(f"Priečinok FTP_DIR na serveri neexistuje alebo doň nie je prístup: {e}")
        self.ftp = ftp
        return ftp.pwd()

    def _trvala(self, e):
        if str(e)[:3] in ("522", "425") and self.cfg["protokol"] == "ftps":
            return Trvala(f"Server odmietol šifrovaný prenos ({str(e)[:80]}). Skús do .env pridať FTP_TLS12=1.")
        return Trvala(str(e))

    def mkdir(self, cesta):
        try:
            self.ftp.mkd(cesta)
        except ftplib.error_perm as e:
            if str(e)[:3] not in ("550", "521", "553"):   # 550/521 = už existuje
                raise self._trvala(e)

    def nahraj(self, miestny, ciel):
        docasny = ciel + DOCASNA
        try:
            with open(miestny, "rb") as f:
                self.ftp.storbinary("STOR " + docasny, f, blocksize=65536)
            try:
                self.ftp.rename(docasny, ciel)
            except ftplib.error_perm:           # niektoré servery nepremenujú na existujúci súbor
                try:
                    self.ftp.delete(ciel)
                except ftplib.error_perm:
                    pass
                self.ftp.rename(docasny, ciel)
        except ftplib.error_perm as e:
            raise self._trvala(e)

    def zmaz(self, cesta):
        try:
            self.ftp.delete(cesta)
        except ftplib.error_perm as e:
            if not str(e).startswith("550"):    # 550 = už tam nie je
                raise self._trvala(e)

    def zavri(self):
        try:
            self.ftp.quit()
        except Exception:
            try:
                self.ftp.close()
            except Exception:
                pass


# ---------- SFTP (SSH) ----------

def zabezpec_paramiko():
    """Na SFTP treba paramiko – ak ho Python nemá, nainštaluje ho do .venv-nasadenie a nástroj spustí znova v ňom."""
    try:
        import paramiko  # noqa: F401
        return
    except ImportError:
        pass
    rucne = ("python -m venv .venv-nasadenie && .venv-nasadenie\\Scripts\\python -m pip install paramiko" if os.name == "nt"
             else "python3 -m venv .venv-nasadenie && .venv-nasadenie/bin/python -m pip install paramiko")
    if os.path.realpath(sys.prefix) == os.path.realpath(VENV):
        koniec("V prostredí .venv-nasadenie chýba paramiko. V koreni projektu spusti: " + rucne)
    if not (os.path.isfile(VENV_PY) and subprocess.run([VENV_PY, "-c", "import paramiko"], capture_output=True).returncode == 0):
        print("SFTP potrebuje knižnicu paramiko – inštalujem ju jednorazovo do .venv-nasadenie v projekte "
              "(potrebuje internet)…", flush=True)
        try:
            if not os.path.isfile(VENV_PY):
                subprocess.run([sys.executable, "-m", "venv", VENV], check=True)
            subprocess.run([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "paramiko"], check=True)
        except (subprocess.CalledProcessError, OSError) as e:
            koniec(f"paramiko sa nepodarilo nainštalovať ({e}). V koreni projektu ručne: {rucne}")
    sys.stdout.flush()
    r = subprocess.run([VENV_PY, "-I", "-X", "utf8", os.path.abspath(sys.argv[0])] + sys.argv[1:])
    sys.exit(r.returncode)


def potvrdeny_odtlacok():
    """Hodnota --prijmi-kluc: odtlačok SHA256, ktorý používateľ porovnal s údajom hostingu (None = prepínač nie je)."""
    if "--prijmi-kluc" not in sys.argv:
        return None
    i = sys.argv.index("--prijmi-kluc")
    h = sys.argv[i + 1].strip().rstrip("=") if i + 1 < len(sys.argv) else ""
    if not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", h):
        koniec("Za --prijmi-kluc patrí celý odtlačok kľúča servera od hostingu: --prijmi-kluc SHA256:… "
               "(SHA256: a 43 znakov). Nič som nenahral.", 2)
    return h


def odtlacok(kluc):
    return "SHA256:" + base64.b64encode(hashlib.sha256(kluc.asbytes()).digest()).decode().rstrip("=")


class SftpSpojenie:
    def __init__(self, cfg, known_hosts, prijmi):
        import paramiko
        self.paramiko = paramiko
        self.cfg = cfg
        self.known_hosts = known_hosts
        self.prijmi = prijmi
        self.ssh = self.sftp = None
        self.PRECHODNE = (paramiko.SSHException, EOFError, OSError)

    def popis(self):
        return "šifrované SFTP"

    def pripoj(self):
        paramiko, cfg = self.paramiko, self.cfg
        kh, prijmi = self.known_hosts, self.prijmi

        class Politika(paramiko.MissingHostKeyPolicy):
            def missing_host_key(self, client, hostname, key):
                if prijmi and prijmi != odtlacok(key):
                    koniec(f"!!! Server {hostname} teraz predložil iný kľúč, než si potvrdil:\n"
                           f"  server:    {key.get_name()} {odtlacok(key)}\n  potvrdený: {prijmi}\n"
                           "Nič som neuložil ani neposlal. Skontroluj, či je odtlačok opísaný celý a patrí k rovnakému typu kľúča "
                           f"({key.get_name()}); ak áno, môže ísť o podvrhnutý server – over to u hostingu.")
                if not prijmi:
                    koniec(f"Kľúč servera {hostname} ešte nepoznám:\n  {key.get_name()} {odtlacok(key)}\n"
                           "Porovnaj tento odtlačok s tým, ktorý uvádza hosting (alebo sa ho spýtaj).\n"
                           "Ak sedí, spusti znova a odtlačok vlož za prepínač (z priečinka web/):\n"
                           "  npm run nasadit-ftp -- --prijmi-kluc SHA256:…\n"
                           "(Odtlačok potvrdzuje používateľ – Claude ho nesmie prijať sám.)")
                hk = paramiko.HostKeys()
                if os.path.isfile(kh):
                    hk.load(kh)
                hk.add(hostname, key.get_name(), key)
                hk.save(kh)
                print(f"Kľúč servera uložený do {kh}: {key.get_name()} {odtlacok(key)}")

        ssh = paramiko.SSHClient()
        try:
            ssh.load_system_host_keys()
        except (OSError, paramiko.SSHException):
            pass
        if os.path.isfile(kh):
            ssh.get_host_keys().load(kh)
        ssh.set_missing_host_key_policy(Politika())
        try:
            ssh.connect(cfg["host"], port=cfg["port"], username=cfg["user"], password=cfg["heslo"],
                        key_filename=cfg["kluc"] or None, passphrase=cfg["kluc_heslo"],
                        look_for_keys=False, allow_agent=bool(cfg["kluc"]),
                        timeout=30, banner_timeout=30, auth_timeout=30)
        except paramiko.BadHostKeyException as e:
            koniec(f"!!! Kľúč servera {cfg['host']} sa ZMENIL (teraz {odtlacok(e.key)}, očakávaný {odtlacok(e.expected_key)}).\n"
                   "Môže to byť výmena servera u hostingu, ale aj podvrhnutý server. Nič som neposlal.\n"
                   f"Over to u hostingu; ak je zmena v poriadku, vymaž riadok servera z {kh} (alebo ~/.ssh/known_hosts) a spusti s --prijmi-kluc SHA256:…")
        except paramiko.AuthenticationException:
            koniec("Server odmietol prihlásenie – skontroluj FTP_USER a FTP_PASSWORD (alebo SFTP_KEY) v .env.")
        except (paramiko.SSHException, OSError, EOFError) as e:
            koniec(f"SFTP spojenie so serverom {cfg['host']}:{cfg['port']} zlyhalo: {e}")
        self.ssh = ssh
        self.sftp = ssh.open_sftp()
        if cfg["dir"]:
            try:
                self.sftp.chdir(cfg["dir"])
            except OSError as e:
                koniec(f"Priečinok FTP_DIR na serveri neexistuje alebo doň nie je prístup: {e}")
        return self.sftp.normalize(".")

    def mkdir(self, cesta):
        try:
            self.sftp.stat(cesta)
            return
        except FileNotFoundError:
            pass
        try:
            self.sftp.mkdir(cesta)
        except PermissionError as e:
            raise Trvala(f"nemám právo vytvoriť priečinok {cesta}: {e}")
        except OSError:
            try:                                 # mohol ho medzitým vytvoriť niekto iný
                self.sftp.stat(cesta)
            except FileNotFoundError:
                raise Trvala(f"priečinok {cesta} sa nedá vytvoriť")

    def nahraj(self, miestny, ciel):
        docasny = ciel + DOCASNA
        try:
            self.sftp.put(miestny, docasny)       # put overí aj veľkosť nahratého súboru
            try:
                self.sftp.posix_rename(docasny, ciel)   # prepíše cieľ naraz (rozšírenie OpenSSH)
            except OSError:
                try:
                    self.sftp.remove(ciel)
                except FileNotFoundError:
                    pass
                self.sftp.rename(docasny, ciel)
        except (PermissionError, FileNotFoundError) as e:
            raise Trvala(str(e))

    def zmaz(self, cesta):
        try:
            self.sftp.remove(cesta)
        except FileNotFoundError:
            pass
        except PermissionError as e:
            raise Trvala(str(e))

    def zavri(self):
        for x in (self.sftp, self.ssh):
            try:
                if x:
                    x.close()
            except Exception:
                pass


# ---------- kontrola ochrany ----------

def stiahni(url):
    req = urllib.request.Request(url, headers={"User-Agent": "rodokmen-kontrola-ochrany"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(300000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(300000).decode("utf-8", "replace")


def over_ochranu(url, subory):
    url = url.rstrip("/")
    if url.startswith("http://"):
        print("POZOR: web má adresu http:// – prihlasovacia stránka funguje len cez https:// (zapni certifikát v hostingu).")
    obrazok = next((r for r in sorted(subory) if r.lower().endswith((".jpg", ".png"))), None)
    skusky = [("úvodná stránka", url + "/")] + ([("obrázok", url + "/" + obrazok)] if obrazok else [])
    verejne = []
    for popis, adresa in skusky:
        try:
            kod, telo = stiahni(adresa)
        except (urllib.error.URLError, OSError) as e:
            print(f"!!! Kontrola ochrany sa nepodarila ({popis}: {e}) – web je nahratý, ale NEVIEM, či ho chráni rodinná "
                  f"otázka.\nOtvor {url} v anonymnom okne prehliadača – musí sa ukázať rodinná otázka.")
            sys.exit(3)
        if kod == 401 and BRANA.search(telo):
            print(f"OK: {popis} bez prihlásenia vracia rodinnú otázku (401).")
        elif BRANA.search(telo):
            print(f"OK (takmer): {popis} ukazuje rodinnú otázku, ale so stavom {kod} namiesto 401.")
        else:
            verejne.append(f"{popis} (stav {kod})")
    if verejne:
        print("\n!!! POZOR: web je VEREJNÝ – bez prihlásenia sa dá otvoriť: " + ", ".join(verejne) + ".\n"
              "Server zrejme nepoužíva .htaccess (chýba mod_rewrite alebo povolenie AllowOverride).\n"
              "Kým to hosting nevyrieši, zmaž web zo servera (FTP/SFTP klientom) a ozvi sa mi.")
        sys.exit(2)


def over_branu(url):
    """Pred nahratím zvyšku webu: vracia server na adrese, ktorá na webe nie je, rodinnú otázku? (True / text chyby)"""
    adresa = url.rstrip("/") + "/rodokmen-skuska-ochrany.jpg"
    try:
        kod, telo = stiahni(adresa)
    except (urllib.error.URLError, OSError) as e:
        return f"adresa {adresa} neodpovedá ({e})"
    return True if BRANA.search(telo) else f"{adresa} bez prihlásenia nevracia rodinnú otázku (stav {kod})"


PREPINACE = {"--skusobne", "--vsetko", "--nemazat", "--bez-overenia"}
S_HODNOTOU = {"--url", "--env", "--dist", "--prijmi-kluc"}


def over_argumenty(argv):
    """Neznámy prepínač = stop: preklep (alebo --help) nesmie spustiť ostré nahratie webu."""
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in S_HODNOTOU:
            i += 1
        elif a not in PREPINACE:
            koniec(f"Neznámy prepínač „{a}“ – nič som nenahral. Prepínače: {', '.join(sorted(PREPINACE | S_HODNOTOU))}; "
                   "nápoveda: --help", 2)
        i += 1


# ---------- hlavný beh ----------

def main():
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
        print(__doc__.strip())
        return
    over_argumenty(sys.argv[1:])
    skusobne = "--skusobne" in sys.argv
    vsetko = "--vsetko" in sys.argv
    nemazat = "--nemazat" in sys.argv
    dist = os.path.abspath(argument("--dist") or os.path.join(ROOT, "web", "dist"))
    stav_cesta = os.path.join(os.path.dirname(dist), ".ftp_stav.json")
    known_hosts = os.path.join(os.path.dirname(dist), ".sftp_known_hosts")
    prijmi = potvrdeny_odtlacok()
    env_cesta = argument("--env") or os.path.join(ROOT, ".env")

    if skusobne:
        cfg = None
    else:
        cfg = nastavenia(nacitaj_env(env_cesta))
        if cfg["protokol"] == "sftp":
            zabezpec_paramiko()             # ak treba, prepne sa do .venv-nasadenie a začne znova

    otvoreny = kontrola_pred(dist)
    overovat = not skusobne and not otvoreny and "--bez-overenia" not in sys.argv
    if overovat and not cfg["url"]:
        koniec("CHYBA: chýba adresa webu – bez nej neviem overiť, že web na serveri chráni rodinná otázka "
               "(server bez .htaccess by ho ukázal komukoľvek). Nič som nenahral.\n"
               "Doplň do .env riadok WEB_URL=https://… (alebo --url ADRESA). Len keď web ešte adresu nemá: "
               "--bez-overenia a potom ho over v anonymnom okne prehliadača.", 2)
    lokalne = lokalne_subory(dist)
    stav, stav_server = nacitaj_stav(stav_cesta)
    if vsetko:
        stav = {}
    spoj = zaklad = server = None
    if not skusobne:   # najprv spojenie: záznam o nahratí platí len pre ten istý server a priečinok
        if cfg["protokol"] == "sftp":
            spoj = SftpSpojenie(cfg, known_hosts, prijmi)
        else:
            spoj = FtpSpojenie(cfg)
        zaklad = spoj.pripoj()
        print(f"Pripojené ({spoj.popis()}), priečinok na serveri: {zaklad}")
        server = f"{cfg['protokol']}://{cfg['host']}:{cfg['port']}{zaklad}"
        if stav and stav_server != server:
            print("POZOR: posledné nahratie išlo inam (iný server alebo priečinok) – jeho záznam tu neplatí: nahrám celý "
                  "web vrátane rodinnej otázky a na serveri nič nemažem.")
            stav = {}
    nahrat = [r for r in lokalne if stav.get(r, {}).get("sha256") != lokalne[r]["sha256"]]
    nahrat.sort(key=lambda r: (r not in PRVE, PRVE.index(r) if r in PRVE else 0, r))
    zmazat = [] if nemazat else sorted(r for r in stav if r not in lokalne)
    objem = sum(lokalne[r]["velkost"] for r in nahrat)

    print(f"Web: {len(lokalne)} {tvar(len(lokalne), 'súbor', 'súbory', 'súborov')} ({mb(sum(v['velkost'] for v in lokalne.values()))}). "
          f"Nahrať: {len(nahrat)} ({mb(objem)}), zmazať zo servera: {len(zmazat)}.")
    if not stav and not vsetko:
        print("Prvé nahratie (bez záznamu o predchádzajúcom) – nahrám všetko; súbory na serveri, "
              "ktoré nie sú vo webe, nechám tak.")
    if skusobne:
        for r in nahrat[:15]:
            print("  nahrať:", r)
        if len(nahrat) > 15:
            print(f"  … a {tvar(len(nahrat) - 15, 'ďalší', 'ďalšie', 'ďalších')} {len(nahrat) - 15}")
        for r in zmazat[:15]:
            print("  zmazať:", r)
        if len(zmazat) > 15:
            print(f"  … a {tvar(len(zmazat) - 15, 'ďalší', 'ďalšie', 'ďalších')} {len(zmazat) - 15}")
        print("Skúšobný beh – nič som nenahral ani nezmazal.")
        return
    if not nahrat and not zmazat:
        spoj.zavri()
        print("Na serveri je aktuálny web – nie je čo nahrať.")
        if overovat:
            over_ochranu(cfg["url"], lokalne)
        return
    hotove_priecinky = set()
    hotovo_bajtov = 0
    t0 = time.time()

    def s_opakovanim(akcia, rel):
        nonlocal zaklad
        for pokus in range(1, 5):
            try:
                return akcia(rel)
            except Trvala as e:
                uloz_stav(stav_cesta, stav, server)
                koniec(f"Server odmietol {rel}: {e}")
            except spoj.PRECHODNE as e:
                if pokus == 4:
                    uloz_stav(stav_cesta, stav, server)
                    koniec(f"Spojenie opakovane zlyhalo ({e}). Hotové je uložené – spusti znova, pokračuje sa od {rel}.")
                print(f"  výpadok spojenia ({str(e)[:60]}) – pripájam sa znova ({pokus}/3)…")
                spoj.zavri()
                time.sleep(5 * pokus)
                zaklad = spoj.pripoj()
                hotove_priecinky.clear()

    def priecinky_pre(rel):
        cesta = ""
        for cast in posixpath.dirname(rel).split("/") if posixpath.dirname(rel) else []:
            cesta = f"{cesta}/{cast}" if cesta else cast
            if cesta not in hotove_priecinky:
                spoj.mkdir(posixpath.join(zaklad, cesta))
                hotove_priecinky.add(cesta)

    def nahraj_jeden(rel):
        priecinky_pre(rel)
        spoj.nahraj(os.path.join(dist, *rel.split("/")), posixpath.join(zaklad, rel))

    brana_overena = not overovat
    for i, rel in enumerate(nahrat, 1):
        if not brana_overena and rel not in PRVE:
            # .htaccess a prihlaseni.html sú na serveri (teraz alebo z minula): skôr než pôjde von čokoľvek ďalšie,
            # musí server na cudziu adresu odpovedať rodinnou otázkou – inak .htaccess nepoužíva a web by bol verejný
            vysledok = over_branu(cfg["url"])
            if vysledok is not True:
                uloz_stav(stav_cesta, stav, server)
                spoj.zavri()
                koniec(f"\n!!! STOP: {vysledok}.\nServer zrejme nepoužíva .htaccess (chýba mod_rewrite alebo povolenie "
                       "AllowOverride), alebo WEB_URL neukazuje na priečinok, kam nahrávam. Zvyšok webu som NENAHRAL "
                       f"(na serveri je {i - 1} z {len(nahrat)} súborov tohto nahratia).\n"
                       "Over adresu WEB_URL a nastavenie hostingu; ak web ešte adresu nemá, --bez-overenia.", 2)
            print("OK: server vracia rodinnú otázku – nahrávam zvyšok webu.")
            brana_overena = True
        s_opakovanim(nahraj_jeden, rel)
        stav[rel] = lokalne[rel]
        hotovo_bajtov += lokalne[rel]["velkost"]
        if i % 50 == 0 or i == len(nahrat):
            uloz_stav(stav_cesta, stav, server)
            print(f"  nahrané {i}/{len(nahrat)} ({mb(hotovo_bajtov)} z {mb(objem)}, {time.time() - t0:.0f} s)")

    for rel in zmazat:
        s_opakovanim(lambda r: spoj.zmaz(posixpath.join(zaklad, r)), rel)
        stav.pop(rel, None)
    if zmazat:
        uloz_stav(stav_cesta, stav, server)
        print(f"  zmazané zo servera: {len(zmazat)}")
    spoj.zavri()
    print(f"Hotovo za {time.time() - t0:.0f} s.")

    if overovat:
        over_ochranu(cfg["url"], lokalne)
    elif not otvoreny:
        print("Ochranu webu som neoveril (--bez-overenia). Otvor web v anonymnom okne prehliadača: musí sa ukázať "
              "rodinná otázka.")


if __name__ == "__main__":
    import sys as _sys_utf8
    for _s in (_sys_utf8.stdout, _sys_utf8.stderr):   # UTF-8 výstup aj na Windows (konzola cp1252, -I ignoruje PYTHONUTF8)
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    main()
