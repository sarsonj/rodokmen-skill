"""Složka společná všem projektům na počítači: přehledy far a knih (fary.py, knihy.py) a zapsané souhlasy (souhlas.py).

~/.rodokmen_sdilene, jinou nastaví proměnná RODOKMEN_SDILENE. Na rozdíl od mezipaměti v ~/.cache se nemá mazat.
"""
import os, sys, time

SLOZKA = os.environ.get("RODOKMEN_SDILENE") or os.path.join(os.path.expanduser("~"), ".rodokmen_sdilene")


def zaloz():
    """Založí složku a při prvním založení to oznámí, ať uživatel není překvapený."""
    try:
        os.makedirs(SLOZKA)
    except FileExistsError:
        return
    sys.stderr.write(
        f"Nová složka mimo projekt: {SLOZKA}\n"
        "Claude: řekni uživateli, že sem ukládáš, co zjistíš o farách a knihách, a jeho souhlasy s podmínkami portálů, aby se\n"
        "to v dalším rodokmenu nemuselo hledat znovu. Jména předků sem nepatří. Složku nemá mazat, ale může ji zálohovat.\n")


def prejmenuj(z, na):
    """os.replace; na Windows chvíli počká, když cílový soubor zrovna čte jiný proces."""
    for pokus in range(20):
        try:
            return os.replace(z, na)
        except PermissionError:
            if pokus == 19:
                raise
            time.sleep(0.1)
