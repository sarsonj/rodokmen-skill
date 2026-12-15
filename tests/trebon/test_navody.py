#!/usr/bin/env python3
"""Návody o SOA Třeboň si neprotirečia: snímky sa neukladajú, zápis je bez výrezu, kým snímku nestiahne používateľ.

Spustenie z koreňa repozitára: python3 -I tests/trebon/test_navody.py skills/ck-pedigree/tools
"""
import re
import sys
from pathlib import Path

SKILL = Path(sys.argv[1]).resolve().parent
chyby = []


def over(podmienka, text):
    print(("OK    " if podmienka else "CHYBA ") + text)
    if not podmienka:
        chyby.append(text)


def citaj(cesta):
    return (SKILL / cesta).read_text(encoding="utf-8")


def oddiel(text, zaciatok, koniec):
    m = re.search(zaciatok + r".*?(?=" + koniec + r"|\Z)", text, re.S | re.M)
    return re.sub(r"\s+", " ", m.group(0)) if m else ""


trebon = oddiel(citaj("reference/portaly.md"), r"^## SOA Třeboň", r"^## (?!SOA Třeboň)")
over("Nič neukladaj" in trebon, "portaly.md: zákaz ukladania je v oddiele SOA Třeboň")
over(not re.search(r"pracovni/[^`]*\.png", trebon), "portaly.md: oddiel neposiela snímku okna do pracovni/*.png")

vyrezy = oddiel(citaj("reference/data.md"), r"^\*\*`tools/kontrola\.py`\*\*", r"^\*\*`tools/kontrola_plus")
over("SOA Třeboň" in vyrezy and "trebon_rucne.py" in vyrezy, "data.md: výrez zo SOA Třeboň cez trebon_rucne.py")
over(not re.search(r"SOA Třeboň[^;]*snímky obrazovky", vyrezy), "data.md: SOA Třeboň nie je pri snímke obrazovky")

krok = oddiel(citaj("SKILL.md"), r"^5\. \*\*Zapíš nález\*\*", r"^   1\. ")
over("SOA Třeboň" in krok and "trebon_rucne.py pridaj" in krok, "SKILL.md: krok 5 má výnimku pre SOA Třeboň")

for stav in ("template/data/STAV.md", "template/ukazka/STAV.md"):
    pravidlo = oddiel(citaj(stav), r"^5\. Ku každému", r"^6\. ")
    over("SOA Třeboň" in pravidlo and "trebon_rucne.py pridaj" in pravidlo, f"{stav}: pravidlo 5 má výnimku")

print(f"\n{len(chyby)} chýb")
sys.exit(1 if chyby else 0)
