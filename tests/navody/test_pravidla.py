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

print(f"{len(chyby)} chýb")
sys.exit(1 if chyby else 0)
