"""Testy domů na mapě: čtení „Obec čp. N“ z údajů osob (tools/export_web.py) a výběr adresy z registru (tools/domy.py).

Z kořene repozitáře:
  python3 -I tests/mapa/test_domy.py
  (Windows: python -I -X utf8 tests/mapa/test_domy.py)
Nic nestahuje.
"""
import os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "skills", "rodokmen", "tools"))
import domy, export_web as ew  # noqa: E402

MISTA = {"Holice": dict(re="Holic", lat=50.0663, lon=15.9859), "Dolní Roveň": dict(re="Dolní Rov", lat=50.0293, lon=15.9677),
         "Ostřetín": dict(re="Ostřetín", lat=50.0447, lon=16.0303), "Praha": dict(re="Pra[hz]", lat=50.08, lon=14.43),
         "Lhota": dict(re="Lhot", lat=50, lon=15, hypoteza=True)}
vysledky = []


def ma(nazev, je, ceka):
    vysledky.append(je == ceka)
    print(("OK   " if je == ceka else "CHYBA"), nazev, "" if je == ceka else f"\n      je {je}, má být {ceka}")


def z_faktu(*fakty, k=2, y="1850–1900"):
    return sorted(d for d in ew.domy_osob({k: dict(n="X", y=y, f=list(fakty))}, MISTA))


ma("narození", z_faktu("* 14. 2. 1890 Holice čp. 112"), [("Holice", 112)])
ma("skloňovaná obec a dvě slova", z_faktu("sedlák v Dolní Rovni čp. 7"), [("Dolní Roveň", 7)])
ma("„č.“ a čárka", z_faktu("1921 bydlel v Holicích, č. 41"), [("Holice", 41)])
ma("dva domy v jednom údaji", z_faktu("z Holic čp. 5 do Ostřetína čp. 23"), [("Holice", 5), ("Ostřetín", 23)])
ma("dům nevěsty není jeho", z_faktu("× 1884 Holice, Barbora Malá z Ostřetína čp. 23"), [])
ma("dům neznámé obce nepatří předchozí", z_faktu("z Holic do Bělče čp. 9"), [])
ma("fara není bydliště", z_faktu("* 1850 Bělč (fara Holice, čp. 9)"), [])
ma("obec bez polohy nebo jen hypotéza", z_faktu("* 1850 Lhota čp. 9"), [])
ma("dům bez obce", z_faktu("1869 hospodář v čp. 16"), [])
ma("datum za č.", z_faktu("Holice, zápis č. 5. 3. 1850"), [])
ma("žijící se neukazuje", z_faktu("* 1980 Holice čp. 112", y="* 1980"), [])
ma("neznámé roky se neukazují", z_faktu("Holice čp. 112", y=""), [])
ma("dávno narozený bez úmrtí ano", z_faktu("* 1802 Holice čp. 112", y="* 1802"), [("Holice", 112)])


def a(adresa, lat, lon, ulice=1):
    return dict(adresa=adresa, lat=lat, lon=lon, ulice=ulice)


S = (50.0663, 15.9859)
HOLICE = [a("č.p. 112, 53401 Poběžovice u Holic", 50.0994, 16.0014, None), a("Komenského 112, 53401 Holice", 50.069055, 15.985163),
          a("Podhráz 112, 53401 Holice", 50.0734, 15.9709, None)]
ma("jen obec přesného názvu, ne její část s vlastními čísly", domy.vyber(HOLICE, "Holice", S)[0],
   dict(lat=50.069055, lon=15.985163, adresa="Komenského 112, 53401 Holice"))
ma("část obce", (domy.vyber(HOLICE, "Podhráz", S)[0] or {}).get("lon"), 15.9709)
ma("obec bez ulic", (domy.vyber([a("č.p. 7, 53371 Dolní Roveň", 50.03, 15.97, None)], "Dolní Roveň", (50.0293, 15.9677))[0] or {}).get("lat"), 50.03)
ma("nárožní dům má dvě adresy",
   (domy.vyber([a("A 5, 53401 Holice", 50.0660, 15.9860), a("B 5, 53401 Holice", 50.0661, 15.9861)], "Holice", S)[0] or {}) != {}, True)
ma("vícekrát v obci se nehádá",
   domy.vyber([a("A 5, Smíchov, 15000 Praha 5", 50.07, 14.41), a("B 5, Vinohrady, 12000 Praha 2", 50.075, 14.44)], "Praha", (50.08, 14.43))[0], None)
ma("pražská čtvrť",
   (domy.vyber([a("Koubkova 685/16, Vinohrady, 12000 Praha 2", 50.072, 14.433)], "Vinohrady (Praha)", (50.0755, 14.45))[0] or {}).get("lat"), 50.072)
ma("část obce s vlastními čísly se nehádá", domy.vyber([a("Staroholická 41, Staré Holice, 53401 Holice", 50.07, 15.98)], "Holice", S)[0], None)
ma("střed města před částí", (domy.vyber([a("Hanzlova 112, Staré Holice, 53401 Holice", 50.0664, 15.986)] + HOLICE, "Holice", S)[0] or {}).get("adresa"),
   "Komenského 112, 53401 Holice")
ma("Město v názvu části", (domy.vyber([a("Smetanovo náměstí 45, Litomyšl-Město, 57001 Litomyšl", 49.87, 16.31),
                                       a("Lidická 45, Záhradí, 57001 Litomyšl", 49.871, 16.312)], "Litomyšl", (49.8725, 16.3101))[0] or {}).get("lat"), 49.87)
ma("číslo evidenční se nepočítá", (domy.vyber([a("Rubešova 53, 53901 Hlinsko", 49.76, 15.90), a("Na Stráni č.ev. 53, 53901 Hlinsko", 49.77, 15.91)],
                                              "Hlinsko", (49.7626, 15.9073))[0] or {}).get("lat"), 49.76)
ma("není", domy.vyber([], "Holice", S), (None, "v registru není"))
print(f"\n{sum(vysledky)}/{len(vysledky)} v pořádku")
sys.exit(0 if all(vysledky) else 1)
