#!/usr/bin/env python3
"""Pravidlá v návodoch si neprotirečia (audit 008, N8–N10) a príkazy nočného behu robia, čo návod sľubuje.

Spustenie z koreňa repozitára: python3 -I tests/navody/test_pravidla.py skills/ck-pedigree/tools
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(sys.argv[1]).resolve().parent
chyby = []


def over(podmienka, text):
    print(("OK    " if podmienka else "CHYBA ") + text)
    if not podmienka:
        chyby.append(text)


def citaj(cesta):
    return re.sub(r"\s+", " ", (SKILL / cesta).read_text(encoding="utf-8"))


skill, portaly, sukromie = citaj("SKILL.md"), citaj("reference/portaly.md"), citaj("reference/soukromi.md")

# N8 – nočný beh
over("krok 6 len návrh" in skill and "kroky 1–5 (zväzok" in skill, "N8: v noci kroky 1–5 zapisuj, krok 6 ako návrh")
over("**bez pýtania**" in skill and "nikdy `git push`" in skill, "N8: uloženie do gitu v behu bez pýtania, nikdy push")
m = re.search(r"git add -f (pracovni/otazky\.md) (pracovni/<beh>/priebeh\.md)", skill)
over(bool(m), "N8: návrhy a priebeh sa pridávajú s -f")
tmp = Path(tempfile.mkdtemp())
try:
    shutil.copy(SKILL / "template/.gitignore", tmp / ".gitignore")
    for f in ("pracovni/otazky.md", "pracovni/noc/priebeh.md", "pracovni/noc/snimka.jpg"):
        (tmp / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp / f).write_text("x")

    def git(*a):
        return subprocess.run(["git", *a], cwd=tmp, capture_output=True, text=True)
    git("init", "-q")
    over(git("add", "pracovni/otazky.md").returncode != 0, "N8: bez -f git návrhy odmietne (dôvod pravidla)")
    git("add", "-f", "pracovni/otazky.md", "pracovni/noc/priebeh.md")
    over(git("diff", "--cached", "--name-only").stdout.split() == ["pracovni/noc/priebeh.md", "pracovni/otazky.md"],
         "N8: s -f sa pridajú len návrhy a priebeh, snímka nie")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# N9 – pomocníci
over(skill.count("jediné miesto, kde je to určené):** | Ako sa pramene čítajú") == 1, "N9: tabuľka pomocníkov je v SKILL.md raz")
over("SKILL.md → Pomocníci. Pomocník s prehliadačom" in portaly, "N9: portaly.md na tabuľku odkazuje")
over("viac pomocníkov na rôznych portáloch" not in portaly and "na jeden archív najviac jeden (na MZA" not in portaly,
     "N9: portaly.md nemá vlastné počty")

# N10 – FamilySearch
over(portaly.count("FamilySearch je archív s vlastným tempom") == 1, "N10: tempo FamilySearch je v portaly.md raz")
over("pár za sekundu" not in portaly and "pár požiadaviek" not in sukromie, "N10: staré tempá sú preč")
over(not re.search(r"## Platené[^#]*FamilySearch\)", sukromie), "N10: FamilySearch nie je medzi platenými službami")

# N12 – AHMP len v prehliadači
over("ahmp_search" not in skill and "ahmp_scan" not in skill, "N12: SKILL.md nevedie nástroje AHMP")
over("do 30. 11. 2026 `ahmp" not in portaly and "Staré odkazy" in portaly, "N12: portaly.md – len prehliadač, čo so starými odkazmi")
over("digi.ahmp.cz/pragapublica/showZoomifySeparate" in portaly, "N12: tvar odkazu na snímku v novom katalógu")
over("aron|pf|ahmp" not in citaj("reference/matriky.md"), "N12: matriky.md neponúka mapu knihy z AHMP")
r = subprocess.run([sys.executable, "-I", str(SKILL / "tools/mapa_knihy.py"), "ahmp", "1", "1", "2"], capture_output=True, text=True)
over(r.returncode != 0 and "soubory" in r.stderr and "ahmp_scan" not in r.stderr, "N12: mapa_knihy.py ahmp → hneď hláška s náhradou")

# N13 – preklepy v prepínačoch a príkazoch sa neignorujú potichu
tmp = Path(tempfile.mkdtemp())
try:
    (tmp / "data").mkdir()
    (tmp / "tools").mkdir()
    for n in ("kontrola.py", "mista.py", "rozsah.py", "slusne.py"):
        shutil.copy(SKILL / "tools" / n, tmp / "tools" / n)

    def nastroj(*a):
        return subprocess.run([sys.executable, "-I", "-X", "utf8", *a], cwd=tmp, capture_output=True, text=True)
    r = nastroj("tools/kontrola.py", "--zijuc")
    over(r.returncode != 0 and "neznámy prepínač --zijuc" in r.stdout + r.stderr, "N13: kontrola.py --zijuc → chyba")
    r = nastroj("tools/mista.py", "pridat", "Holice")
    over(r.returncode != 0 and "neznámy príkaz" in r.stderr, "N13: mista.py pridat → chyba, nič nezapíše")
    over(not (tmp / "data" / "mista.json").exists(), "N13: mista.py pri chybe nič nezapíše")
    (tmp / "data" / "rozsahy.jsonl").write_text("")
    r = nastroj("tools/rozsah.py", "zostava", "sv1", "23", "10")
    over(r.returncode != 0 and "väčšie ako DO" in r.stderr and "NEPREČÍTANÉ" not in r.stdout, "D10: obrátený rozsah → chyba")
    r = nastroj("tools/rozsah.py", "zostava", "sv1", "a", "10", "--stlpec", "kmotri")
    over(r.returncode != 0 and "čísla snímok" in r.stderr and "Traceback" not in r.stderr, "D10: nečíselný rozsah → hláška")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
over("STAV.md` → Pravidlá" in skill, "N13: SKILL.md odkazuje na „Pravidlá“ ako šablóna")

# N14 – nič sa neposiela samo, čo odstrániť z poznámok
over("cesty v počítači" in skill and "nerob `git push`" in skill and "odošle ho používateľ" in skill, "N14: SKILL.md")
over("pull request odošle používateľ" in portaly, "N14: matriky-index – PR odošle používateľ")

print(f"{len(chyby)} chýb")
sys.exit(1 if chyby else 0)
