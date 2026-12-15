"""Test čítania hlášok v tools/po_zmene.py: nové nástroje píšu po slovensky, staršie verzie v projekte po česky.

Z koreňa repozitára:
  python3 -I tests/kontrola/test_po_zmene.py skills/ck-pedigree/tools
  (Windows: python -I -X utf8 …)
Postaví dočasný projekt so skutočným po_zmene.py a náhradnými nástrojmi (kontrola.py, udalosti.py, trebon_rucne.py),
ktoré len vypíšu pripravené hlášky. Web sa nestavia (--bez-webu). Nič nesťahuje.
"""
import os, shutil, subprocess, sys, tempfile

TOOLS = os.path.abspath(sys.argv[1])
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


def nahradny(text, kod=0):
    """Zdroj náhradného nástroja, ktorý vypíše text a skončí kódom."""
    return f"import sys\nsys.stdout.write({text!r})\nsys.exit({kod})\n"


def po_zmene(kontrola, udalosti, trebon, pripad=None):
    tmp = tempfile.mkdtemp(prefix="po_zmene_")
    try:
        os.makedirs(os.path.join(tmp, "tools"))
        os.makedirs(os.path.join(tmp, "data"))
        shutil.copy(os.path.join(TOOLS, "po_zmene.py"), os.path.join(tmp, "tools"))
        open(os.path.join(tmp, "data", "historicke_udalosti.md"), "w", encoding="utf-8").write("# Udalosti\n")
        for meno, text in (("kontrola.py", kontrola), ("udalosti.py", udalosti), ("trebon_rucne.py", trebon)):
            open(os.path.join(tmp, "tools", meno), "w", encoding="utf-8").write(nahradny(text))
        if pripad is not None:
            os.makedirs(os.path.join(tmp, "data", "pripady"))
            open(os.path.join(tmp, "tools", "pripad.py"), "w", encoding="utf-8").write(nahradny(*pripad))
        r = subprocess.run(PY + ["tools/po_zmene.py", "--bez-webu"], cwd=tmp, capture_output=True, text=True,
                           encoding="utf-8")
        return r.returncode, r.stdout + r.stderr
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# Slovenské hlášky (nové nástroje)
kod, out = po_zmene(
    "1 osoba, 0 zápisov\nupozornenie: prvé\nupozornenie: chýba výrez pri 2 zápisoch:\nupozornenie:   · iné: 2: a, b\n",
    "UPOZORNENIE: možno tá istá udalosť dvakrát\nudalosti.py: 0 chýb, 1 upozornenie\n",
    "pracovni/trebon_stiahnut.html: čakajú 2 snímky, stiahnuté 1.\n")
ma("slovenské „upozornenie:“ z kontrola.py – 2 upozornenia (riadok „   ·“ sa neráta)",
   "kontrola.py: 0 chýb, 2 upozornenia" in out, out)
ma("slovenské „UPOZORNENIE“ z udalosti.py", "udalosti.py: 0 chýb, 1 upozornenie v historických udalostiach" in out, out)
ma("súhrn DigiArchivu s iným tvarom čísla („čakajú 2 snímky, stiahnuté 1“)",
   "stiahnutie DigiArchiv: stránka obnovená – čaká na stiahnutie: 2, stiahnuté: 1" in out, out)
ma("bez chýb → kód 0", kod == 0 and "NAŠLI SA CHYBY" not in out, out)

kod, out = po_zmene("", "", "", pripad=("CHYBA: rozbitý odkaz\n", 1))
ma("chyba v prípadoch → hlási a kód 1", kod == 1 and "pripad.py: 1 chyba" in out and "rozbitý odkaz" in out, out)

# České hlášky (staršia verzia nástrojov v projekte)
kod, out = po_zmene(
    "1 osob, 0 zápisů\nCHYBA: zlé číslo\nupozornění: první\nupozornění: chybí výřez u 2 zápisů:\nupozornění:   · jiné: 2\n"
    "upozornění: třetí\n",
    "UPOZORNĚNÍ: možná stejná událost\nUPOZORNĚNÍ: druhá\n",
    "pracovni/trebon_stiahnut.html: čeká 5 snímků, stažených 3.\n")
ma("české „upozornění:“ z kontrola.py – 3 upozornenia, 1 chyba", "kontrola.py: 1 chyba, 3 upozornenia" in out, out)
ma("české „UPOZORNĚNÍ“ z udalosti.py", "udalosti.py: 0 chýb, 2 upozornenia v historických udalostiach" in out, out)
ma("český súhrn DigiArchivu („čeká 5 snímků, stažených 3“)",
   "stiahnutie DigiArchiv: stránka obnovená – čaká na stiahnutie: 5, stiahnuté: 3" in out, out)
ma("CHYBA z kontrola.py → „NAŠLI SA CHYBY“", "NAŠLI SA CHYBY" in out, out)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
