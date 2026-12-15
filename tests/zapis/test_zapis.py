"""Test doplnkov tools/zapis.py (ck-pedigree): --davka, farnosti, smaz, smaz zapis, dennik-oprava.

Z koreňa repozitára:
  python3 -I tests/zapis/test_zapis.py skills/ck-pedigree/tools
  (Windows: python -I -X utf8 …)
Každý prípad si postaví dočasný projekt s vymyslenými dátami, skopíruje doň zapis.py a spustí ho. Nič nesťahuje.
"""
import json, os, shutil, subprocess, sys, tempfile

TOOLS = os.path.abspath(sys.argv[1])
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {str(detail)[-1200:]}"))


ZAZ = [dict(klic=f"z{i}", druh="N", datum=str(1800 + i), nazev=f"Křest {i}", svazek="sv1") for i in range(1, 5)]


def projekt():
    tmp = tempfile.mkdtemp(prefix="zapis_")
    os.makedirs(os.path.join(tmp, "data"))
    os.makedirs(os.path.join(tmp, "tools"))
    shutil.copy(os.path.join(TOOLS, "zapis.py"), os.path.join(tmp, "tools"))
    d = lambda n: os.path.join(tmp, "data", n)
    json.dump(ZAZ, open(d("zaznamy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({f"z{i}": {"orig": "x", "cs": "y"} for i in range(1, 5)}, open(d("prepisy.json"), "w", encoding="utf-8"), indent=1)
    json.dump({"z2": {"boxes": [[0, 0, 1, 1]], "status": "ok"}}, open(d("zvyrazneni.json"), "w", encoding="utf-8"), indent=1)
    json.dump({"sv1": {"archiv": "A"}, "sv2": {"archiv": "B"}}, open(d("svazky.json"), "w", encoding="utf-8"), indent=1)
    open(d("osoby.py"), "w", encoding="utf-8").write(
        "P = {1: dict(n='Jan Novák', st='doc', r=['z1'])}\nSIDE = [dict(k=1, n='Anna Nováková', t='sestra', r=['z3'])]\n")
    open(d("research_log.md"), "w", encoding="utf-8").write(
        "# Deník\n\n| # | datum | zdroj | rozsah | hledáno | výsledek | citace |\n|---|---|---|---|---|---|---|\n"
        "| 1 | 2026-01-01 | ARON | sn. 1–9 | krst Jána | nenájdené | – |\n"
        "| 2 | 2026-01-02 | ARON | sn. 10–20 | krst Jána | nájdené sn. 12 | – |\n")
    return tmp


def spust(tmp, *args):
    r = subprocess.run(PY + ["tools/zapis.py", *args], cwd=tmp, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def citaj(tmp, n):
    return open(os.path.join(tmp, "data", n), encoding="utf-8").read()


def vstup(tmp, obj):
    p = os.path.join(tmp, "vstup.json")
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return p


tmp = projekt()
try:
    # --davka
    kod, out = spust(tmp, "zaznamy", "--davka", vstup(tmp, [dict(klic="z5", druh="O", datum="1830", nazev="Sňatek"),
                                                            dict(klic="z6", druh="Z", datum="1840", nazev="Úmrtí")]))
    data = json.loads(citaj(tmp, "zaznamy.json"))
    ma("--davka zaznamy: dve položky naraz", kod == 0 and [z["klic"] for z in data][-2:] == ["z5", "z6"]
   and "data/zaznamy.json: pridané „z6“" in out, out)
    kod, out = spust(tmp, "prepisy", "--davka", vstup(tmp, {"z5": {"orig": "a", "cs": "b"}, "z1": {"cs": "nové"}}), "--sloucit")
    pr = json.loads(citaj(tmp, "prepisy.json"))
    ma("--davka prepisy (slovník) s --sloucit", kod == 0 and pr["z5"]["cs"] == "b" and pr["z1"] == {"orig": "x", "cs": "nové"}, out)
    pred = citaj(tmp, "zaznamy.json")
    kod, out = spust(tmp, "zaznamy", "--davka", vstup(tmp, [dict(klic="z7", druh="N", datum="1", nazev="x"),
                                                            dict(klic="z1", druh="N")]))   # z1 by stratil polia
    ma("--davka s chybnou položkou → nezapíše nič", kod != 0 and citaj(tmp, "zaznamy.json") == pred
       and "Položka 2" in out and "Nič som nezapísal" in out, out)

    # existujúci kľúč s iným obsahom (dvaja menovci v jednom roku) sa potichu neprepíše
    pred = citaj(tmp, "zaznamy.json")
    iny = dict(ZAZ[0], nazev="Křest jiného Jana")
    kod, out = spust(tmp, "zaznamy", "z1", vstup(tmp, iny))
    ma("rovnaký kľúč, iný obsah → nič nezmení a ukáže rozdiel", kod != 0 and citaj(tmp, "zaznamy.json") == pred
       and "nazev" in out and "Křest 1" in out and "Křest jiného Jana" in out and "iný kľúč" in out, out)
    kod, out = spust(tmp, "zaznamy", "--davka", vstup(tmp, [dict(klic="z8", druh="N", datum="1", nazev="x"), iny]))
    ma("--davka: to isté, nezapíše ani novú položku", kod != 0 and citaj(tmp, "zaznamy.json") == pred and "Položka 2" in out, out)
    kod, out = spust(tmp, "zaznamy", "--davka", vstup(tmp, [dict(klic="z8", nazev="x"), dict(klic="z8", nazev="y")]))
    ma("--davka: ten istý nový kľúč dvakrát s iným obsahom", kod != 0 and citaj(tmp, "zaznamy.json") == pred, out)
    kod, out = spust(tmp, "zaznamy", "z1", vstup(tmp, ZAZ[0]))
    ma("rovnaký obsah → bez zmeny", kod == 0 and "bez zmeny" in out and citaj(tmp, "zaznamy.json") == pred, out)
    kod, out = spust(tmp, "zaznamy", "z1", vstup(tmp, dict(ZAZ[0], strana="5")))
    ma("len nové pole navyše → doplní aj bez prepínača", kod == 0 and json.loads(citaj(tmp, "zaznamy.json"))[0].get("strana") == "5", out)
    kod, out = spust(tmp, "zaznamy", "z1", vstup(tmp, iny), "--prepsat")
    ma("--prepsat nahradí celú položku", kod == 0 and json.loads(citaj(tmp, "zaznamy.json"))[0] == iny, out)
    kod, out = spust(tmp, "zaznamy", "z1", vstup(tmp, {"nazev": "Křest 1"}), "--sloucit")
    ma("--sloucit zmení len uvedené pole", kod == 0 and json.loads(citaj(tmp, "zaznamy.json"))[0] == ZAZ[0], out)

    # farnosti: obec + obdobie
    for ob in ("do 1784", "1785–1900"):
        kod, out = spust(tmp, "farnosti", "Holice", vstup(tmp, {"obdobie": ob, "fara": "Holice", "zdroj": "x", "overene": False}))
    kod, out = spust(tmp, "farnosti", "Holice", vstup(tmp, {"obdobie": "do 1784", "overene": True}), "--sloucit")
    fa = json.loads(citaj(tmp, "farnosti.json"))
    ma("farnosti: obec v dvoch obdobiach = dve položky, --sloucit zmení správnu",
       len(fa) == 2 and fa[0]["overene"] is True and fa[0]["fara"] == "Holice" and fa[1]["overene"] is False, (out, fa))

    # audit 008, D12: bez obdobia pri dvoch položkách obce → odmietne, nič nezmení
    pred = citaj(tmp, "farnosti.json")
    kod, out = spust(tmp, "farnosti", "Holice", vstup(tmp, {"overene": False}), "--sloucit")
    ma("D12: farnosti bez obdobia, obec 2× → odmietne a vypíše obdobia", kod != 0 and "do 1784" in out
       and "1785–1900" in out and citaj(tmp, "farnosti.json") == pred, out)
    kod, out = spust(tmp, "smaz", "farnosti", "Holice")
    ma("D12: smaz farnosti bez obdobia, obec 2× → odmietne", kod != 0 and citaj(tmp, "farnosti.json") == pred, out)

    # smaz – odkazy
    pred = citaj(tmp, "zaznamy.json")
    kod, out = spust(tmp, "smaz", "zaznamy", "z1")
    ma("smaz: zápis citovaný osobou odmietne", kod != 0 and "osoba 1" in out and citaj(tmp, "zaznamy.json") == pred, out)
    kod, out = spust(tmp, "smaz", "zaznamy", "z3")
    ma("smaz: zápis citovaný bočným príbuzným odmietne", kod != 0 and "Anna Nováková" in out, out)
    kod, out = spust(tmp, "smaz", "svazky", "sv1")
    ma("smaz: zväzok použitý v zápisoch odmietne", kod != 0 and "zápis z2" in out, out)
    kod, out = spust(tmp, "smaz", "svazky", "sv2")
    ma("smaz: nepoužitý zväzok zmaže", kod == 0 and list(json.loads(citaj(tmp, "svazky.json"))) == ["sv1"]
   and "zmazané „sv2“ z: data/svazky.json" in out, out)

    # smaz – formát: zmení sa len tá položka
    for kl, nazov in (("z4", "stred"), ("z6", "posledná"), ("z2", "prvá po z1? (stred)")):
        pred = citaj(tmp, "zaznamy.json")
        kod, out = spust(tmp, "smaz", "zaznamy", kl, "--i-s-odkazy")
        po = citaj(tmp, "zaznamy.json")
        zvysok = [z for z in json.loads(pred) if z["klic"] != kl]
        ma(f"smaz {kl} ({nazov}): platný JSON, ostatné položky doslova", kod == 0 and json.loads(po) == zvysok
           and all(json.dumps(z, ensure_ascii=False, indent=1).replace("\n", "\n ") in po for z in zvysok), (out, po))
    kod, out = spust(tmp, "smaz", "zaznamy", "neni")
    ma("smaz: neexistujúci kľúč → chyba", kod != 0 and "nenašiel" in out, out)

    # smaz zapis – zo všetkých troch súborov naraz
    os.makedirs(os.path.join(tmp, "vyrezy"))
    open(os.path.join(tmp, "vyrezy", "z5.jpg"), "wb").write(b"x")
    json.dump({"z5": {"boxes": [], "status": "ok"}, "z2": {"boxes": [], "status": "ok"}},
              open(os.path.join(tmp, "data", "zvyrazneni.json"), "w", encoding="utf-8"), indent=1)
    kod, out = spust(tmp, "smaz", "zapis", "z5")
    ma("smaz zapis: zo zaznamy, prepisy aj zvyrazneni; pripomenie obrázok",
       kod == 0 and "z5" not in citaj(tmp, "zaznamy.json") and "z5" not in citaj(tmp, "prepisy.json")
       and "z5" not in citaj(tmp, "zvyrazneni.json") and "vyrezy/z5.jpg" in out, out)
    kod, out = spust(tmp, "smaz", "farnosti", "Holice|do 1784")
    fa = json.loads(citaj(tmp, "farnosti.json"))
    ma("smaz farnosti „obec|obdobie“", kod == 0 and len(fa) == 1 and fa[0]["obdobie"] == "1785–1900", (out, fa))
    kod, out = spust(tmp, "smaz", "farnosti", "Holice|1785–1900")
    ma("smaz poslednej položky → prázdny zoznam", kod == 0 and json.loads(citaj(tmp, "farnosti.json")) == [], out)

    # odkazy z prípadov a evidencie, neznámy kľúč prepisu
    os.makedirs(os.path.join(tmp, "data", "pripady"))
    json.dump({"id": "pr", "vyskyty": [{"zapis": "z3"}], "pracovne": [{"id": "w", "svazek": "sv9"}],
               "tvrdenia": [{"doklady": [{"zapis": "z1"}]}]},
              open(os.path.join(tmp, "data", "pripady", "pr.json"), "w", encoding="utf-8"))
    open(os.path.join(tmp, "data", "rozsahy.jsonl"), "w", encoding="utf-8").write('{"svazok": "sv8", "snimky": "1"}\n\n')
    open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8").write("P = {1: dict(n='Jan', r=None)}\nSIDE = []\n")
    spust(tmp, "svazky", "--davka", vstup(tmp, {"sv8": {"archiv": "A"}, "sv9": {"archiv": "B"}}))
    for co, kl, cak in (("zapis", "z3", "prípad pr"), ("zapis", "z1", "prípad pr"), ("svazky", "sv9", "prípad pr"),
                        ("svazky", "sv8", "evidencia")):
        pred = citaj(tmp, "zaznamy.json") + citaj(tmp, "svazky.json")
        kod, out = spust(tmp, "smaz", co, kl)
        ma(f"smaz {co} {kl}: odmietne ({cak})", kod != 0 and cak in out
           and citaj(tmp, "zaznamy.json") + citaj(tmp, "svazky.json") == pred, out)
    for n in ("prepisy", "zvyrazneni"):
        pred = citaj(tmp, n + ".json")
        kod, out = spust(tmp, n, "z_preklep", vstup(tmp, {"orig": "a", "cs": "b"}))
        ma(f"{n}: neznámy kľúč zápisu odmietne", kod != 0 and "preklep" in out and citaj(tmp, n + ".json") == pred, out)
    json.dump([{"img": "foto1"}], open(os.path.join(tmp, "data", "dokumenty.json"), "w", encoding="utf-8"))
    kod, out = spust(tmp, "zvyrazneni", "foto1", vstup(tmp, {"boxes": [[0, 0, 1, 1]], "status": "ok"}))
    ma("zvyrazneni: obrázok z dokumenty.json je v poriadku", kod == 0, out)

    # dennik-oprava
    pred = citaj(tmp, "research_log.md")
    kod, out = spust(tmp, "dennik-oprava", "2", "nájdené sn. 12", "nájdené sn. 13")
    po = citaj(tmp, "research_log.md")
    ma("dennik-oprava: zmení len text v riadku 2", kod == 0 and po == pred.replace("nájdené sn. 12", "nájdené sn. 13")
   and "riadok 2 opravený" in out, out)
    pred = citaj(tmp, "research_log.md")
    kod, out = spust(tmp, "dennik-oprava", "1", "–", "-")      # „–“ je v riadku 1 dvakrát
    ma("dennik-oprava: text v riadku viackrát → nič nezmení", kod != 0 and "2×" in out
       and citaj(tmp, "research_log.md") == pred, out)
    kod, out = spust(tmp, "dennik-oprava", "1", "nenájdené", "a | b")
    ma("dennik-oprava: „|“ v novom texte odmietne", kod != 0 and "rozbil by tabuľku" in out, out)
    kod, out = spust(tmp, "dennik-oprava", "9", "x", "y")
    ma("dennik-oprava: neexistujúci riadok", kod != 0 and "0×" in out, out)
    kod, out = spust(tmp, "dennik-oprava", "1", "sn. 1–9", "sn. 1–10")
    ma("dennik-oprava: dvakrát rovnaký text v súbore, ale v riadku raz → OK", kod == 0 and "| sn. 1–10 |" in citaj(tmp, "research_log.md"), out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# audit 008, D11: menovci v SIDE
tmp = projekt()
try:
    open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8").write(
        "P = {1: dict(n='Jan Novák', st='doc', r=['z1']), 2: dict(n='Josef Novák', r=[])}\n"
        "SIDE = [dict(k=1, n='Václav Novák', t='brat', r=[]),\n"
        "        dict(k=1, n='Václav Novák (1896–1916)', t='brat', r=[]),\n"
        "        dict(k=2, n='Anna Nováková', id='s_anna2', t='sestra', r=[]),\n"
        "        dict(k=1, n='Anna Nováková', t='sestra', r=[])]\n")
    osoby = lambda: open(os.path.join(tmp, "data", "osoby.py"), encoding="utf-8").read().splitlines()
    kod, out = spust(tmp, "odkaz", "Vaclav Novak", "z2")
    ma("D11: presná zhoda (bez diakritiky) má prednosť pred „(1896–1916)“", kod == 0 and "'z2'" in osoby()[1]
       and "'z2'" not in osoby()[2], out)
    kod, out = spust(tmp, "odkaz", "Anna", "z3")
    ma("D11: menovci → hláška s k a id, nič nezapíše", kod != 0 and "k=2, id=s_anna2" in out and "k=1]" in out
       and "z3" not in "".join(osoby()), out)
    kod, out = spust(tmp, "odkaz", "2:Anna", "z3")
    ma("D11: tvar „k:meno“ zacieli bočného príbuzného pri osobe 2", kod == 0 and "'z3'" in osoby()[3], out)
    kod, out = spust(tmp, "odkaz", "id:s_anna2", "z4")
    ma("D11: tvar „id:…“", kod == 0 and "'z4'" in osoby()[3] and "z4" not in osoby()[4], out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
