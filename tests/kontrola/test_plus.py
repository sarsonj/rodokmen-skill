"""Test rozšírenej kontroly dát tools/kontrola_plus.py.

Z koreňa repozitára:
  python3 -I tests/kontrola/test_plus.py skills/ck-pedigree/tools
  (Windows: python -I -X utf8 …)
Každý prípad si postaví dočasný projekt (data/osoby.py, zaznamy.json) s vymyslenou rodinou, skopíruje doň
kontrola_plus.py a spustí ho. Nič nesťahuje, len štandardná knižnica.
"""
import json, os, shutil, subprocess, sys, tempfile

TOOLS = os.path.abspath(sys.argv[1])
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def kontrola(osoby_src, zaznamy=(), *args):
    tmp = tempfile.mkdtemp(prefix="kontrola_plus_")
    try:
        os.makedirs(os.path.join(tmp, "data"))
        os.makedirs(os.path.join(tmp, "tools"))
        open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8").write(osoby_src)
        json.dump([dict(klic=k, druh=d) for k, d in zaznamy],
                  open(os.path.join(tmp, "data", "zaznamy.json"), "w", encoding="utf-8"))
        shutil.copy(os.path.join(TOOLS, "kontrola_plus.py"), os.path.join(tmp, "tools"))
        r = subprocess.run(PY + ["tools/kontrola_plus.py", *args], cwd=tmp, capture_output=True, text=True,
                           encoding="utf-8")
        return r.returncode, r.stdout + r.stderr
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


def P(osoby):
    return "P = " + repr(osoby) + "\n"


ZAKLAD = {
    1: dict(n="Ja", y="1950–2020", st="doc", f=["* 1950"]),
    2: dict(n="Otec", y="1920–1990", st="doc", f=["* 1920", "† 1990"]),
    3: dict(n="Matka", y="1925–1995", st="doc", f=["* 1925", "† 1995"]),
}

# čisté dáta
kod, out = kontrola(P(ZAKLAD))
ma("čisté dáta: 0 chýb, 0 upozornení, kód 0", kod == 0 and "0 chýb, 0 upozornení" in out, out)

# 1. duplicitné číslo
src = P(ZAKLAD).replace("3: {", "2: {'n': 'Druhý otec', 'st': 'doc'}, 3: {", 1)
kod, out = kontrola(src)
ma("duplicitné číslo osoby → CHYBA a kód 1", kod == 1 and "osoba 2 je v data/osoby.py dvakrát" in out, out)
ma("súhrn so slovenským tvarom: 1 chyba", "kontrola_plus: 1 chyba, 0 upozornení" in out, out)

# 2. rodič na nesprávnom mieste / nesprávne pohlavie čísla
o = dict(ZAKLAD)
o[6] = dict(n="Dedo", y="1890–1960", st="doc", f=["* 1890"])
o[12] = dict(n="Pradedo", y="1860–1930", st="doc", f=["* 1860"])
o[2] = dict(ZAKLAD[2], f=["* 1920", "otec Karol Novák (12)"])
kod, out = kontrola(P(o))
ma("„otec … (12)“ pri osobe 2, ale 12 nie je jej rodič → upozornenie", "nie sú v strome rodič a dieťa" in out, out)
o[2] = dict(ZAKLAD[2], f=["* 1920", "matka Jozef (4)"])
o[4] = dict(n="Jozef", y="1890–1950", st="doc", f=["* 1890"])
kod, out = kontrola(P(o))
ma("„matka … (4)“ – párne číslo je otec → upozornenie", "párne číslo, teda je otec" in out, out)
o[8] = dict(n="Karol", y="1860–1930", st="doc", f=["* 1860"])
o[2] = dict(ZAKLAD[2], f=["* 1920", "otec Jozef (4)", "starý otec Karol (8)"])
kod, out = kontrola(P(o))
ma("„otec (4)“ a starý otec (8) sú v poriadku", "0 upozornení" in out, out)

# 3. veky a časové rozpory
o = dict(ZAKLAD)
o[3] = dict(n="Mladá matka", y="1940–1995", st="doc", f=["* 1940"])           # pri narodení 1 (1950) má 10 r.
kod, out = kontrola(P(o))
ma("matka mala pri narodení dieťaťa 10 r. → upozornenie", "mala len 10 r." in out, out)
o[3] = dict(n="Stará matka", y="1890–1995", st="doc", f=["* 1890"])
kod, out = kontrola(P(o))
ma("matka by mala 60 r. → upozornenie", "matka by mala pri narodení dieťaťa 1 60 r." in out, out)
o[3] = dict(ZAKLAD[3])
o[2] = dict(n="Otec", y="1920–1940", st="doc", f=["* 1920", "† 1940"])        # zomrel 10 r. pred narodením 1
kod, out = kontrola(P(o))
ma("otec zomrel pred narodením dieťaťa → upozornenie", "zomrel(a) 1940, ale dieťa 1 sa narodilo 1950" in out, out)
o[2] = dict(n="Otec", y="1920–1910", st="doc", f=["* 1920", "† 1910"])
kod, out = kontrola(P(o))
ma("úmrtie pred narodením → CHYBA", kod == 1 and "úmrtie 1910 pred narodením 1920" in out, out)
o[2] = dict(n="Otec", y="1920–2030", st="doc", f=["* 1920", "† 2030"])
kod, out = kontrola(P(o))
ma("vek pri úmrtí 110 r. → upozornenie", "vek pri úmrtí 110 r." in out, out)
o[3] = dict(n="Matka", y="asi 1937–1995", st="prob", f=["* asi 1937"])        # 13 r., ale „asi“ → tolerancia
o[2] = dict(ZAKLAD[2])
kod, out = kontrola(P(o))
ma("približný rok („asi“) má väčšiu toleranciu", "mala len" not in out, out)

# 4. zastarané „sobáš nenájdený“
o = dict(ZAKLAD)
o[2] = dict(ZAKLAD[2], f=["* 1920", "sňatek nenalezen"], r=["o_1948"])
o[3] = dict(ZAKLAD[3], r=["o_1948"])
kod, out = kontrola(P(o), [("o_1948", "O")])
ma("„sňatek nenalezen“, hoci obaja citujú sobáš → upozornenie", "je tvrdenie zastarané" in out, out)
o[2] = dict(ZAKLAD[2], f=["* 1920", "sňatek s 1. manželkou nenalezen"], r=["o_1948"])
kod, out = kontrola(P(o), [("o_1948", "O")])
ma("„sňatek s 1. manželkou nenalezen“ (iné manželstvo) → bez upozornenia", "zastarané" not in out, out)

# 5. istota spojení
o = dict(ZAKLAD)
o[1] = dict(ZAKLAD[1], istota=dict(otec="prob"))
o[4] = dict(n="Dedo", y="1890–1960", st="doc", f=["* 1890"])
kod, out = kontrola(P(o))
ma("doložený dedo za neistým spojením 1 → 2 → súhrn istoty", "2 doložené (doc) osoby sú od osoby 1 oddelené" in out and "2 (Otec)" in out, out)
kod, out = kontrola(P(o), (), "--vsetko")
ma("--vsetko vypíše osoby za neistým spojením", "za neistým spojením 2 (Otec, prob): [2, 4]" in out, out)
o[1] = dict(ZAKLAD[1], istota=dict(otec="mozno"))
kod, out = kontrola(P(o))
ma("neplatná hodnota istoty → CHYBA", kod == 1 and "istota[otec] = 'mozno'" in out, out)
o[1] = dict(ZAKLAD[1], istota=dict(krst="doc", vek="doc"))
kod, out = kontrola(P(o))
ma("neznámy kľúč istoty → CHYBA s radou (audit 008, N5)", kod == 1 and "„krst“ – myslíš „krest“?" in out
   and "neznámy kľúč „vek“ Povolené" in out, out)
o[1] = dict(ZAKLAD[1], istota=dict(narozeni="doc", krest="doc", snatek="doc", umrti="prob", otec="doc", matka="doc"))
kod, out = kontrola(P(o))
ma("všetky povolené kľúče istoty → bez chyby", "neznámy kľúč" not in out, out)
o = dict(ZAKLAD)
o[2] = dict(ZAKLAD[2], st="fam")
kod, out = kontrola(P(o))
ma("údaj rodiny (fam) pri rodičovi sa berie ako spoľahlivý", "istota:" not in out, out)

# 4b. „sobáš nenájdený“ po slovensky aj po česky, aj s veľkým písmenom (dáta sú zmiešané)
for veta in ("Sobáš nenájdený", "sobáš sa nenašiel", "sobáš nebol nájdený", "svadba nenájdená",
             "Sňatek nenalezen", "sňatek nebyl nalezen"):
    o = dict(ZAKLAD)
    o[2] = dict(ZAKLAD[2], f=["* 1920", veta], r=["o_1948"])
    o[3] = dict(ZAKLAD[3], r=["o_1948"])
    kod, out = kontrola(P(o), [("o_1948", "O")])
    ma(f"„{veta}“, hoci obaja citujú sobáš → upozornenie", "je tvrdenie zastarané" in out, out)
for veta in ("sobáš s prvou manželkou nenájdený", "sobáš s druhou manželkou sa nenašiel", "sobáš s macochou nenájdený",
             "sobáš otčima nenájdený", "Sobáš ako vdova nenájdený", "sobáš nevlastnej matky nenájdený"):
    o = dict(ZAKLAD)
    o[2] = dict(ZAKLAD[2], f=["* 1920", veta], r=["o_1948"])
    o[3] = dict(ZAKLAD[3], r=["o_1948"])
    kod, out = kontrola(P(o), [("o_1948", "O")])
    ma(f"„{veta}“ (iné manželstvo) → bez upozornenia", "zastarané" not in out, out)
for veta in ("Sobáš rodičov nenájdený", "sňatek rodičů nenalezen"):
    o = dict(ZAKLAD)
    o[2] = dict(ZAKLAD[2], f=["* 1920", veta], r=["o_1918"])
    o[4] = dict(n="Dedo", y="1890–1960", st="doc", f=["* 1890"], r=["o_1918"])
    o[5] = dict(n="Stará mama", y="1895–1970", st="doc", f=["* 1895"], r=["o_1918"])
    kod, out = kontrola(P(o), [("o_1918", "O")])
    ma(f"„{veta}“, hoci rodičia citujú sobáš → upozornenie", "sobáš rodičov sa nenašiel" in out, out)

# 2b. „otec podľa stromu … (N)“ je údaj z iného zdroja, nie rodič na zlom mieste (ako české „podle“)
o = dict(ZAKLAD)
o[12] = dict(n="Pradedo", y="1860–1930", st="doc", f=["* 1860"])
for veta in ("otec podľa stromu Karol (12)", "otec podle stromu Karel (12)"):
    o[2] = dict(ZAKLAD[2], f=["* 1920", veta])
    kod, out = kontrola(P(o))
    ma(f"„{veta}“ → bez upozornenia", "nie sú v strome" not in out, out)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
