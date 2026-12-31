#!/usr/bin/env python3
"""Zkontroluje snímky uložené Snímkovačem: je uložená celá strana v plném rozlišení? Na síť nesahá, nic nemění.

  python3 -I tools/snimkovac_kontrola.py <soubor.jpg|.json|složka knihy> …
  python3 -I tools/snimkovac_kontrola.py --dnes     jen soubory uložené dnes
  python3 -I tools/snimkovac_kontrola.py --vse      celá složka Stažené/rodokmen-snimky

Stavy: PLNÉ (celá strana ve škále ≥ 0,75), ČÁSTEČNÉ (ostrá jen část, zbytek hrubší), NÁHLED (nikde plné rozlišení),
VADNÝ (skoro prázdný soubor nebo chybí obrázek), BEZ ÚDAJE (starý nebo jinak uložený snímek bez pokrytí).
Kód ukončení 1, když něco není PLNÉ. Snímek slepený ze dvou stran nástroj nepozná – obrázek vždy zkontroluj očima.
"""
import glob, json, os, sys, time

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from snimky_import import VYCHOZI  # noqa: E402

VADNY_BAJTU = 20000   # šedý nebo bílý snímek má kolem 6 kB, skutečná strana stovky kB


def stav(cesta_json):
    """(stav, podrobnost) jednoho snímku; None = není to snímek (statistika, analýza, výřez)."""
    try:
        with open(cesta_json, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        return "VADNÝ", f"json nejde přečíst: {e}"
    if not isinstance(d, dict) or "matrikaId" not in d or d.get("vyrez"):
        return None
    jpg = cesta_json[:-5] + ".jpg"
    if not os.path.exists(jpg):
        return "VADNÝ", "chybí obrázek"
    if os.path.getsize(jpg) < VADNY_BAJTU:
        return "VADNÝ", f"obrázek má jen {os.path.getsize(jpg)} bajtů (šedý nebo bílý?)"
    p = d.get("pokryti")
    if not isinstance(p, dict):
        return "BEZ ÚDAJE", "bez údaje o pokrytí"
    procent = p.get("plne_procent", p.get("zapis_procent")) or 0
    plne = d["plne"] if "plne" in d else procent >= 98   # soubory do 0.20.3 příznak nemají
    popis = f"{procent} % strany v plném rozlišení, {d.get('sirka')}×{d.get('vyska')}, nejlepší kousek {d.get('skala')}"
    return ("PLNÉ" if plne else "ČÁSTEČNÉ" if procent else "NÁHLED"), popis


def main(arg):
    dnes, vse = "--dnes" in arg, "--vse" in arg
    cesty = [a for a in arg if not a.startswith("--")]
    if not (dnes or vse or cesty):
        print(__doc__)
        return 2
    soubory = []
    for c in cesty or [VYCHOZI]:
        if os.path.isdir(c):
            soubory += glob.glob(os.path.join(glob.escape(c), "**", "*.json"), recursive=True)
        else:
            j = os.path.splitext(c)[0] + ".json"
            if not os.path.exists(j):
                print(f"VADNÝ     {c}: chybí .json")
                return 1
            soubory.append(j)
    if dnes:
        den = time.strftime("%Y-%m-%d")
        soubory = [s for s in soubory if time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(s))) == den]
    pocty = {}
    for s in sorted(soubory):
        v = stav(s)
        if v:
            pocty[v[0]] = pocty.get(v[0], 0) + 1
            print(f"{v[0]:9} {os.path.basename(os.path.dirname(s))}/{os.path.basename(s)[:-5]}: {v[1]}")
    print("Celkem:", ", ".join(f"{k} {n}" for k, n in sorted(pocty.items())) or "žádné snímky")
    return 0 if set(pocty) <= {"PLNÉ"} else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
