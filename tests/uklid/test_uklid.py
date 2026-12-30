"""Test tools/uklid.py – záloha textů, úklid obrázků, převod PNG, archiv a mazání konverzací.

Z kořene repozitáře:
  python3 -I tests/uklid/test_uklid.py skills/rodokmen/tools
  (Windows: python -I -X utf8 …)
Postaví dočasný projekt i dočasnou složku Claude Code (CLAUDE_CONFIG_DIR). Nic nestahuje, na skutečné konverzace
nesahá; potřebuje git a ImageMagick.
"""
import base64, glob, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time

TOOLS = os.path.abspath(sys.argv[1])
MAGICK = shutil.which("magick") or next(iter(glob.glob(r"C:\Program Files\ImageMagick*\magick.exe")), None) or "convert"
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    VYSLEDKY.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


T = os.path.realpath(tempfile.mkdtemp(prefix="uklid_"))
P, C = os.path.join(T, "projekt"), os.path.join(T, "claude")
for d in ("tools", "data", "zdroje", "pracovni/pom_x", "pracovni/.cache_a", "pracovni/mza_1"):
    os.makedirs(os.path.join(P, d))
shutil.copy(os.path.join(TOOLS, "uklid.py"), os.path.join(P, "tools"))
STARE = time.time() - 10 * 86400


def pis(cesta, data, stare=True, koren=P):
    p = os.path.join(koren, cesta)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())
    if stare:
        os.utime(p, (STARE, STARE))
    return p


def spust(*a, **env):
    e = {**os.environ, "CLAUDE_CONFIG_DIR": C, "CLAUDE_CODE_SESSION_ID": "", **env}
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(P, "tools", "uklid.py"), *a],
                       capture_output=True, text=True, encoding="utf-8", env=e)
    return r.returncode, r.stdout + r.stderr


def git(*a):
    return subprocess.run(["git", "-C", P, *a], capture_output=True, text=True, encoding="utf-8").stdout


je = lambda c: os.path.exists(os.path.join(P, c))

# --- záloha
git("init", "-q"); git("config", "user.email", "t@example.com"); git("config", "user.name", "Test")
pis(".gitignore", "pracovni/\n*.tar.gz\n"); pis("data/zaznamy.json", '[{"klic": "a_krest"}]'); pis("zdroje/a_krest.jpg", b"x")
pis("data/research_log.md", "viz pracovni/pom_x/dulezity_snimek.jpg, detail_b, rok 15 a 16.jpg")
pis("pracovni/pom_x/vysledek č. 1 [x].md", "nález"); pis("pracovni/pom_x/obr.json", '{"d":"' + "A" * 5000 + '"}')
pis("pracovni/.cache_a/k.json", "{}"); pis("rozdelane.txt", "cizi prace")
git("add", ".gitignore", "data", "zdroje"); git("commit", "-qm", "start"); git("add", "rozdelane.txt")
k, o = spust("zaloha")
ma("záloha bez --proved nic nezapíše", k == 0 and "Jen výpis" in o and git("ls-files", "pracovni") == "", o)
k, o = spust("zaloha", "--proved")
ulozene = git("-c", "core.quotepath=off", "ls-files", "pracovni").split("\n")[:-1]
ma("uloží text i s mezerou a závorkou v názvu, obrázek v json a mezipaměť ne",
   ulozene == ["pracovni/pom_x/vysledek č. 1 [x].md"], f"{ulozene} {o}")
ma("připravené soubory jiné konverzace nepřibere", "rozdelane.txt" not in git("show", "--name-only", "HEAD"))
k, o = spust("zaloha", "--proved")
ma("podruhé není co ukládat", k == 0 and "už v historii" in o, o)

# --- obrázky a PNG
for c in ("pom_x/stary.jpg", "pom_x/dulezity_snimek.jpg", "pom_x/ne_stopa.jpg", "mza_1/mza_strana.jpg", "pom_x/15.jpg",
          "pom_x/16.jpg", "pom_x/detail_b.png"):
    pis("pracovni/" + c, b"\xff\xd8\xff")
pis("pracovni/pom_x/cerstvy.jpg", b"\xff\xd8\xff", stare=False)
k, o = spust("obrazky")
ma("obrázky bez --proved zůstanou", "Ke smazání: 2 " in o and je("pracovni/pom_x/stary.jpg"), o)
k, o = spust("obrazky", "--proved")
ma("smaže jen starý nejmenovaný obrázek", not je("pracovni/pom_x/stary.jpg") and not je("pracovni/pom_x/15.jpg") and all(
    je("pracovni/" + c) for c in ("pom_x/dulezity_snimek.jpg", "pom_x/ne_stopa.jpg", "mza_1/mza_strana.jpg", "pom_x/cerstvy.jpg",
                                        "pom_x/16.jpg", "pom_x/detail_b.png")), o)
velky = os.path.join(P, "pracovni", "mza_1", "velky.png")
subprocess.run([MAGICK, "-size", "600x500", "plasma:gray-white", velky], check=True); os.utime(velky, (STARE, STARE))
pis("pracovni/mza_1/vadny.png", b"\x89PNG\r\n\x1a\n" + b"x" * 300000)
k, o = spust("png", "--proved")
ma("PNG převede na JPG a vadný soubor nechá být", je("pracovni/mza_1/velky.jpg") and not je("pracovni/mza_1/velky.png")
   and je("pracovni/mza_1/vadny.png") and not glob.glob(os.path.join(P, "pracovni/mza_1/*.tmp*")), o)

# --- konverzace
K = os.path.join(C, "projects", re.sub(r"[^A-Za-z0-9]", "-", P))
S, Z = "11111111-aaaa", "22222222-bbbb"
snimek = base64.b64encode(b"\xff\xd8\xff" + os.urandom(6000)).decode()
moje = base64.b64encode(b"\xff\xd8\xff" + b"rodinna fotka" * 500).decode()
jiny = "Q" * 6000
radky = [
    {"type": "user", "timestamp": "2026-01-05T10:00:00Z", "message": {"content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": moje}}, {"type": "text", "text": "fotka"}]}},
    {"type": "user", "message": {"content": [{"type": "tool_result", "content": [
        {"type": "image", "source": {"data": snimek}}]}]}, "toolUseResult": {"file": {"base64": snimek}}},
    {"type": "assistant", "message": {"content": [{"type": "text", "text": "Nález: * 6. 8. 1703 " + jiny}]}}]
text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in radky) + "\n"
for s in (S, Z):
    pis(s + ".jsonl", text, koren=K)
pis(S + "/subagents/agent-1.jsonl", text, koren=K); pis(S + "/tool-results/a.txt", "dlouhý výstup", koren=K)
pis(S + "/tool-results/b.png", b"\x89PNG" + b"0" * 9000, koren=K)
k, o = spust("konverzace", S[:8], "--smazat", "--proved")
ma("bez archivu nemaže", k != 0 and os.path.exists(os.path.join(K, S + ".jsonl")), o)
k, o = spust("konverzace", S[:8], "--archiv")
A = os.path.join(P, "archiv_konverzaci", f"2026-01-05_{S[:8]}.tar.gz")
ma("archiv vznikne a ověří se", k == 0 and "Ověřeno" in o and os.path.exists(A), o)
with tarfile.open(A) as t:
    obsah = {m.name: t.extractfile(m).read() for m in t}
hlavni = obsah.get(S + ".jsonl", b"").decode()
ma("text zůstal celý, snímky ne", "6. 8. 1703" in hlavni and jiny in hlavni and snimek not in hlavni, hlavni[:300])
ma("archiv je platný json po řádcích", all(json.loads(r) for r in hlavni.splitlines()))
ma("obrázek vložený uživatelem je uložený", obsah.get(S + "/vlozene_uzivatelem/001.jpeg") == base64.b64decode(moje), list(obsah))
ma("výstupy nástrojů a pomocníci jsou v archivu", S + "/tool-results/a.txt" in obsah and S + "/subagents/agent-1.jsonl" in obsah
   and S + "/tool-results/b.png" not in obsah, list(obsah))
k, o = spust("konverzace", S[:8], "--smazat")
ma("smazání bez --proved jen vypíše", k == 0 and "Jen výpis" in o and os.path.exists(os.path.join(K, S + ".jsonl")), o)
k, o = spust("konverzace", S[:8], "--smazat", "--proved", CLAUDE_CODE_SESSION_ID=S)
ma("vlastní konverzaci nesmaže", k != 0 and os.path.exists(os.path.join(K, S + ".jsonl")), o)
pis("sessions/1.json", json.dumps({"pid": os.getpid(), "sessionId": S}), koren=C)
k, o = spust("konverzace", S[:8], "--smazat", "--proved")
ma("otevřenou konverzaci nesmaže", k != 0 and "otevřená" in o and os.path.exists(os.path.join(K, S + ".jsonl")), o)
os.remove(os.path.join(C, "sessions", "1.json"))
with open(os.path.join(K, S + ".jsonl"), "a") as f:
    f.write('{"type":"assistant"}\n')
k, o = spust("konverzace", S[:8], "--smazat", "--proved")
ma("čerstvě změněnou nesmaže", k != 0 and "24 hodin" in o, o)
os.utime(os.path.join(K, S + ".jsonl"), (STARE, STARE))
k, o = spust("konverzace", S[:8], "--smazat", "--proved")
ma("když archiv nesedí, nesmaže", k != 0 and "nesedí" in o and os.path.exists(os.path.join(K, S + ".jsonl")), o)
spust("konverzace", S[:8], "--archiv")
k, o = spust("konverzace", S[:8], "--smazat", "--proved")
ma("s platným archivem smaže jen ji", k == 0 and not os.path.exists(os.path.join(K, S + ".jsonl")) and not os.path.exists(os.path.join(K, S))
   and os.path.exists(os.path.join(K, Z + ".jsonl")) and os.path.exists(A), o)
k, o = spust("konverzace", "", "--smazat", "--proved")
ma("prázdné id odmítne", k != 0 and os.path.exists(os.path.join(K, Z + ".jsonl")), o)
k, o = spust("stav")
ma("stav projde", k == 0 and "Volno na disku" in o, o)

shutil.rmtree(T, ignore_errors=True)
print(f"\n{sum(VYSLEDKY)}/{len(VYSLEDKY)} v pořádku")
sys.exit(0 if all(VYSLEDKY) else 1)
