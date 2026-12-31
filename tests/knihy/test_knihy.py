"""Test společných pomůcek ke knihám (tools/knihy.py): zápis a slučování karty, hledání, odhad snímku z folií,
kontrola formátu a propojení s přehledem far (fary.py ukáže pomůcky u knihy).

Z kořene repozitáře:
  python3 -I tests/knihy/test_knihy.py skills/rodokmen
  (Windows: python -I -X utf8 …)
Společnou složku přesměruje do dočasné složky. Vymyšlené fary a knihy, nic nestahuje.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def check(nazev, ok, detail=""):
    VYSLEDKY.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok or not detail else f"\n    {detail}"))


tmp = tempfile.mkdtemp(prefix="knihy_")
SDILENE = os.path.join(tmp, "sdilene")
ENV = dict(os.environ, RODOKMEN_SDILENE=SDILENE)
SOUBOR = os.path.join(SDILENE, "knihy.json")


def nastroj(jmeno, *args):
    r = subprocess.run(PY + [os.path.join(SKILL, "tools", jmeno), *args], capture_output=True, text=True,
                       encoding="utf-8", env=ENV, cwd=tmp)
    return r.returncode, r.stdout + r.stderr


def soubor(nazev, obsah):
    p = os.path.join(tmp, nazev)
    with open(p, "w", encoding="utf-8") as f:
        f.write(json.dumps(obsah, ensure_ascii=False))
    return p


try:
    kod, out = nastroj("knihy.py", "hledej", "Stará Fara")
    check("prázdné pomůcky radí zápis", kod == 0 and "nalezeno knih: 0" in out and "knihy.py zapis" in out, out)

    p = soubor("a.json", {"archiv": "MZA Brno", "fara": "Stará Fara", "druh": "N", "roky": "1766–1784",
                          "kniha": "1234", "id": "5678", "snimky": 103, "rejstrik": "mza_5690",
                          "mapa": [[5, "1766"], [40, "1775"]], "folia": [[10, "5r"], [30, "15r"]],
                          "chybi": ["1770 leden–březen"], "pismo": "kurent", "razeni": "chronologicky",
                          "tipy": ["Horní Ves psaná jako Oberdorf"], "zdroj": "test", "overeno": "snímek"})
    kod, out = nastroj("knihy.py", "zapis", "mza_5678", p)
    check("zápis karty", kod == 0 and "zapsáno" in out and "sn. 40 1775" in out, out)

    p = soubor("b.json", {"mapa": [[80, "1782"], [40, "1776"]], "chybi": ["1770 leden–březen", "sn. 60 rozmazaný"],
                          "jazyk": "latina"})
    kod, out = nastroj("knihy.py", "zapis", "mza_5678", p)
    data = json.load(open(SOUBOR, encoding="utf-8"))["mza_5678"]
    check("sloučení: mapa podle snímku (nové vyhrává), seznamy bez dvojic, staré pole zůstane",
          data["mapa"] == [[5, "1766"], [40, "1776"], [80, "1782"]]
          and data["chybi"] == ["1770 leden–březen", "sn. 60 rozmazaný"]
          and data["jazyk"] == "latina" and data["pismo"] == "kurent", json.dumps(data, ensure_ascii=False))

    kod, out = nastroj("knihy.py", "zapis", "mza_5678", p)
    check("stejný zápis podruhé = beze změny", kod == 0 and "beze změny" in out, out)

    kod, out = nastroj("knihy.py", "hledej", "stara fara", "kurent")
    check("hledání bez diakritiky, víc slov", "mza_5678" in out and "nalezeno knih: 1" in out, out)

    kod, out = nastroj("knihy.py", "folio", "mza_5678", "10r")
    check("odhad snímku z uložených folií (5r=10, 15r=30 → 10r≈20)", kod == 0 and "snímek ≈ 20" in out, out)

    kod, out = nastroj("knihy.py", "zapis", "Spatny klic", p)
    check("špatný klíč odmítne", kod != 0 and "klíč má tvar" in out, out)

    p = soubor("c.json", {"archiv": "MZA Brno", "mapa": [["pět", "1766"]]})
    kod, out = nastroj("knihy.py", "zapis", "mza_9999", p)
    check("špatná mapa odmítne", kod != 0 and "mapa" in out, out)

    p = soubor("d.json", {"fara": "Bez Archivu"})
    kod, out = nastroj("knihy.py", "zapis", "mza_9998", p)
    check("karta bez archivu odmítne", kod != 0 and "archiv" in out, out)

    p = soubor("e.json", {"archiv": "MZA Brno", "fara": "Nová Fara", "neznamepole": 1})
    kod, out = nastroj("knihy.py", "zapis", "mza_9997", p)
    check("neznámé pole odmítne", kod != 0 and "neznámé pole" in out, out)

    p = soubor("f.json", {"archiv": "MZA Brno", "fara": "Nová Fara", "roky": "1800–1850"})
    kod, out = nastroj("knihy.py", "zapis", "mza_5678", p)
    kod, out = nastroj("knihy.py", "zapis", "mza_5678", p, "--nahrad")
    data = json.load(open(SOUBOR, encoding="utf-8"))["mza_5678"]
    check("--nahrad nahradí celou kartu", "mapa" not in data and data["fara"] == "Nová Fara", json.dumps(data))

    p = soubor("a2.json", {"archiv": "MZA Brno", "fara": "Stará Fara", "rejstrik": "v knize, sn. 98–103",
                           "mapa": [[5, "1766"]], "pismo": "kurent"})
    nastroj("knihy.py", "zapis", "mza_5678", p, "--nahrad")
    kod, out = nastroj("knihy.py", "kontrola")
    check("kontrola v pořádku", kod == 0 and "v pořádku, 1 knih" in out, out)

    obdobi = soubor("o.json", {"od": 1700, "do": 1784, "fara": "Stará Fara", "archiv": "MZA Brno",
                               "knihy": ["kn. 1234 N 1766–1784 (id 5678, 103 sn.)"], "overeno": "katalog"})
    nastroj("fary.py", "zapis", "Horní Ves", obdobi)
    kod, out = nastroj("fary.py", "hledej", "Horní Ves")
    check("fary.py ukáže u knihy pomůcky", "↳ pomůcky (mza_5678)" in out and "v knize, sn. 98–103" in out
          and "kurent" in out, out)

    p = soubor("hromadne.json", {"mza_7001": {"archiv": "MZA Brno", "fara": "Klášterní Fara", "pismo": "kurent"},
                                 "mza_7002": {"archiv": "MZA Brno", "snimky": "mnoho"},
                                 "mza_5678": {"tipy": ["oddíl úmrtí od sn. 90"]}})
    kod, out = nastroj("knihy.py", "prevezmi", p)
    data = json.load(open(SOUBOR, encoding="utf-8"))
    check("hromadné převzetí: dobré zapíše, vadné vypíše a přeskočí, stávající doplní",
          "zapsáno nebo doplněno karet: 2, vadných: 1" in out and "mza_7002" not in data
          and data["mza_5678"]["tipy"] == ["oddíl úmrtí od sn. 90"] and data["mza_5678"]["pismo"] == "kurent", out)

    with open(SOUBOR, "w", encoding="utf-8") as f:
        json.dump({"mza_1": {"archiv": "MZA", "snimky": "sto"}}, f)
    kod, out = nastroj("knihy.py", "kontrola")
    check("kontrola najde vadnou kartu", kod != 0 and "snimky" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"{sum(VYSLEDKY)}/{len(VYSLEDKY)} v pořádku")
sys.exit(0 if all(VYSLEDKY) else 1)
