#!/usr/bin/env python3
"""Vějíř předků (360°) z data/osoby.py jako SVG.
Použití: fan_chart.py <out_dir>                         (plakát: SVG + HTML s nadpisem a legendou, PNG přes Chrome, je-li k dispozici)
         fan_chart.py <out_file.svg> --web <hrefs.json>  (holé klikací SVG pro web – volá ho export_web.py)"""
import html, json, math, os, re, subprocess, sys
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "vystupy")
WEB = "--web" in sys.argv
HREFS = {int(k): v for k, v in json.load(open(sys.argv[sys.argv.index("--web") + 1])).items()} if WEB else {}
CHROME = next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                           "C:/Program Files/Google/Chrome/Application/chrome.exe",
                           "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
                           "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
                           "google-chrome", "chromium", "chromium-browser")
               if os.path.exists(c) or __import__("shutil").which(c)), None)

ns = {}
exec(open(os.path.join(ROOT, "data", "osoby.py"), encoding="utf-8-sig").read(), ns)
P, LINES = ns["P"], ns.get("LINES", {})
WEBCFG = json.load(open(os.path.join(ROOT, "data", "web.json"), encoding="utf-8-sig")) if os.path.exists(os.path.join(ROOT, "data", "web.json")) else {}

# Generace od 11 výš mají tenké prstence s drobným písmem. Větší plátno jen když takové předky známe, jinak by se menší
# rodokmen zbytečně zmenšil. Kreslí se vždy všechny známé generace, na webu i na plakátu.
NEJDAL = max((k.bit_length() - 1 for k in P if isinstance(k, int)), default=0)   # nejstarší známá generace
RINGS = [(0, 240), (240, 440), (440, 650), (650, 880), (880, 1100), (1100, 1380),
         (1380, 1640), (1640, 1870), (1870, 2010), (2010, 2130), (2130, 2240)]
if NEJDAL >= 11:
    RINGS += [(2240, 2370), (2370, 2480), (2480, 2580)] + [(2580 + 90 * i, 2670 + 90 * i) for i in range(NEJDAL - 13)]
    RINGS = RINGS[:NEJDAL + 1]
OKRAJ = RINGS[-1][1]                # poloměr celého vějíře
NAVIC = OKRAJ - 2240                # o kolik je větší než základních 11 prstenců
W, H = (2 * OKRAJ + 40,) * 2 if WEB else (4600 + 2 * NAVIC, 5650 + 2 * NAVIC)
CX, CY = (W / 2, 2760 + NAVIC) if not WEB else (W // 2, H // 2)
BASE = {8: "#EFB45F", 9: "#F09A78", 10: "#E58AA6", 11: "#B99AE0",
        12: "#86B8E8", 13: "#6FCBB9", 14: "#9CD17A", 15: "#D3D46A"}
LIGHT = {3: 0.0, 4: 0.18, 5: 0.32, 6: 0.44, 7: 0.55, 8: 0.64, 9: 0.72, 10: 0.78, 11: 0.82, 12: 0.85, 13: 0.88}
SIDE_COL = {0: "#E9DFCF", 1: "#D6E2EC"}          # father / mother half, generations 1–2
EMPTY, FONT = "#ECE8E0", "Helvetica Neue, Helvetica, Arial, sans-serif"
MINF = {5: 15, 6: 13, 7: 11, 8: 9.5, 9: 8.5, 10: 7.5, 11: 0.5, 12: 0.4, 13: 0.3}
MAXF = {5: 26, 6: 22, 7: 18, 8: 14, 9: 11, 10: 9, 11: 7, 12: 6, 13: 5}


def mix(hex_, t):
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(round(c + (255 - c) * t) for c in (r, g, b))


def years(y):
    y = (y or "").strip()
    ys = re.findall(r"\d{4}", y)
    if not ys:
        return ""
    if y.startswith("*"):
        # „* 1826“, „* asi 1700“, „* asi 1652–1657“ (rozmezí narození) → jen narození, odhad se značkou ≈;
        # „* asi 1633 – † 1716“ (za pomlčkou úmrtí) → celý život jako „≈1633–1716“
        body = y[1:].strip()
        h, d, t = body.partition("–")
        if not (d and "†" in t and re.search(r"\d{4}", t)):   # „† ?“ bez roku úmrtí = jen narození
            return "* " + ("≈" if re.match(r"^(asi|≈)", body) else "") + ys[0]
        y = (h + "–" + t.replace("†", "")).strip()
    approx = "≈" if re.match(r"^(asi|≈)", y) else ""
    head, dash, tail = y.partition("–")
    if y.startswith(("?", "†")) or (dash and not re.search(r"\d", head)) or re.match(r"po\b", y):
        # neznámé narození: ukázat jen úmrtí („? – před 1743“ → „† před 1743“, „– po 1921“ → „žil 1921“)
        if re.search(r"\bpo\b", tail or y):
            return "žil " + ys[-1]
        return "† " + ("před " if "před" in y else "") + ys[-1]
    if len(ys) == 1:
        return approx + ys[0] + ("–?" if dash else "")
    # „1889 – před 1936“ → „1889–před 1936“ (ne „1889–?“, horní odhad úmrtí se neztratí), „1849 (?)“ → „1849?“
    second = ("před " if "před" in tail else ("po " if re.search(r"\bpo\b", tail) else "") +
              ("≈" if re.search(r"(asi|≈)", tail) else "")) + ys[-1] + ("?" if "(?)" in tail else "")
    return f"{approx}{ys[0]}–{second}"


def pt(r, a):
    t = math.radians(a)
    return CX + r * math.sin(t), CY - r * math.cos(t)


def sector(r0, r1, a0, a1):
    large = 1 if a1 - a0 > 180 else 0
    x0, y0 = pt(r1, a0); x1, y1 = pt(r1, a1); x2, y2 = pt(r0, a1); x3, y3 = pt(r0, a0)
    if r0 == 0:
        return f"M{CX},{CY} L{x0:.1f},{y0:.1f} A{r1},{r1} 0 {large} 1 {x1:.1f},{y1:.1f} Z"
    return (f"M{x0:.1f},{y0:.1f} A{r1},{r1} 0 {large} 1 {x1:.1f},{y1:.1f} "
            f"L{x2:.1f},{y2:.1f} A{r0},{r0} 0 {large} 0 {x3:.1f},{y3:.1f} Z")


def gen(k):
    return k.bit_length() - 1


# Předek v rodokmenu vícekrát (SAME = {alias: hlavní číslo}): na místě aliasu kresli hlavní osobu i celou její větev
# předků (alias << d | (k − (hlavní << d))), jinak by sektory nad aliasem zůstaly prázdné (#31).
SAME = ns.get("SAME", {})
VLASTNI = set(P) - set(SAME)   # osoby bez zrcadlených kopií – pro statistiku
for _a, _c in sorted(SAME.items()):
    for _k in sorted(P):
        _d = gen(_k) - gen(_c)
        if _d >= 0 and _k >> _d == _c:
            _t = (_a << _d) | (_k - (_c << _d))
            if _d == 0 or _t not in P:
                P[_t] = P[_k]
            if _k in HREFS:
                HREFS.setdefault(_t, HREFS[_k])


def sam(k):
    """Druhý rodič téhož dítěte není znám → k zaplní i jeho místo, aby výseč nezůstala do hloubky prázdná.
    Rodiče výchozí osoby se nerozšiřují: levá polovina je vždy otcova, pravá matčina."""
    return gen(k) > 1 and k in P and k ^ 1 not in P


def angles(k):
    if k == 1:
        return 180, 540
    a0, a1 = angles(k >> 1)
    if sam(k):
        return a0, a1
    am = (a0 + a1) / 2
    return (am, a1) if k & 1 else (a0, am)


def fill(k):
    g = gen(k); p = P.get(k)
    if p is None or p.get("st") == "unk":
        return EMPTY
    if g == 0:
        return "#5B4A3A"
    if g <= 2:
        return SIDE_COL[(k >> (g - 1)) & 1]
    c = mix(BASE[k >> (g - 3)], LIGHT.get(g, 0.88))
    return mix(c, 0.45) if p.get("st") in ("prob", "mh") else c


def fit(text, avail, fmax, fmin):
    return max(fmin, min(fmax, avail / (0.56 * max(len(text), 1))))


def oblouk(k, lines, r0, r1, a0, a1, bottom):
    """Řádky textu po oblouku; bottom = čitelné ve spodní polovině kruhu. Cesty přidá do defs, vrátí prvky <text>."""
    gap = [s * 1.25 for _, s, _ in lines]
    # radii from outer to inner as read top-to-bottom
    cur = (r0 + r1) / 2 + sum(gap) / 2
    order, out = [], []
    for (t, s, a), h in zip(lines, gap):
        cur -= h
        order.append((t, s, a, cur + h * 0.28))
    if bottom:   # read inner→outer, so reverse radii
        radii = [o[3] for o in order][::-1]
        order = [(t, s, a, r + s * 0.55) for (t, s, a, _), r in zip(order, radii)]
    pad = min(3.0, (a1 - a0) * 0.04)
    b0, b1 = a0 + pad, a1 - pad
    for j, (t, s, a, r) in enumerate(order):
        pid = f"p{k}_{j}{'d' if bottom else ''}"
        s = min(s, math.radians(b1 - b0) * r / (0.56 * max(len(t), 1)))
        (xa, ya), (xb, yb) = (pt(r, b1), pt(r, b0)) if bottom else (pt(r, b0), pt(r, b1))
        defs.append(f'<path id="{pid}" d="M{xa:.1f},{ya:.1f} A{r:.1f},{r:.1f} 0 {1 if b1 - b0 > 180 else 0} '
                    f'{0 if bottom else 1} {xb:.1f},{yb:.1f}" fill="none"/>')
        out.append(f'<text font-size="{s:.1f}" {a}><textPath href="#{pid}" startOffset="50%" text-anchor="middle">{html.escape(t)}</textPath></text>')
    return out


paths, defs, texts, links = [], [], [], []
# Neznámé rodiče nekresli – větev prostě skončí; jen u rodičů výchozí osoby zůstane šedé místo, ať nechybí půlka kruhu.
slots = sorted(set(P) | {2, 3})
for k in slots:
    g = gen(k)
    r0, r1 = RINGS[g]
    a0, a1 = (0, 360) if g == 0 else angles(k)
    if g == 0:
        paths.append(f'<circle cx="{CX}" cy="{CY}" r="{r1}" fill="{fill(k)}" stroke="#fff" stroke-width="3"/>')
    else:
        paths.append(f'<path d="{sector(r0, r1, a0, a1)}" fill="{fill(k)}" stroke="#FBF8F2" stroke-width="{3 if g < 6 else 1.6 if g < 11 else 0.4}"/>')
    p = P.get(k)
    if not p:
        continue
    name, yrs, st = p["n"], years(p.get("y")), p.get("st")
    if k in HREFS:
        shape = (f'<circle cx="{CX}" cy="{CY}" r="{r1}"/>' if g == 0 else f'<path d="{sector(r0, r1, a0, a1)}"/>')
        links.append(f'<a href="{HREFS[k]}"><title>{html.escape(name)} {html.escape(yrs)}</title>{shape}</a>')
    unknown = st == "unk"
    style = 'font-style="italic" fill="#8A8278"' if unknown else ('font-style="italic" fill="#2B2620"' if st in ("prob", "mh") else 'fill="#1F1A15"')
    if g == 0:
        texts.append('<g class="fan-stred">')
        texts.append(f'<text x="{CX}" y="{CY - 8}" text-anchor="middle" font-size="44" font-weight="700" fill="#FFF8EE">{html.escape(name)}</text>')
        texts.append(f'<text x="{CX}" y="{CY + 46}" text-anchor="middle" font-size="34" fill="#F1E3CF">{html.escape(yrs)}</text></g>')
        continue
    am = (a0 + a1) / 2
    if g <= 4:   # tangential text on arcs
        lines = []
        if g == 3 and k in LINES:
            lines.append((LINES[k][0].upper(), 21, 'font-weight="700" letter-spacing="4" fill="#5A4632"'))
        lines.append((name, {1: 40, 2: 34, 3: 30, 4: 27}[g], f'font-weight="600" {style}'))
        if yrs:
            lines.append((yrs, {1: 30, 2: 27, 3: 24, 4: 22}[g], f'{style}'))
        bottom = 90 < (am % 360) < 270
        if WEB:   # web vějíř otáčí: připravit čtení shora i zdola, přepíná Platno.astro podle natočení
            texts.append(f'<g data-oblouk="{am:.2f}">'
                         f'<g{" display=\"none\"" if bottom else ""}>{"".join(oblouk(k, lines, r0, r1, a0, a1, False))}</g>'
                         f'<g{"" if bottom else " display=\"none\""}>{"".join(oblouk(k, lines, r0, r1, a0, a1, True))}</g></g>')
        else:
            texts += oblouk(k, lines, r0, r1, a0, a1, bottom)
    else:        # radial text
        rm = (r0 + r1) / 2
        depth = (r1 - r0) - 22
        arc = math.radians(a1 - a0) * rm
        f1 = fit(name, depth, MAXF.get(g, 5), MINF.get(g, 0.3))
        f2 = fit(yrs, depth, MAXF.get(g, 5) * 0.85, MINF.get(g, 0.3) * 0.9) if yrs else 0
        two = yrs and arc >= (f1 + f2) * 1.15
        if not two:
            f1 = min(f1, arc / 1.25)
        rot = am - 90 if (am % 360) < 180 else am + 90
        x, y = pt(rm, am)
        tw = f'transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f})"' + (f' data-paprsek="{am:.2f}"' if WEB else "")
        if two:
            h = (f1 + f2) * 1.08
            texts.append(f'<g {tw}><text y="{-h / 2 + f1 * 0.85:.1f}" text-anchor="middle" font-size="{f1:.1f}" font-weight="600" {style}>{html.escape(name)}</text>'
                         f'<text y="{h / 2 - f2 * 0.15:.1f}" text-anchor="middle" font-size="{f2:.1f}" {style}>{html.escape(yrs)}</text></g>')
        else:
            texts.append(f'<g {tw}><text y="{f1 * 0.35:.1f}" text-anchor="middle" font-size="{f1:.1f}" font-weight="600" {style}>{html.escape(name)}</text></g>')

# statistics
known = [k for k in VLASTNI if k > 1 and not P[k]["n"].startswith("otec neuveden")]
doc = [k for k in known if P[k].get("st") == "doc"]
zpath = os.path.join(ROOT, "data", "zaznamy.json")
recs = json.load(open(zpath, encoding="utf-8-sig")) if os.path.exists(zpath) else []
maxg = max(gen(k) for k in P)

title = (f'<text x="{W / 2}" y="250" text-anchor="middle" font-family="Georgia, \'Times New Roman\', serif" font-size="128" fill="#3B2E22">{html.escape(WEBCFG.get("nazev", "Rodokmen"))}</text>'
         f'<text x="{W / 2}" y="370" text-anchor="middle" font-size="50" fill="#6B5A48">{len(known)} známých předků v {maxg + 1} generacích · {len(doc)} doloženo matrikou · {len(recs)} matričních zápisů</text>')

lx, ly = 300 + NAVIC, CY + OKRAJ + 170
legend = []
items = [(k, LINES[k][0]) for k in range(8, 16) if k in LINES]


def popis_rodu(text, jmeno):
    """První věta popisu rodu, zkrácená na celé slovo, aby se vešla do sloupce legendy.
    Tečka končí větu jen před velkým písmenem nebo na konci a po slově s aspoň 4 znaky – „čp. 41“, „roz. Nová“,
    „sv. Jan“ ani „19. století“ větu neukončí."""
    t = text.split(";")[0].strip()
    for m in re.finditer(r"\.(\s+|$)", t):
        za, pred = t[m.end():m.end() + 1], t[:m.start()].split()[-1:]
        if (not za or za.isupper()) and pred and len(pred[0]) >= 4:
            t = t[:m.start()]
            break
    t = t.rstrip(". ")
    limit = max(30, 84 - len(jmeno))   # sloupec legendy pojme asi 85 znaků písmem 40 px
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0].rstrip(",;:–- ") + "…"
    return t


desc = {k: popis_rodu(LINES[k][1], nm) for k, nm in items}
for idx, (k, nm) in enumerate(items):
    col, row = idx // 4, idx % 4
    x, y = lx + col * 1950, ly + row * 78
    legend.append(f'<rect x="{x}" y="{y - 40}" width="52" height="52" rx="8" fill="{BASE[k]}"/>'
                  f'<text x="{x + 76}" y="{y}" font-size="40"><tspan font-weight="700" fill="#3B2E22">{html.escape(nm)}</tspan>'
                  f'<tspan fill="#5E5245"> – {html.escape(desc[k])}</tspan></text>')
sy = ly + 4 * 78 + 50
SEDA = any(fill(k) == EMPTY for k in slots)
legend.append(f'<rect x="{lx}" y="{sy - 34}" width="44" height="44" rx="6" fill="{mix(BASE[8], 0.2)}"/>'
              f'<text x="{lx + 64}" y="{sy}" font-size="36" fill="#3B2E22">doloženo matrikou</text>'
              f'<rect x="{lx + 520}" y="{sy - 34}" width="44" height="44" rx="6" fill="{mix(mix(BASE[8], 0.2), 0.45)}"/>'
              f'<text x="{lx + 584}" y="{sy}" font-size="36" font-style="italic" fill="#3B2E22">pravděpodobné</text>'
              + (f'<rect x="{lx + 1000}" y="{sy - 34}" width="44" height="44" rx="6" fill="{EMPTY}"/>'
                 f'<text x="{lx + 1064}" y="{sy}" font-size="36" fill="#3B2E22">zatím neznámé</text>'
                 if SEDA else "") +
              f'<text x="{lx + (1500 if SEDA else 1000)}" y="{sy}" font-size="36" fill="#5E5245">uprostřed {html.escape(P[1]["n"].split()[0])}, každý prstenec = o generaci starší; vlevo otcova, vpravo matčina strana</text>')
footer = (f'<text x="{W / 2}" y="{H - 50}" text-anchor="middle" font-size="36" fill="#7A6B5B">'
          f'{html.escape(WEBCFG.get("zapati", ""))}</text>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">'
       f'<rect width="{W}" height="{H}" fill="#FBF8F2"/><defs>{"".join(defs)}</defs>'
       f'{title}{"".join(paths)}{"".join(texts)}{"".join(legend)}{footer}</svg>')
if WEB:
    open(OUT, "w", encoding="utf-8", newline="\n").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{FONT}" class="fan">'
        f'<defs>{"".join(defs)}</defs><g class="fan-kolo" data-stred="{CX} {CY}">'
        f'{"".join(paths)}{"".join(texts)}<g class="fan-links">{"".join(links)}</g></g></svg>')
    print(OUT, len(links), "odkazů")
    sys.exit(0)
os.makedirs(OUT, exist_ok=True)
svg_path = os.path.join(OUT, "rodokmen_vejir.svg")
html_path = os.path.join(OUT, "rodokmen_vejir.html")
png_path = os.path.join(OUT, "rodokmen_vejir.png")
open(svg_path, "w", encoding="utf-8", newline="\n").write(svg)
open(html_path, "w", encoding="utf-8", newline="\n").write(f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;background:#FBF8F2}}</style>{svg}')
import shutil, tempfile
if not CHROME:
    print(svg_path, "(PNG nevytvořen – chybí Google Chrome; HTML otevřete v prohlížeči a vytiskněte do PDF)")
    sys.exit(0)
prof = tempfile.mkdtemp(prefix="fanchart-")
before = os.path.getmtime(png_path) if os.path.exists(png_path) else 0
try:   # velký plakát na pomalejším stroji: Chrome PNG dopíše, ale skončí až po limitu – rozhoduje, zda PNG vznikl
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}",
                    f"--force-device-scale-factor={2 if NEJDAL >= 11 else 1}",   # drobná jména nejstarších generací
                    f"--window-size={W},{H}", f"--screenshot={png_path}",
                    __import__("pathlib").Path(html_path).as_uri()], check=True, capture_output=True, timeout=300)
except subprocess.TimeoutExpired:
    pass
shutil.rmtree(prof, ignore_errors=True)
if not os.path.exists(png_path) or os.path.getmtime(png_path) <= before:
    sys.exit(f"PNG se nevygeneroval (Chrome) – plakát je v {html_path}, otevřete ho v prohlížeči a vytiskněte do PDF")
print(png_path, len(known), "předků", len(doc), "doc", len(recs), "zápisů", maxg + 1, "generací")
