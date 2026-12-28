"""Test vějíře předků (tools/fan_chart.py): známý rodič zaplní místo neznámého a popisky pro otáčení na webu.

Nad vymyšlenými rodinami nakreslí webový vějíř a z cest výsečí spočítá úhly. Jen standardní knihovna.
Z kořene repozitáře:  python3 -I tests/vejir/test_vejir.py
"""
import json, math, os, re, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NASTROJ = os.path.join(KOREN, "skills", "rodokmen", "tools", "fan_chart.py")
NS = "{http://www.w3.org/2000/svg}"
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:600]}")


def plakat(cisla):
    """Kořen SVG plakátu (PNG se nedělá – bez prohlížeče v PATH)."""
    tmp = tempfile.mkdtemp(prefix="vejir-")
    try:
        projekt(tmp, cisla, {})
        kod = open(os.path.join(tmp, "tools", "fan_chart.py"), encoding="utf-8").read()
        kod, n = re.subn(r"(?ms)^CHROME = next\(.*?, None\)$", "CHROME = None", kod)
        if n != 1:
            sys.exit("test: v fan_chart.py nenalezen řádek CHROME")
        open(os.path.join(tmp, "tools", "fan_chart.py"), "w", encoding="utf-8").write(kod)
        spust(tmp, os.path.join(tmp, "vystupy"))
        return ET.parse(os.path.join(tmp, "vystupy", "rodokmen_vejir.svg")).getroot()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def projekt(tmp, cisla, same):
    for d in ("tools", "data"):
        os.mkdir(os.path.join(tmp, d))
    shutil.copy(NASTROJ, os.path.join(tmp, "tools"))
    with open(os.path.join(tmp, "data", "osoby.py"), "w", encoding="utf-8") as f:
        f.write(f"P = { {k: {'n': f'Osoba {k}', 'y': '1800–1850', 'st': 'doc'} for k in cisla}!r}\nSAME = {same!r}\n")


def spust(tmp, *arg):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(tmp, "tools", "fan_chart.py"), *arg],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"fan_chart.py selhal: {r.stderr}")


def vejir(cisla, same=None):
    """Nakreslí vějíř s osobami daných čísel; vrátí kořen SVG a {číslo: (začátek, konec) výseče ve stupních}."""
    tmp = tempfile.mkdtemp(prefix="vejir-")
    try:
        projekt(tmp, cisla, same or {})
        hrefs, svg = os.path.join(tmp, "hrefs.json"), os.path.join(tmp, "fan.svg")
        json.dump({k: f"/osoba/{k}/" for k in cisla}, open(hrefs, "w"))
        spust(tmp, svg, "--web", hrefs)
        koren = ET.parse(svg).getroot()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    kolo = koren.find(f"{NS}g")
    sx, sy = map(float, kolo.get("data-stred").split())
    uhly = {}
    for a in kolo.iter(f"{NS}a"):
        cesta = a.find(f"{NS}path")
        if cesta is None:
            continue
        x0, y0, x1, y1 = map(float, re.match(r"M([\d.-]+),([\d.-]+) A\S+ 0 \d 1 ([\d.-]+),([\d.-]+)", cesta.get("d")).groups())
        u = [round(math.degrees(math.atan2(x - sx, sy - y)) % 360, 1) % 360 for x, y in ((x0, y0), (x1, y1))]
        uhly[int(a.get("href").split("/")[2])] = (u[0], u[1] or 360.0)
    return koren, uhly


def prazdnych(koren):
    return sum(1 for p in koren.iter(f"{NS}path") if p.get("fill") == "#ECE8E0")


# oba rodiče známí: rozdělení napůl jako dřív
_, u = vejir(range(1, 16))
check("úplné rodokmeny se nemění", u[8] == (180, 225) and u[9] == (225, 270) and u[15] == (135, 180), u)

# u osoby 4 je známá jen matka (9) a u ní jen otec (18)
koren, u = vejir([1, 2, 3, 4, 5, 6, 7, 9, 18, 10, 11])
check("známá matka zaplní místo obou rodičů", u[9] == u[4], u)
check("totéž o generaci dál", u[18] == u[4], u)
check("sousední větev se neposune", u[10][0] == u[5][0] and u[11][1] == u[5][1] and u[10][1] == u[11][0], u)
check("neznámí rodiče se nekreslí", prazdnych(koren) == 0, prazdnych(koren))

# známý jen otec
_, u = vejir([1, 2, 3, 4, 5, 8])
check("známý otec zaplní místo obou rodičů", u[8] == u[4], u)

# rodiče výchozí osoby se nerozšiřují (levá půlka = otec, pravá = matka)
koren, u = vejir([1, 3, 6])
check("jediný rodič výchozí osoby zůstane ve své půlce", u[3] in ((0, 180), (360, 180)), u)
check("prarodič zaplní celou půlku", u[6] == u[3], u)
check("neznámý otec výchozí osoby zůstane šedý", prazdnych(koren) == 1, prazdnych(koren))

# starší generace než pevné prstence: každá dostane další a vejde se na plátno
linie = [2 ** g for g in range(17)] + [3]
koren, u = vejir(linie)
strana = float(koren.get("viewBox").split()[2])
check("předek v 16. generaci nazpět je na webu vidět", 2 ** 16 in u, max(u))
cisla = [float(x) for p in koren.iter(f"{NS}path") if p.get("fill") != "none" for x in re.findall(r"[ML]([\d.-]+),", p.get("d"))]
check("vějíř se vejde na plátno", min(cisla) >= 0 and max(cisla) <= strana, (min(cisla), max(cisla), strana))

# plakát kreslí tytéž generace a nadpis jim odpovídá
for osoby, generaci in ((linie, 17), (range(1, 16), 4)):
    koren = plakat(osoby)
    texty = ["".join(t.itertext()) for t in koren.iter(f"{NS}text")]
    w, h = (float(koren.get(x)) for x in ("width", "height"))
    check(f"plakát, {generaci} generací: nakreslí všechny osoby", all(f"Osoba {k}" in texty for k in osoby))
    check(f"plakát, {generaci} generací: nadpis uvádí správný počet", any(f"v {generaci} generacích" in t for t in texty), texty[:3])
    body = [tuple(map(float, x)) for p in koren.iter(f"{NS}path") if p.get("fill") != "none"
            for x in re.findall(r"[ML]([\d.-]+),([\d.-]+)", p.get("d"))]
    legenda = min(float(r.get("y")) for r in koren.iter(f"{NS}rect") if r.get("rx"))
    check(f"plakát, {generaci} generací: vějíř nepřečnívá do nadpisu, legendy ani přes okraj",
          min(x for x, _ in body) >= 0 and max(x for x, _ in body) <= w and min(y for _, y in body) > 370
          and max(y for _, y in body) < legenda < h, (w, h, legenda))

vejir([1])
check("samotná výchozí osoba nespadne", True)

# předek dvakrát (SAME): zástupné číslo se chová jako známá osoba
_, u = vejir([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 20], same={12: 10})
check("zrcadlená větev (SAME) se nakreslí", 10 in u and 20 in u, u)

# popisky pro otáčení
koren, _ = vejir(range(1, 64))
kolo = koren.find(f"{NS}g")
obl = [g for g in kolo.iter(f"{NS}g") if g.get("data-oblouk")]
check("obloukové popisky mají obě varianty, vidět je právě jedna",
      len(obl) == 30 and all(len(g) == 2 and sum(v.get("display") == "none" for v in g) == 1 for g in obl), len(obl))
ids = [p.get("id") for p in koren.iter(f"{NS}path") if p.get("id")]
odkazy = {t.get("href")[1:] for t in koren.iter(f"{NS}textPath")}
check("cesty textů jsou jedinečné a všechny odkazy vedou na existující", len(ids) == len(set(ids)) and odkazy == set(ids))
check("paprskové popisky nesou úhel", sum(1 for g in kolo.iter(f"{NS}g") if g.get("data-paprsek")) == 32)
check("popisek uprostřed jde držet rovně", any(g.get("class") == "fan-stred" for g in kolo.iter(f"{NS}g")))

print(f"{sum(vysledky)}/{len(vysledky)} v pořádku")
sys.exit(0 if all(vysledky) else 1)
