"""Založenie a aktualizácia projektu (audit 008, P1–P4): cudzie hooky, .gitignore, ukážka, kontrola cieľa a prepínačov.

Z koreňa repozitára:  python3 -I tests/aktualizace/test_zalozenie.py skills/ck-pedigree   (Windows: python -I -X utf8 …)
Nič nesťahuje, pracuje len v dočasnom priečinku.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/ck-pedigree")
V = []


def ma(nazev, ok, detail=""):
    V.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {str(detail)[-1500:]}"))


def spust(*a, skill=SKILL):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(skill, "tools", "novy_projekt.py"), *a],
                       capture_output=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def cti(*c):
    return open(os.path.join(*c), encoding="utf-8").read()


def pis(text, *c):
    os.makedirs(os.path.dirname(os.path.join(*c)), exist_ok=True)
    open(os.path.join(*c), "w", encoding="utf-8", newline="\n").write(text)


def obsah(d):
    return sorted(os.path.relpath(os.path.join(k, m), d) for k, _, mm in os.walk(d) for m in mm)


tmp = os.path.realpath(tempfile.mkdtemp(prefix="zalozenie_"))
try:
    p = os.path.join(tmp, "projekt")
    kod, out = spust(p, "--hlidac")
    ma("nový projekt so strážcom", kod == 0 and "zapnutý" in out and "Doplnené do" not in out and "nezmenil som ho" not in out, out)

    # --- P1: cudzie hooky ostanú ---
    sj = (p, ".claude", "settings.json")
    nas = json.loads(cti(*sj))["hooks"]["PreToolUse"][0]["hooks"][0]
    cudzi = {"type": "command", "command": "./moje/kontrola.sh"}
    zmienka = {"type": "command", "command": "grep -q hlidac_site.py tools/zoznam.txt"}
    stary = {"type": "command", "command": "python3 -I tools/hlidac_site.py"}

    def nastav(pre):
        d = json.loads(cti(*sj))
        d["hooks"] = {"PreToolUse": pre, "Stop": [{"hooks": [cudzi]}]}
        pis(json.dumps(d), *sj)

    def hooky():
        return json.loads(cti(*sj)).get("hooks", {}).get("PreToolUse", [])
    nastav([{"matcher": "Bash", "hooks": [cudzi, stary]}, {"matcher": "Edit", "hooks": [zmienka]}])
    kod, out = spust(p)
    h = hooky()
    ma("P1: cudzí hook v tej istej položke ostane s vlastným matcherom", {"matcher": "Bash", "hooks": [cudzi]} in h, h)
    ma("P1: položka, ktorá strážcu len spomína, sa nezmení", {"matcher": "Edit", "hooks": [zmienka]} in h, h)
    ma("P1: starý tvar strážcu sa obnoví, je práve raz", sum(x["hooks"] == [nas] for x in h) == 1 and "zapnutý" in out
       and "python3 -I tools/hlidac_site.py" not in json.dumps(h), h)
    pred = cti(*sj)
    spust(p)
    ma("P1: ďalšia aktualizácia už nič nemení", cti(*sj) == pred, cti(*sj))
    kod, out = spust(p, "--bez-hlidace")
    ma("P1: --bez-hlidace odstráni len strážcu", hooky() == [{"matcher": "Bash", "hooks": [cudzi]}, {"matcher": "Edit", "hooks": [zmienka]}]
       and "vypnutý" in out and "Stop" in json.loads(cti(*sj))["hooks"], (out, hooky()))

    # --- P2: .gitignore, .gitattributes, CLAUDE.md ---
    shutil.rmtree(os.path.join(p, ".skill_sablona", "koren"))   # projekt zo staršej verzie skillu
    pis("/pracovni/*\n!/pracovni/otazky.md\nmoje_tajne/\nweb/dist\n", p, ".gitignore")
    pis("*.sh text eol=lf\n*.md -text\n", p, ".gitattributes")
    pis("# Moje pokyny\n", p, "CLAUDE.md")
    kod, out = spust(p)
    gi = cti(p, ".gitignore").splitlines()
    ma("P2: doplní .env, export/, web/wrangler.jsonc a vypíše ich", all(x in gi and "  " + x in out for x in
       (".env", "export/", "web/wrangler.jsonc")), out)
    ma("P2: vlastné riadky ostanú pod doplnenými", gi[-4:] == ["/pracovni/*", "!/pracovni/otazky.md", "moje_tajne/", "web/dist"], gi)
    ma("P2: rovnaký vzor v inom tvare nezdvojí (pracovni/, web/dist/)", "pracovni/" not in gi and "web/dist/" not in gi, gi)
    if shutil.which("git"):
        subprocess.run(["git", "init", "-q"], cwd=p)
        ign = lambda f: subprocess.run(["git", "check-ignore", "-q", f], cwd=p).returncode == 0
        ma("P2: git: .env a export ignoruje, výnimka používateľa platí", ign(".env") and ign("export/x.ged")
           and ign("pracovni/x.jpg") and not ign("pracovni/otazky.md"))
    ga = cti(p, ".gitattributes")
    ma("P2: .gitattributes – chýbajúce doplní, vlastné pravidlo pre *.md nechá", "*.py" in ga and ga.count("*.md") == 1, ga)
    ma("P2: CLAUDE.md nezmení, rozdiel ohlási", cti(p, "CLAUDE.md") == "# Moje pokyny\n" and "CLAUDE.md: šablóna je iná" in out, out)
    pis("\n".join(x for x in gi if x != "export/") + "\n", p, ".gitignore")
    kod, out = spust(p)
    ma("P2: zmazaný riadok sa nevráti, CLAUDE.md sa druhýkrát nehlási", "export/" not in cti(p, ".gitignore").splitlines()
       and "Doplnené do" not in out and "CLAUDE.md: šablóna" not in out, out)

    # --- P3: ukážka do projektu ---
    pred = obsah(p)
    kod, out = spust(p, "--ukazka")
    ma("P3: --ukazka na existujúci projekt odmietne, nič nepridá", kod != 0 and "vymyslenú rodinu" in out and obsah(p) == pred, out)
    u = os.path.join(tmp, "ukazka")
    kod, out = spust(u, "--ukazka")
    ma("P3: nová ukážka ide a dá sa aktualizovať", kod == 0 and os.path.isfile(os.path.join(u, "data", "pribeh.md"))
       and spust(u)[0] == 0, out)

    # --- P4: cieľ a prepínače ---
    for zle in (["--ukázka"], ["--hlidac", "--bez-hlidace"], ["druhy"], ["--vyreseno"]):
        n = os.path.join(tmp, "zly")
        kod, out = spust(n, *zle)
        ma(f"P4: {' '.join(zle)} → chyba, priečinok nevznikne", kod != 0 and "CHYBA" in out and not os.path.exists(n), out)
    c = os.path.join(tmp, "cudzi")
    pis('{"name": "cudzi"}\n', c, "web", "package.json")
    kod, out = spust(c)
    ma("P4: cudzí neprázdny priečinok odmietne", kod != 0 and "--do-existujuceho" in out
       and obsah(c) == [os.path.join("web", "package.json")], out)
    kod, out = spust(c, "--do-existujuceho")
    ma("P4: s --do-existujuceho založí", kod == 0 and os.path.isfile(os.path.join(c, "data", "STAV.md")), out)
    g = os.path.join(tmp, "s_dokumentmi")
    pis("x", g, "dokumenty", "rodny_list.txt")
    pis("x", g, ".git", "HEAD")
    ma("P4: priečinok len s dokumentmi a gitom ide bez prepínača", spust(g)[0] == 0)
    st = os.path.join(tmp, "stary")
    pis("P = {1: dict(n='A')}\nLINES = {}\nSIDE = []\nISSUES = []\n", st, "data", "osoby.py")
    pis("x", st, "nieco.txt")
    ma("P4: starý projekt bez .skill_verze sa aktualizuje", spust(st)[0] == 0)
    k = os.path.join(tmp, "repo", "skills", "ck-pedigree")
    shutil.copytree(SKILL, k, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
    pred = obsah(os.path.join(tmp, "repo"))
    for ciel, popis in ((k, "skill sám"), (os.path.join(k, "novy"), "v skille"), (os.path.join(tmp, "repo"), "nad skillom")):
        kod, out = spust(ciel, "--do-existujuceho", skill=k)
        ma(f"P4: cieľ {popis} → odmietne", kod != 0 and "priečinok skillu" in out and obsah(os.path.join(tmp, "repo")) == pred, out)
    kod, out = spust(k, "--do-existujuceho")
    ma("P4: iná kópia skillu → odmietne", kod != 0 and "kópia skillu" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(V)} z {len(V)} v poriadku")
sys.exit(0 if all(V) else 1)
