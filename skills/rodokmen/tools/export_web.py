#!/usr/bin/env python3
"""Export dat rodokmenu (data/*) do webu ve složce web/.

Čte data/osoby.py, data/zaznamy.json, data/svazky.json, data/prepisy.json, data/zvyrazneni.json,
data/mista.json, data/web.json, data/dokumenty.json a markdownové poznámky. Zapisuje
web/src/data/site.json, web/src/generated/*, web/public/{img,zdroje}, web/public/prihlaseni.html,
web/nginx.conf, web/apache.htaccess a web/netlify/edge-functions/brana.js.

Spouští se z web/ příkazem `npm run data` (nebo přímo `python3 -I tools/export_web.py`, na Windows `python -I -X utf8 …`).
"""
import hashlib, html, json, os, re, shutil, subprocess, sys, unicodedata
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
DATA = os.path.join(ROOT, "data")
WEB = os.path.join(ROOT, "web")
VYREZY = os.path.join(ROOT, "vyrezy")      # výřezy zápisů a dokumentů (asi 1800 px) – zobrazují se na webu
ZDROJE = os.path.join(ROOT, "zdroje")      # tytéž výřezy v plném rozlišení (proklik)

LINE_COLORS = {8: "#EFB45F", 9: "#F09A78", 10: "#E58AA6", 11: "#B99AE0",
               12: "#86B8E8", 13: "#6FCBB9", 14: "#9CD17A", 15: "#D3D46A"}
STATUS = {"doc": "doloženo matrikou", "prob": "pravděpodobné", "fam": "údaj od rodiny",
          "mh": "jen z cizího rodokmenu", "unk": "neznámé"}
KINDS = {"N": "křest / narození", "O": "sňatek", "Z": "úmrtí", "I": "rejstřík", "S": "sčítání lidu", "J": "jiný pramen"}


def jload(name, default):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def load_people():
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    for name, default in (("P", {}), ("SIDE", []), ("LINES", {}), ("ISSUES", []), ("HYPOTEZY", []), ("SAME", {})):
        ns.setdefault(name, default)
    return ns


def record_rows():
    svazky = jload("svazky.json", {})
    rows = []
    for z in jload("zaznamy.json", []):
        sv = svazky.get(z.get("svazek", ""), {})
        key = z["klic"]
        rows.append(dict(
            key=key, kind=z.get("druh", "J"), date=z.get("datum", ""), title=z.get("nazev", key),
            summary=z.get("shrnuti", ""), scan=z.get("snimek", ""),
            archive=sv.get("archiv", ""), volume=sv.get("svazek", ""), vdesc=sv.get("popis", ""),
            portal=sv.get("portal", "archivu"), url=z.get("odkaz") or sv.get("url", ""),
            img=os.path.exists(os.path.join(VYREZY, key + ".jpg")),
            full=os.path.exists(os.path.join(ZDROJE, key + ".jpg")),
        ))
    return rows


def strip_comments(md):
    """Poznámky <!-- … --> v markdownu jsou pro Clauda, ne pro web."""
    return re.sub(r"<!--.*?-->\n?", "", md, flags=re.S)


def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def norm_answer(text):
    """Stejná normalizace jako v prihlaseni.html: bez diakritiky, malá písmena, jen a-z0-9."""
    t = unicodedata.normalize("NFD", text)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]", "", t)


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
        return approx + ys[0]
    # „1889 – před 1936“ → „1889–před 1936“ (ne „1889–?“, horní odhad úmrtí se neztratí), „1849 (?)“ → „1849?“
    second = ("před " if "před" in tail else ("po " if re.search(r"\bpo\b", tail) else "") +
              ("≈" if re.search(r"(asi|≈)", tail) else "")) + ys[-1] + ("?" if "(?)" in tail else "")
    return f"{approx}{ys[0]}–{second}"


# Na mapu jen obce, kde osoba sama žila. Údaje zmiňují i cizí obce: faru („fara Prčice“), okres, přívlastek
# („Chlum u Hořic“), rodnou obec matky („roz. Nováková z Bašnic“, „a Juliany z Hovězí“, „a Rosiny, dcery sedláka
# z Hovězí“) a u muže obec nevěsty („× 1758 Hořice Kateřina z Bašnic“). U ženy obec muže zůstává – po svatbě
# obvykle žila u něj. Nejisté jméno „(?)“ vzor nepřeruší („a Marie Josífkové (?) z Humpolce“).
MISTO_CIZI = re.compile(r"(?:\bu|\bfara|\bokres|\boddíl|\bsňatků|\brodu z)\s+$")
FARA = re.compile(r"\bfara\s+$")
_Q = r"(?:\s*\(\?\))?"
_JMENO = r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w+"
# Rodná obec matky jen ve větě o rodičích („syn Jana a Marie roz. Nováková z Bašnic“, „matka Marie z Bašnic“); vlastní
# původ osoby („roz. Nováková z Bašnic“ u ženy, „rodem z Hořic“, „rozený v Hořicích“) na mapě zůstává.
RODINA = re.compile(rf"\b(?:a|matka)\s+{_JMENO}(?:\s+{_JMENO}){{0,3}}{_Q}(?:\s+roz\.\s+\w+{_Q})?\s+ze?\s+[^,;()]+"
                    rf"|\ba\s+{_JMENO}{_Q},\s+dcery\b[^;]*?\bze?\s+[^,;()]+")


NEVESTA = re.compile(rf"(^×[^,;()]*\(ze?\s+[^()]+\)(?=\s+{_JMENO}))|(?<!ženich )\bze?\s+[^,;()]+")


def vlastni_text(fakty, muz):
    """Údaje osoby bez rodných obcí matky (a u muže bez obce nevěsty ve sňatku) – z toho se hledají obce na mapu."""
    out = []
    for f in fakty:
        f = RODINA.sub("", f)
        if muz:   # jen sňatek až do středníku; „ženich ze …“ je muž sám
            # a „× 1653 Rakovník (ze Šanova) Justýna“ – závorka před jménem nevěsty – je také původ ženicha
            f = re.sub(r"×[^;]*", lambda m: NEVESTA.sub(lambda n: n.group(1) or "", m.group()), f)
        out.append(f)
    return " ".join(out)


def zil_v(text, rx, fary=False):
    """Obec `rx` je ve vlastním textu osoby jinde než za „fara“, „okres“, „u“ (Chlum u Hořic)…
    S `fary` (web.json: mapa_fary) se počítá i obec za „fara“ – místo křtu nebo sňatku."""
    return any(fary and FARA.search(text[:m.start()]) or not MISTO_CIZI.search(text[:m.start()]) for m in rx.finditer(text))


def gen(k):
    return k.bit_length() - 1


def relation(k):
    g, male = gen(k), (k % 2 == 0)
    if g == 0:
        return "výchozí osoba rodokmenu"
    if g == 1:
        return "otec" if male else "matka"
    base = "dědeček" if male else "babička"
    if g <= 5:
        return "pra" * (g - 2) + base
    return f"{'předek' if male else 'předkyně'} v {g}. generaci ({'pra' * (g - 2)}{base})"


def placeholder(p):
    return p["n"].startswith(("otec neuveden", "matka neuvedena")) or p["n"] in ("", "?")


def magick_bin():   # ImageMagick 7 (magick), jinak 6 (convert) – ten ale ne na Windows, tam je convert.exe jiný program
    return shutil.which("magick") or (os.name != "nt" and shutil.which("convert")) or None


def size(path):
    w, h = subprocess.run([magick_bin(), path + "[0]", "-format", "%w %h", "info:"],
                          capture_output=True, text=True, check=True).stdout.split()
    return int(w), int(h)


def draw_boxes(src, dst, boxes, small):
    """Kopie výřezu v plném rozlišení s nakreslenými rámečky (pokud má stejný poměr stran jako webový výřez,
    na kterém se rámečky měřily). Vrací False, pak se kopíruje bez rámečků."""
    if not os.path.exists(small) or not magick_bin():
        return False
    (W, H), (w, h) = size(src), size(small)
    if abs(W / H - w / h) > 0.015 * (w / h):
        return False
    sw = max(4, round(W / 450))
    cmd = [magick_bin(), src, "-fill", "none", "-stroke", "#d7302a", "-strokewidth", str(sw)]
    for x0, y0, x1, y1 in boxes:
        cmd += ["-draw", f"rectangle {x0 * W:.0f},{y0 * H:.0f},{x1 * W:.0f},{y1 * H:.0f}"]
    subprocess.run(cmd + ["-quality", "90", dst], check=True)
    return True


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def login_files(cfg):
    """Přihlašovací brána: otázka na webu, na serveru (nginx i Netlify) jen otisk odpovědi (SHA-256).
    Stejný otisk spočítá přihlašovací stránka a uloží ho do cookie – samotná odpověď se nikam neukládá."""
    login = cfg.get("prihlaseni") or {}
    answer = norm_answer(str(login.get("odpoved", "")))   # i číslo („1923“ bez uvozovek)
    tpl = open(os.path.join(WEB, "prihlaseni.sablona.html"), encoding="utf-8").read()
    if "rodokmen:" not in tpl:   # stará šablona (do 0.4.0) ukládá do cookie odpověď – s novou bránou by se nikdo nepřihlásil
        sys.exit("CHYBA: web/ má starou šablonu přihlášení. Aktualizujte projekt: python3 -I <skill>/tools/novy_projekt.py <složka projektu>")
    contact = cfg.get("kontakt") or {}
    hint = ""
    if contact.get("email"):
        hint = (f'Neznáte odpověď? Napište {html.escape(contact.get("jmeno", ""))} na '
                f'<a href="mailto:{html.escape(contact["email"])}">{html.escape(contact["email"])}</a>.')
    page = (tpl.replace("{{NAZEV}}", html.escape(cfg.get("nazev", "Rodokmen")))
               .replace("{{UVOD}}", html.escape(login.get("uvod", "Tenhle web je jen pro rodinu a příbuzné.")))
               .replace("{{OTAZKA}}", html.escape(login.get("otazka", "Odpověď na rodinnou otázku")))
               .replace("{{NAPOVEDA}}", hint))
    write(os.path.join(WEB, "public", "prihlaseni.html"), page)

    edge = os.path.join(WEB, "netlify", "edge-functions", "brana.js")
    if answer:
        digest = hashlib.sha256(("rodokmen:" + answer).encode()).hexdigest()
        nginx_map = f'  "{digest}" 1;'
        write(edge, open(os.path.join(WEB, "netlify", "brana.sablona.js"), encoding="utf-8").read().replace("{{HASH}}", digest))
    else:   # bez přihlášení – web je otevřený
        nginx_map = "  default 1;"
        if os.path.exists(edge):
            os.remove(edge)
    nginx = open(os.path.join(WEB, "nginx.sablona.conf"), encoding="utf-8").read()
    if not answer:   # otevřený web: default 0 v mapě přihlášení nahradí default 1 (dva default nginx odmítne)
        nginx = re.sub(r"(map \$cookie_rodokmen \$rodokmen_ok \{.*?)\n *default 0;", r"\1", nginx, count=1, flags=re.S)
    nginx = nginx.replace("{{ODPOVED}}", nginx_map)
    write(os.path.join(WEB, "nginx.conf"), nginx)
    apache_tpl = os.path.join(WEB, "apache.sablona.htaccess")
    if os.path.exists(apache_tpl):   # projekt ze starší šablony ho nemá – vznikne po aktualizaci projektu
        brana = ("# bez cookie s otiskem odpovědi → 401 a přihlašovací stránka\n"
                 f"RewriteCond %{{HTTP_COOKIE}} !(?:^|;\\s*)rodokmen={digest}(?:;|$)\n"
                 "RewriteRule ^ - [R=401,L]") if answer else "# otevřený web (prihlaseni.otevreny) – bez brány"
        write(os.path.join(WEB, "apache.htaccess"),
              open(apache_tpl, encoding="utf-8").read().replace("{{BRANA}}", brana))
    cloudflare_files(cfg, digest if answer else "")
    return bool(answer)


def cloudflare_files(cfg, digest):
    """Brána pro Cloudflare (web/cloudflare/worker.js) a web/wrangler.jsonc pro `npm run nasadit-cloudflare`."""
    tpl = os.path.join(WEB, "cloudflare", "worker.sablona.js")
    if not os.path.exists(tpl):
        return
    # Adresa https://<web>.<nazev>.workers.dev: cloudflare.nazev = subdoména účtu (jedna na účet, zakládá ji
    # nasadit_cloudflare.mjs), cloudflare.web = název webu na účtu (výchozí „rodokmen“; druhý projekt na stejném
    # účtu musí mít jiný, jinak by první web přepsal).
    cf = cfg.get("cloudflare") or {}
    for pole, priklad in (("nazev", "novakovi"), ("web", "rodokmen-dvorakovi")):
        hodnota = (cf.get(pole) or "").strip()
        if hodnota and not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,48}[a-z0-9])?", hodnota):
            sys.exit(f"CHYBA: cloudflare.{pole} v data/web.json „{hodnota}“ nejde použít – jen malá písmena bez diakritiky, "
                     f"číslice a pomlčky (nejvýš 50 znaků), např. „{priklad}“.")
    web_nazev = (cf.get("web") or "").strip() or "rodokmen"
    worker = (open(tpl, encoding="utf-8").read().replace("{{HASH}}", digest)
              .replace("{{OTEVRENY}}", "false" if digest else "true"))
    write(os.path.join(WEB, "cloudflare", "worker.js"), worker)
    wrangler = {
        "name": web_nazev,
        "main": "cloudflare/worker.js",
        "compatibility_date": "2026-10-01",
        "workers_dev": True,      # adresa https://<web>.<subdoména>.workers.dev
        "preview_urls": False,    # bez zvláštních adres pro jednotlivé verze
        "assets": {"directory": "./dist", "binding": "ASSETS", "run_worker_first": True,
                   "not_found_handling": "404-page"},
    }
    write(os.path.join(WEB, "wrangler.jsonc"),
          "// Vyrábí tools/export_web.py – ručně neupravovat. Nasazení: npm run nasadit-cloudflare.\n"
          + json.dumps(wrangler, ensure_ascii=False, indent=2) + "\n")


SIDE_VZTAH = ("sourozenec", "dite", "manzel", "pribuzny")


def tree_data(P, SIDE, slugs, people, recs):
    """Data pro záložku Strom: osoby (předci + SIDE s polem `vztah`) a vazby. Každá osoba má `p` (rodiče) a `sp`
    (manželé); děti a sourozence si stránka dopočítá. Sourozenec předka, jehož rodiče neznáme, nese `sib` = předek."""
    nodes, side_of = {}, {}
    for k in sorted(P):
        s = slugs.get(k)
        if not s or s not in people or people[s]["k"] != k:
            continue
        p = people[s]
        nodes[s] = dict(id=s, n=p["name"], y=p["y"], st=p["st"], sex=p["sex"], k=k, rel=p["rel"], line=p["lineSlug"],
                        f=p["facts"][:8], note=p["note"][:320] + ("…" if len(p["note"]) > 320 else ""),
                        nr=len(p["records"]), p=[x for x in (p["father"], p["mother"]) if x],
                        sp=[x for x in [p["spouse"]] if x and k > 1])
    used = set(nodes)
    for i, s in enumerate(SIDE):
        v, anc = s.get("vztah"), slugs.get(s.get("k"))
        if v not in SIDE_VZTAH or anc not in nodes:
            continue
        full = s["n"].strip()
        short = re.sub(r"\s*\([^()]*\)$", "", full).strip() or full   # „Marie Nováková (sestra Jana)“ → jméno
        sid = slugify(short) or f"osoba-{i}"
        while sid in used:
            sid += "-" + str(i)
        used.add(sid)
        st = s.get("st") or ("doc" if s.get("r") else "fam")
        sex = s.get("sex") or ("F" if re.search(r"ová\b", short) else "M")
        node = dict(id=sid, n=short, nf=full if full != short else None, y=s.get("y", ""), st=st, sex=sex, vztah=v,
                    of=anc, t=s.get("t", ""), partner=s.get("partner"), p=[], sp=[],
                    r=[dict(key=r, title=recs[r]["title"]) for r in s.get("r", []) if r in recs])
        a = nodes[anc]
        if v == "sourozenec":
            node["p"] = list(a["p"]) or []
            if not a["p"]:
                node["sib"] = anc
        elif v == "dite":
            node["p"] = [anc] + [x for x in a["sp"] if nodes.get(x, {}).get("k")][:1]
        elif v == "manzel":
            node["sp"] = [anc]
            a["sp"].append(sid)
        side_of.setdefault(anc, []).append(sid)
        nodes[sid] = node
    for n in nodes.values():   # prázdná pole pryč – menší soubor
        for key in [k for k, x in n.items() if x in (None, "", [])]:
            del n[key]
    return dict(root=slugs[1], nodes=list(nodes.values()))


# --- Časová osa (pohled „V čase“ na záložce Strom): události osob s datem a mírou přesnosti -----------------------
# Data se jen čtou. Datum = dict(y, m?, d?, q?): q = "asi" | "před" | "po" | "snad" (snad = nejisté čtení „(?)“).
_DATE_FULL = re.compile(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})")
_DATE_MY = re.compile(r"\b(\d{1,2})/(\d{4})\b")
_DATE_Y = re.compile(r"(?<![\d/.])(1[5-9]\d\d|20[0-4]\d)(?!\d)")
_QUAL = (("před", "před"), ("nejpozději", "před"), ("po", "po"), ("nejdříve", "po"), ("asi", "asi"), ("kolem", "asi"),
         ("cca", "asi"), ("mezi", "mezi"), ("≈", "asi"), ("snad", "snad"), ("pravděpodobně", "snad"))
_MONTHS = {"led": 1, "únor": 2, "břez": 3, "dub": 4, "květ": 5, "června": 6, "červen": 6, "července": 7, "červenec": 7,
           "srp": 8, "září": 9, "říj": 10, "listop": 11, "prosin": 12}


def parse_date(text):
    """První datum v textu → dict(y, m, d, q, at) nebo None (at = pozice v textu). Kvalifikátor hledá těsně před datem."""
    best = None
    for rx, kind in ((_DATE_FULL, "dmy"), (_DATE_MY, "my"), (_DATE_Y, "y")):
        for m in rx.finditer(text):
            if kind == "my" and not 1 <= int(m.group(1)) <= 12:   # „22/1492“ je číslo domu, ne měsíc/rok
                continue
            if kind != "dmy" and re.search(r"(č\.|čp\.|č\. p\.|No\.?)\s*(\d+/)?$", text[:m.start()]):   # „čp. 1050“
                continue
            if best is None or m.start() < best[0].start():
                best = (m, kind)
            break
    if not best:
        return None
    m, kind = best
    if kind == "dmy":
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        out = dict(y=y, m=mo, d=d) if 1 <= mo <= 12 and 1 <= d <= 31 else dict(y=y)
    elif kind == "my":
        out = dict(y=int(m.group(2)), m=int(m.group(1))) if 1 <= int(m.group(1)) <= 12 else dict(y=int(m.group(2)))
    else:
        out = dict(y=int(m.group(1)))
        before = text[max(0, m.start() - 22):m.start()].lower()
        mon = next((v for k, v in _MONTHS.items() if re.search(r"\b" + k + r"\w*\s*$", before)), None)
        if mon:   # „v březnu 1809“
            out["m"] = mon
    before = text[max(0, m.start() - 16):m.start()].lower()
    for word, q in _QUAL:
        if re.search(r"(^|[\s(])" + re.escape(word) + r"\b[^\d]*$", before) or (word == "≈" and before.rstrip().endswith("≈")):
            out["q"] = q
            break
    after = text[m.end():m.end() + 20]
    rng = re.match(r"\s*(?:[–-]|a\b)\s*(?:asi\s+)?(?:\d{1,2}/)?(1[5-9]\d\d|20[0-4]\d)\b", after)
    if rng and not rng.group(0).lstrip().startswith(("–", "-")) and out.get("q") != "mezi":
        rng = None   # „… 1773 a 1780“ jen po „mezi“
    if rng and int(rng.group(1)) > out["y"]:   # „† 1781–1783“, „asi 1730–1739“
        out["y2"] = int(rng.group(1))
        out.setdefault("q", "mezi")
    if "q" not in out and re.match(r"\s*\(\?\)", after):
        out["q"] = "snad"
    out["at"] = m.start()
    return out


def _clean(dt):
    return {k: v for k, v in dt.items() if k != "at"} if dt else None


def parse_years(y):
    """Pole `y` („1746–1825“, „* asi 1769“, „1768 (?) – před 1841“, „* 1825 – † před 1906“, „† 1809“, „– po 1921“)
    → (narození, úmrtí) jako data, nebo None. Úmrtí „po X“ znamená jen „žil X“ – vrací se zvlášť jako zmínka."""
    y = (y or "").strip()
    if not re.search(r"\d{4}", y):
        return None, None, None
    parts = re.split(r"\s*[–—]\s*|,\s*(?=†)", y, maxsplit=1)
    head, tail = (parts + [""])[:2]
    if y.startswith("†"):
        head, tail = "", y
    if head.strip().startswith("?"):
        head = ""
    b = _clean(parse_date(head)) if re.search(r"\d{4}", head) else None
    d = _clean(parse_date(tail)) if re.search(r"\d{4}", tail) else None
    alive = None
    if d and d.get("q") == "po":   # „– po 1921“ = ještě žil
        alive, d = d, None
    return b, d, alive


_EV_SYM = (("*", "b"), ("†", "d"))


def fact_event(f):
    """Jeden fakt z `f` → (druh, datum) nebo None. Druhy: b narození/křest, m sňatek, d úmrtí, f jiný fakt s rokem."""
    s = f.strip()
    lead = re.match(r"^(\d\.\s*)?(×|\*|†)\s*(I{1,3}\b|\d\.)?", s)
    if lead:
        sym = lead.group(2)
        kind = {"*": "b", "×": "m", "†": "d"}[sym]
        rest = s[lead.end():]
        if kind == "b" and ";" in rest:   # „* asi 1755 …; pravděpodobně * a pokř. 21. 4. 1756“ – první část
            rest = rest.split(";")[0]
        dt = parse_date(rest)
        return (kind, dt) if dt and dt["at"] < 40 else (kind, None)
    if re.match(r"^(pokřt|křest)", s):
        dt = parse_date(s)
        return ("b", dt) if dt else None
    if re.search(r"[*†×]", s):   # fakt o někom jiném („1. manžel … († před 1864)“) – rok nepatří této osobě
        return None
    dt = parse_date(s)
    if not dt:
        return None
    if dt.get("q") == "mezi":   # „rychtář (1790–1799)“ = doloženo v rozmezí, ne nejisté datum
        del dt["q"]
    return ("f", dt)


def _place(text, places_rx):
    for name, rx in places_rx:
        if rx.search(text):
            return name
    return None


def _ord(dt):
    return dt["y"] * 10000 + dt.get("m", 0) * 100 + dt.get("d", 0) if dt else None


def timeline_data(tree, people, recs, places_rx):
    """Data pro pohled „V čase“ (web/src/generated/cas.json), klíčované stejnými id jako strom.json.
    Vrací (data, nečitelné, podezřelé) – nečitelné a podezřelé export jen vypíše, data nemění."""
    out, unread, odd = {}, [], []
    rec_date = {k: _clean(parse_date(r["date"] or "")) for k, r in recs.items()}
    byid = {n["id"]: n for n in tree["nodes"]}
    for n in tree["nodes"]:
        sid = n["id"]
        p = people.get(sid) if n.get("k") else None
        facts = list(p["facts"]) if p else []
        text = n.get("t", "")
        evs = []
        for f in facts:
            r = fact_event(f)
            if r is None:
                continue
            kind, dt = r
            if dt is None:
                if kind in "bd" and re.search(r"\d{4}", f[:40]):
                    unread.append(f"{n['n']}: {f}")
                continue
            ev = dict(k=kind, t=f, **_clean(dt))
            pl = _place(f, places_rx)
            if pl:
                ev["pl"] = pl
            evs.append(ev)
        yb, yd, alive = parse_years(n.get("y", ""))
        if text:   # příbuzní ze SIDE: narození, křest a úmrtí z textu (pole y má přednost – text zmiňuje i jiné lidi)
            for kind, rx in (("b", r"(?:\*|pokřt\w*|narozen\w*)\s*(?:a pokř\.\s*)?"), ("d", r"(?:†|zemřel\w*)\s*")):
                for m in re.finditer(rx, text):
                    dt = parse_date(text[m.end():m.end() + 30])
                    ref = yb if kind == "b" else yd
                    if dt and dt["at"] < 8 and (ref is None or ref["y"] == dt["y"]):
                        snip = re.split(r"[,;()]", text[m.end() + dt["at"]:m.end() + 40])[0]
                        evs.append(dict(k=kind, t=(text[m.start():m.end() + dt["at"]] + snip).strip(" ,;:"), **_clean(dt)))
                        break
            for m in re.finditer(r"\b(?:vdala|vdávala|oženil|ženil|sňatek|svatb\w*)\b", text):   # „8. 6. 1920 se … vdala“
                win0 = max(0, m.start() - 40)
                cands = [(abs(x.start() + win0 - m.start()), x) for x in _DATE_FULL.finditer(text[win0:m.end() + 40])]
                cands += [(abs(x.start() + win0 - m.start()) + 5, x) for x in _DATE_Y.finditer(text[m.start():m.end() + 25])]
                if cands:
                    x = min(cands, key=lambda c: c[0])[1]
                    dt = parse_date(x.group(0))
                    evs.append(dict(k="m", t=text[max(0, m.start() - 20):m.end() + 30].strip(" ,;"), **_clean(dt)))
                    break
        rkeys = (p["records"] if p else [x["key"] for x in n.get("r", [])])
        for key in rkeys:
            dt = rec_date.get(key)
            r = recs.get(key)
            if not r:
                continue
            if not dt:
                if r["date"] and not re.search(r"stol", r["date"]):
                    unread.append(f"{n['n']}: zápis {key} – datum „{r['date']}“")
                continue
            same = next((e for e in evs if e["k"] in "bmd" and e["y"] == dt["y"] and e.get("m") == dt.get("m")
                         and e.get("d") == dt.get("d") and {"N": "b", "O": "m", "Z": "d"}.get(r["kind"]) == e["k"]), None)
            if same:   # zápis dokládá událost, kterou už máme z faktů – jen připojit odkaz
                same["r"] = key
                continue
            evs.append(dict(k="r", rk=r["kind"], t=r["title"], r=key, **dt))
        b = next((e for e in evs if e["k"] == "b"), None)
        d = next((e for e in evs if e["k"] == "d"), None)
        for fe, ye, what in ((b, yb, "narození"), (d, yd, "úmrtí")):
            if fe and ye and abs(fe["y"] - ye["y"]) > 1 and not {fe.get("q"), ye.get("q")} & {"před", "po", "mezi"}:
                odd.append(f"{n['n']}: {what} v poli y ({ye['y']}) a ve faktech ({fe['y']}) nesouhlasí")
        if not b and yb:
            b = dict(k="b", t=n.get("y", ""), **yb)
            if text or not p:   # příbuzný: narození jen z pole y
                evs.append(b)
        if not d and yd:
            d = dict(k="d", t=n.get("y", ""), **yd)
        if alive:
            evs.append(dict(k="f", t="žil(a) ještě " + str(alive["y"]), **alive))
        evs.sort(key=lambda e: (_ord(e), "bmrfd".index(e["k"])))
        dated = [e for e in evs if e.get("y")]
        if not dated and not b and not d:
            continue
        if d and d.get("q") != "před":   # zápisy po smrti (sňatek dítěte, „syn zemřelého …“) jen označit, rozpětí neprodlužují
            for e in dated:
                if e["k"] in "rf" and e["y"] > d["y"]:
                    e["pm"] = 1
        if b and b.get("q") not in ("před", "po"):   # zápisy o rodině z doby před narozením (sňatek rodičů, křest sourozence)
            for e in dated:
                if e["k"] == "r" and e["y"] < b["y"]:
                    e["pre"] = 1
            if b.get("q") not in ("asi", "snad"):
                early = [e for e in dated if e["k"] in "mf" and e["y"] < b["y"]]
                if early:
                    odd.append(f"{n['n']}: „{early[0]['t'][:60]}“ ({early[0]['y']}) je před narozením ({b['y']})")
        own = [e for e in dated if not e.get("pm") and not e.get("pre")]
        ys = [e["y"] for e in own] + [e["y2"] for e in own if e.get("y2")]
        item = dict(ev=evs)
        if b:
            item["b"] = {k: v for k, v in b.items() if k in ("y", "m", "d", "q", "y2")}
        if d:
            item["d"] = {k: v for k, v in d.items() if k in ("y", "m", "d", "q", "y2")}
        if ys:
            item["att"] = [min(ys), max(ys)]
        live = "Žijící" in (p["note"] if p else text) and not d
        if live:
            item["live"] = 1
        out[sid] = item
        # kontrola rozumnosti (jen výpis): úmrtí před narozením, události po úmrtí, nemožný věk
        if b and d and b.get("q") not in ("před", "po") and d.get("q") != "po" and d["y"] < b["y"]:
            odd.append(f"{n['n']}: úmrtí {d['y']} před narozením {b['y']}")
    # věk rodičů při narození dítěte
    for sid, item in out.items():
        cb = item.get("b")
        if not cb or cb.get("q") in ("před", "po"):
            continue
        for par in byid[sid].get("p", []):
            pb = out.get(par, {}).get("b")
            pd = out.get(par, {}).get("d")
            if pb and pb.get("q") not in ("před", "po"):
                age = cb["y"] - pb["y"]
                if age < 14 or age > (70 if byid[par].get("sex") == "M" else 50):
                    odd.append(f"{byid[par]['n']} → {byid[sid]['n']}: rodiči by bylo {age} let")
            if pd and pd.get("q") not in ("po",) and pd["y"] < cb["y"] - (1 if byid[par].get("sex") == "M" else 0):
                odd.append(f"{byid[par]['n']} († {pd['y']}) → {byid[sid]['n']} (* {cb['y']}): narození po úmrtí rodiče")
    return out, unread, odd


def main():
    ns = load_people()
    P, LINES, SIDE, ISSUES = ns["P"], ns["LINES"], ns["SIDE"], ns["ISSUES"]
    if 1 not in P:
        sys.exit("V data/osoby.py chybí výchozí osoba (číslo 1).")
    SAME = ns["SAME"]                       # alias Kekulé → kanonické Kekulé (předek v rodokmenu vícekrát)
    cfg = jload("web.json", {})
    login = cfg.get("prihlaseni") or {}
    if "--nasazeni" in sys.argv and not norm_answer(str(login.get("odpoved", ""))) and not login.get("otevreny"):
        if str(login.get("odpoved", "")).strip():
            sys.exit("CHYBA: odpověď na přihlašovací otázku musí obsahovat písmena nebo číslice z latinky "
                     "(azbuka a samotné symboly nejdou, diakritika nevadí). Zvolte s uživatelem jinou odpověď.")
        sys.exit("CHYBA: v data/web.json není odpověď na přihlašovací otázku – web by byl otevřený komukoli.\n"
                 "Nastavte prihlaseni.odpoved, nebo (jen když to opravdu chcete) prihlaseni.otevreny: true.")
    docs_cfg = jload("dokumenty.json", [])
    recs = {r["key"]: r for r in record_rows()}

    slugs, used = {}, set()
    for k in sorted(P):
        p = P[k]
        if placeholder(p) or k in SAME:
            continue
        yv = (p.get("y") or "").strip()
        ys = [] if yv.startswith(("?", "†")) else re.findall(r"\d{4}", yv)   # rok úmrtí do adresy nedávat
        s = slugify(p["n"] + (" " + ys[0] if ys else ""))
        if s in used or not s:
            s = f"{s}-{k}"
        used.add(s)
        slugs[k] = s
    for a, c in list(SAME.items()):
        if c not in slugs:   # hlavní osoba je zástupná (bez jména) nebo chybí – alias nemá kam ukazovat
            print(f"POZOR: SAME {a} -> {c} – osoba {c} je zástupná nebo chybí, alias vynechávám (oprav data/osoby.py)")
            del SAME[a]
            continue
        slugs[a] = slugs[c]
    aliases_of = {}
    for a, c in SAME.items():
        aliases_of.setdefault(c, []).append(a)

    def line_of(k):
        g = gen(k)
        return k >> (g - 3) if g >= 3 else None

    people = {}
    for k, p in sorted(P.items()):
        if k not in slugs or k in SAME:
            continue
        path, c = [], k
        while c >= 1:
            path.append(slugs.get(c))
            c //= 2
        people[slugs[k]] = dict(
            k=k, slug=slugs[k], name=p["n"], y=p.get("y", ""), years=years(p.get("y")), st=p.get("st", "unk"),
            status=STATUS.get(p.get("st"), ""), gen=gen(k), sex="M" if k == 1 and p.get("sex", "M") == "M" or k > 1 and k % 2 == 0 else "F",
            rel=relation(k), line=line_of(k), facts=p.get("f", []), note=p.get("note", ""), records=[r for r in p.get("r", []) if r in recs],
            father=slugs.get(2 * k), mother=slugs.get(2 * k + 1),
            fatherUnknown=(2 * k in P and placeholder(P[2 * k])), motherUnknown=(2 * k + 1 in P and placeholder(P[2 * k + 1])),
            child=slugs.get(k // 2) if k > 1 else None, spouse=slugs.get(k ^ 1) if k > 1 else None,
            family=None, ownFamily=None, path=path,
            side=[dict(name=s["n"], text=s.get("t", ""), records=[r for r in s.get("r", []) if r in recs]) for s in SIDE if s["k"] == k],
            docs=[dict(img=d["img"], caption=d.get("popis", "")) for d in docs_cfg if k in d.get("osoby", [])],
            children=[slugs[c] for c in [k // 2] + [a // 2 for a in aliases_of.get(k, [])] if k > 1 and c in slugs],
            also=[dict(k=a, rel=relation(a), line=line_of(a), child=slugs.get(a // 2)) for a in aliases_of.get(k, [])],
        )
        if aliases_of.get(k):
            for a in aliases_of[k]:
                people[slugs[k]]["records"] = list(dict.fromkeys(people[slugs[k]]["records"] + [r for r in P.get(a, {}).get("r", []) if r in recs]))
            people[slugs[k]]["facts"] = [f for f in people[slugs[k]]["facts"] if not f.startswith("TÁŽ OSOBA")]

    families = {}
    for k in sorted(P):
        f, m = 2 * k, 2 * k + 1
        if k not in slugs or k in SAME or (f not in slugs and m not in slugs):
            continue
        fs, ms = slugs.get(f), slugs.get(m)
        fid = "-a-".join(x for x in (fs, ms) if x) if fs and ms else (fs or ms) + "-rodina"
        surname = ((P[m]["n"].split() or [""])[-1] if m in P else "").strip("()?")   # i zástupná matka bez jména
        mfacts = [x for x in P.get(f, {}).get("f", []) + P.get(m, {}).get("f", []) if x.startswith("×")]
        marriage = [x for x in mfacts if surname and surname[:5] in x] or mfacts
        frec = P.get(f, {}).get("r", []) + P.get(m, {}).get("r", [])
        child_rec = [r for r in P[k].get("r", []) if r in recs and recs[r]["kind"] == "N"]
        rlist = [r for r in dict.fromkeys(frec) if r in recs and recs[r]["kind"] == "O"] + child_rec
        if fid in families:   # stejný pár potkán dvakrát (předek v rodokmenu vícekrát) – jedna rodina, víc dětí
            fam = families[fid]
            fam["children"].append(slugs[k])
            fam["records"] = list(dict.fromkeys(fam["records"] + rlist))
            fam["side"] += people[slugs[k]]["side"]
        else:
            families[fid] = dict(id=fid, father=fs, mother=ms, fatherUnknown=f in P and placeholder(P[f]),
                                 child=slugs[k], children=[slugs[k]], marriage=marriage, records=rlist,
                                 line=line_of(f) if f in P else line_of(m), gen=gen(f), side=list(people[slugs[k]]["side"]))
        people[slugs[k]]["family"] = fid
        for x in (fs, ms):
            if x:
                people[x]["ownFamily"] = fid

    refs = {}
    for s, p in people.items():
        for r in p["records"] + [r for e in p["side"] for r in e["records"]]:
            refs.setdefault(r, []).append(s)
    hl = jload("zvyrazneni.json", {})
    prep = jload("prepisy.json", {})
    records = []
    for key, r in recs.items():
        r = dict(r)
        r["boxes"] = hl.get(key, {}).get("boxes", [])
        tr = prep.get(key, {})
        r["orig"], r["cs"] = tr.get("orig", ""), tr.get("cs", "")
        r["kindName"] = KINDS.get(r["kind"], r["kind"])
        r["people"] = list(dict.fromkeys(refs.get(key, [])))
        records.append(r)

    lines = {}
    for k, (name, desc) in sorted(LINES.items()):
        if k not in LINE_COLORS:
            continue
        members = [(p["k"], p) for p in people.values() if p["line"] == k]
        members += [(a["k"], p) for p in people.values() for a in p["also"] if a["line"] == k]
        members.sort(key=lambda x: x[0])
        ls = slugify(name)
        if ls in lines:   # dva rody stejného jména (např. Novákové z obou stran) – jinak by jeden tiše zmizel
            print(f"POZOR: rody {lines[ls]['k']} a {k} mají stejný název „{name}“ – rozliš je v LINES (data/osoby.py)")
            ls = f"{ls}-{k}"
        lines[ls] = dict(k=k, slug=ls, name=name, desc=desc, color=LINE_COLORS[k],
                                    root=slugs.get(k), people=[p["slug"] for _, p in members],
                                    gens={p["slug"]: gen(kk) for kk, p in members})
    lines = {s: l for s, l in lines.items() if l["root"]}
    for p in people.values():
        p["lineSlug"] = next((l["slug"] for l in lines.values() if l["k"] == p["line"]), None)

    places = []
    for name, e in jload("mista.json", {}).items():
        if "lat" not in e:
            continue
        rx = re.compile(e.get("re") or re.escape(name))
        hits = [p for p in people.values() if zil_v(vlastni_text(p["facts"], p["sex"] == "M"), rx, cfg.get("mapa_fary") is True)]
        byline = {}
        for p in sorted(hits, key=lambda p: p["k"]):
            byline.setdefault(p["line"] or 0, []).append(p["slug"])
        if e.get("hypoteza"):
            byline = {e.get("rod", 0): []}
        if not byline:
            continue
        yrs = [int(y) for p in hits for y in re.findall(r"\b1[4-9]\d\d\b", p["y"] or "")]
        places.append(dict(name=name, lat=e["lat"], lon=e["lon"], lines=[dict(k=k, people=v) for k, v in sorted(byline.items())],
                           years=[min(yrs), max(yrs)] if yrs else None, hypothesis=bool(e.get("hypoteza"))))

    known = [p for p in people.values() if p["k"] > 1]
    stats = dict(ancestors=len(known), documented=sum(p["st"] == "doc" for p in known), records=len(records),
                 generations=max(p["gen"] for p in people.values()) + 1)
    hypotheses = [dict(line=h.get("rod"), title=h.get("nadpis", "Hypotéza"), text=h.get("text", ""),
                       items=[dict(name=x[0], text=x[1]) for x in h.get("polozky", [])
                              if isinstance(x, (tuple, list)) and len(x) == 2],
                       records=[r for r in h.get("zaznamy", []) if r in recs])
                  for h in ns["HYPOTEZY"] if isinstance(h, dict)]   # jiný zápis hlásí kontrola.py

    has_story = os.path.exists(os.path.join(DATA, "pribeh.md"))
    public_cfg = {k: v for k, v in cfg.items() if k != "prihlaseni"}
    public_cfg["maPribeh"] = has_story
    site = dict(config=public_cfg, places=places, root=slugs[1], aliases={a: slugs[a] for a in SAME}, people=people,
                families=families, records=records, lines=lines,
                issues=[dict(title=i, text="") if isinstance(i, str) else dict(title=i[0], text=i[1]) for i in ISSUES
                        if isinstance(i, str) or (isinstance(i, (tuple, list)) and len(i) == 2)],   # jiné hlásí kontrola.py
                stats=stats, hypotheses=hypotheses,
                docs=[dict(img=d["img"], caption=d.get("popis", ""), people=[slugs[k] for k in d.get("osoby", []) if k in slugs])
                      for d in docs_cfg if os.path.exists(os.path.join(VYREZY, d["img"] + ".jpg"))])

    write(os.path.join(WEB, "src", "data", "site.json"), json.dumps(site, ensure_ascii=False, indent=1))
    gen_dir = os.path.join(WEB, "src", "generated")
    tree = tree_data(P, ns["SIDE"], slugs, people, recs)
    write(os.path.join(gen_dir, "strom.json"), json.dumps(tree, ensure_ascii=False, separators=(",", ":")))
    places_rx = [(name, re.compile(e.get("re") or re.escape(name))) for name, e in jload("mista.json", {}).items()]
    cas, unread, odd = timeline_data(tree, people, recs, places_rx)
    hist = jload("historie.json", {})
    dejiny = [{k: v for k, v in e.items() if v not in ("", None, [])} for e in (hist.get("udalosti", []) if isinstance(hist, dict) else [])]
    def region(e):   # oblast obce pro dějinné události: sk / morava / cechy (podle kraje v odpovědi OpenStreetMap)
        t = " ".join(str(e.get(k, "")) for k in ("osm", "dotaz"))
        if re.search(r"Slovensk", t):
            return "sk"
        return "morava" if re.search(r"Jihomoravský|Olomoucký|Zlínský|Moravskoslezský", t) else "cechy"
    oblasti = {name: region(e) for name, e in jload("mista.json", {}).items()}
    write(os.path.join(gen_dir, "cas.json"), json.dumps(dict(osoby=cas, dejiny=dejiny, mista=oblasti), ensure_ascii=False, separators=(",", ":")))
    for msg in unread:
        print("ČAS: datum nepřečteno –", msg)
    for msg in odd:
        print("ČAS: zkontroluj –", msg)
    for src, dst in (("archivni_dotazy.md", "dotazy.md"), ("research_log.md", "denik.md"), ("zajimavosti.md", "zajimavosti.md")):
        path = os.path.join(DATA, src)
        text = open(path, encoding="utf-8-sig").read() if os.path.exists(path) else ""
        write(os.path.join(gen_dir, dst), strip_comments(re.sub(r"^# .*\n", "", text, count=1)))
    story = os.path.join(DATA, "pribeh.md")
    write(os.path.join(gen_dir, "pribeh.md"), strip_comments(open(story, encoding="utf-8-sig").read()) if has_story else "---\ntitle: Příběh\nlead: ''\n---\n")

    hrefs = os.path.join(gen_dir, "fan_hrefs.json")
    json.dump({k: f"/osoba/{s}/" for k, s in slugs.items()}, open(hrefs, "w", encoding="utf-8", newline="\n"))
    subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "fan_chart.py"),
                    os.path.join(gen_dir, "fan.svg"), "--web", hrefs], check=True, capture_output=True)

    gated = login_files(cfg)

    copied = 0
    # rámečky už nakreslené do public/zdroje (klíč → rámečky): překreslit jen snímky, jejichž rámečky se změnily.
    # Dřív se po každé změně data/zvyrazneni.json (každý ramecek.py) překreslovaly všechny plné snímky s rámečky
    # (stovky velkých skenů přes ImageMagick, export trval minuty). Evidence je mimo public/, na web nejde.
    nakresleno_json = os.path.join(WEB, ".ramecky_zdroju.json")
    try:
        nakresleno = json.load(open(nakresleno_json, encoding="utf-8"))
    except (OSError, ValueError):
        nakresleno = None
    if not isinstance(nakresleno, dict):
        nakresleno = None   # evidence chybí, je poškozená nebo cizí: první běh, rozhoduje čas změny zvyrazneni.json
    prvni_evidence = nakresleno is None
    nakresleno = nakresleno or {}
    zv = os.path.join(DATA, "zvyrazneni.json")
    hl_mtime = os.path.getmtime(zv) if os.path.exists(zv) else 0
    try:
        for sub, src_dir in (("img", VYREZY), ("zdroje", ZDROJE)):
            dst_dir = os.path.join(WEB, "public", sub)
            os.makedirs(dst_dir, exist_ok=True)
            for key in list(recs) + [d["img"] for d in docs_cfg] + ([cfg["uvod"]["foto"]] if cfg.get("uvod", {}).get("foto") else []):
                src = os.path.join(src_dir, key + ".jpg")
                dst = os.path.join(dst_dir, key + ".jpg")
                if not os.path.exists(src):
                    continue
                boxes = hl.get(key, {}).get("boxes", []) if sub == "zdroje" else []
                stale = not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)
                if sub == "zdroje" and not stale:
                    # bez evidence nevíme, co je nakresleno: jako dřív rozhoduje, zda se zvyrazneni.json změnilo po snímku
                    stale = (bool(boxes) and hl_mtime > os.path.getmtime(dst)) if prvni_evidence \
                        else nakresleno.get(key, []) != boxes
                if stale:
                    if not (sub == "zdroje" and boxes and draw_boxes(src, dst, boxes, os.path.join(VYREZY, key + ".jpg"))):
                        shutil.copy2(src, dst)
                    copied += 1
                if sub == "zdroje":
                    nakresleno[key] = boxes   # až po úspěšném nakreslení nebo zkopírování
    finally:   # i po pádu uložit, co už je hotové; zápis přes dočasný soubor, aby nezůstala půlka
        tmp = nakresleno_json + ".tmp"
        write(tmp, json.dumps(nakresleno, ensure_ascii=False, sort_keys=True))
        os.replace(tmp, nakresleno_json)
    print(f"{len(people)} osob, {len(families)} rodin, {len(records)} zápisů, {len(lines)} rodů, {len(places)} míst; "
          f"zkopírováno {copied} obrázků; přihlášení {'zapnuté' if gated else 'VYPNUTÉ (web je otevřený)'}")

    # odkazy v textech, které nikam nevedou (adresa osoby se změní třeba doplněním roku narození: jan-novak → jan-novak-1798)
    targets = dict(osoba=people, zdroj=recs, rod=lines, rodina=families)
    texts = {f: open(os.path.join(gen_dir, f), encoding="utf-8").read() for f in ("pribeh.md", "zajimavosti.md")}
    texts["web.json"] = json.dumps(cfg, ensure_ascii=False)
    texts["osoby.py (hypotézy)"] = json.dumps(hypotheses, ensure_ascii=False)
    broken = [(f, m.group(0)) for f, t in texts.items()
              for m in re.finditer(r"/(osoba|zdroj|rod|rodina)/([^/\s)\"'#?<>\]]+)", t) if m.group(2) not in targets[m.group(1)]]
    for f, link in dict.fromkeys(broken):
        print(f"POZOR: nefunkční odkaz {link}/ v {f} – oprav ho (adresy stránek jsou ve web/src/data/site.json)")


if __name__ == "__main__":
    main()
