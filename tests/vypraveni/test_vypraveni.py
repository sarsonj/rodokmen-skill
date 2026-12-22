"""Test vyprávění u osob (tools/vypraveni.py): formát, kontrola čísel a jmen, žijící, aliasy SAME, přesná data, komu chybí.

Z kořene repozitáře:
  python3 -I tests/vypraveni/test_vypraveni.py skills/rodokmen/tools/vypraveni.py
"""
import importlib.util, os, sys

spec = importlib.util.spec_from_file_location("vypraveni", os.path.abspath(sys.argv[1]))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
V = []


def check(nazev, ok, detail=""):
    V.append(bool(ok))
    print(("OK   " if ok else "CHYBA ") + nazev + ("" if ok or not detail else f"\n    {detail}"))


P = {1: {"n": "Petr Nový", "y": "* 1980", "note": "Žijící – údaje jen základní."},
     4: {"n": "Jan Nový", "y": "1890–1944", "f": ["* 1. 2. 1890 Lhota", "× 1919 Lhota, Eva Malá"]},
     5: {"n": "Eva Malá", "y": "1895–1970", "f": ["* 1895 Lhota"]},
     8: {"n": "Josef Nový", "y": "1860–1920", "f": []}, 9: {"n": "otec neuveden", "f": []},
     12: {"n": "Josef Nový", "y": "1860–1920", "f": []}}
SAME = {12: 8}
DOBRY = "# Vyprávění\n<!-- ## 99 | Nikdo\npoznámka -->\n\n## 4 | Jan Nový\nJan se oženil v roce 1919.\n\nDruhý odstavec.\n\n## 12 | Josef Nový\nJosef byl kovář.\n"

sekce, chyby = v.nacti(DOBRY)
check("načte sekce a vynechá poznámku", [s[0] for s in sekce] == [4, 12] and not chyby, (sekce, chyby))
web, hlasky = v.pro_web(DOBRY, P, SAME)
check("na web jdou odstavce a alias SAME", web == {4: "Jan se oženil v roce 1919.\n\nDruhý odstavec.", 8: "Josef byl kovář."} and not hlasky, (web, hlasky))
err, warn = v.kontrola(P, SAME, DOBRY)
check("kontrola: chybí jen Eva (žijící, alias a neuvedený otec se nepočítají)", not err and len(warn) == 1 and "u 1 předků" in warn[0], (err, warn))
check("chybejici", v.chybejici(P, SAME, sekce) == [5], v.chybejici(P, SAME, sekce))

web, hlasky = v.pro_web("## 4 | Josef Nový\nText.\n\n## 77 | Nikdo\nText.\n\n## 1 | Petr Nový\nText.\n", P, SAME)
check("cizí jméno, neznámé číslo ani žijící na web nejdou", web == {} and len(hlasky) == 2, (web, hlasky))
err, warn = v.kontrola(P, SAME, "## 4 | Josef Nový\nA.\n## 77 | Nikdo\nB.\n## 5 | Eva Malá\nC.\n## 5 | Eva Malá\nD.\n## bez čísla\nE.\n")
check("kontrola: špatné jméno, číslo, dvojí zápis i nadpis jsou chyby", len(err) == 4, err)
err, warn = v.kontrola(P, SAME, "## 4 | Jan Nový\nNarodil se 1. 2. 1890, zemřel 3. března a v roce 1777 nežil.\n## 1 | Petr Nový\nX.\n")
text = "\n".join(warn)
check("kontrola: přesné datum, cizí rok a žijící jsou upozornění", not err and "1. 2." in text and "1777" in text and "žijící" in text, warn)
check("rok partnera nevadí", not any("1895" in w for w in v.kontrola(P, SAME, "## 4 | Jan Nový\nŽena se narodila v roce 1895.\n")[1]))

print()
print("Všechno prošlo." if all(V) else f"{V.count(False)} z {len(V)} neprošlo.")
sys.exit(0 if all(V) else 1)
