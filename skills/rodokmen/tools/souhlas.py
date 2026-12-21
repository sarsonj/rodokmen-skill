#!/usr/bin/env python3
"""Souhlas uživatele s podmínkami portálu s citlivými údaji (Arolsen Archives, databáze obětí holocaust.cz).

Tyto portály žádají při vstupu o potvrzení podmínek (osobní odpovědnost za nakládání s údaji o obětech). Nástroj prohlížeč
nemá, takže bez tohoto modulu by potvrzení přeskočil. Proto nástroj bez zapsaného souhlasu nic nestahuje a skončí s kódem 4.
Souhlasí vždy uživatel, ne Claude: `souhlas` příslušného nástroje vypíše znění, Claude ho uživateli ukáže celé a zeptá se.
Teprve po jeho výslovném „ano“ v chatu spustí `souhlas ano`, který souhlas zapíše. Bez té odpovědi ho spustit nesmí –
drží to pravidlo, ne kód (nástroj nepozná, kdo příkaz napsal).

Souhlas platí 30 dní na tomto počítači a jen pro dané znění podmínek (změní-li se, zeptá se znovu).
Stav: souhlas/<portál>.json ve sdílené složce (sdilena_slozka.py).
"""
import hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdilena_slozka

PLATNOST = 30 * 24 * 3600
KOD = 4


def _slozka():
    return os.path.join(sdilena_slozka.SLOZKA, "souhlas")


def _otisk(zneni):
    return hashlib.sha256(zneni.encode("utf-8")).hexdigest()[:16]


def ma_souhlas(klic, zneni):
    try:
        with open(os.path.join(_slozka(), klic + ".json"), encoding="utf-8") as fh:
            d = json.load(fh)
        return d.get("otisk") == _otisk(zneni) and -300 < time.time() - float(d.get("cas", 0)) < PLATNOST
    except (OSError, ValueError, TypeError):
        return False


def vyzaduj(klic, nazev, zneni, prikaz):
    """Skončí (kód 4), pokud souhlas není zapsaný. `prikaz` = jak ho získat (např. „tools/arolsen.py souhlas“)."""
    if ma_souhlas(klic, zneni):
        return
    sys.stderr.write(
        f"{nazev} žádá při vstupu o souhlas s podmínkami (citlivé údaje o obětech). Nástroj bez něj nic nestahuje.\n"
        f"Claude: spusť `python3 -I {prikaz}`, ukaž uživateli celé znění a zeptej se, jestli souhlasí.\n"
        f"Jen když sám výslovně odpoví „ano“, spusť `python3 -I {prikaz} ano`. Nikdy nesouhlas za něj.\n")
    sys.exit(KOD)


def prikaz_souhlas(argumenty, klic, nazev, zneni, url, prikaz):
    """`souhlas` vypíše znění a nic nezapíše; `souhlas ano` zapíše souhlas, který uživatel dal."""
    if not argumenty:
        print(f"{nazev} – podmínky vstupu:\n\n{zneni}\n\nPodmínky a pravidla: {url}\n\n"
              f"Souhlas zatím není zapsaný. Po výslovném „ano“ uživatele: python3 -I {prikaz} ano")
        return
    if argumenty != ["ano"]:
        sys.exit(f"Použití: {prikaz} (ukáže podmínky), {prikaz} ano (zapíše souhlas uživatele)")
    sdilena_slozka.zaloz()
    os.makedirs(_slozka(), exist_ok=True)
    cil = os.path.join(_slozka(), klic + ".json")
    tmp = cil + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"portal": nazev, "cas": time.time(), "datum": time.strftime("%Y-%m-%d"), "otisk": _otisk(zneni)}, fh)
    sdilena_slozka.prejmenuj(tmp, cil)
    print(f"Souhlas uživatele zapsán (platí 30 dní na tomto počítači): {cil}")
