#!/usr/bin/env python3
"""Export dát rodokmeňa (data/*) do webu v priečinku web/.

Číta data/osoby.py, data/zaznamy.json, data/svazky.json, data/prepisy.json, data/zvyrazneni.json,
data/mista.json, data/web.json, data/dokumenty.json a markdownové poznámky. Zapisuje
web/src/data/site.json, web/src/generated/*, web/public/{img,zdroje}, web/public/prihlaseni.html,
web/nginx.conf a web/netlify/edge-functions/brana.js.

Ochrana žijúcich (tools/zijuci.py, reference/soukromi.md): podľa web.json „ochrana_zijucich“; jednorazovo --ochrana=plna|vyberova|vypnuta.

Spúšťa sa z web/ príkazom `npm run data` (alebo priamo `python3 -I tools/export_web.py`, na Windows `python -I -X utf8 …`).
"""
# UTF-8 výstup aj na Windows (konzola je cp1252) – doplnené pri migrácii na Windows 8. 12. 2026
import sys as _sys_utf8
for _stream in (_sys_utf8.stdout, _sys_utf8.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass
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
STATUS = {"doc": "doložené matrikou", "prob": "pravdepodobné", "fam": "údaj od rodiny",
          "mh": "len z cudzieho rodokmeňa", "unk": "neznáme"}
KINDS = {"N": "krst / narodenie", "O": "sobáš", "Z": "úmrtie", "I": "register", "S": "sčítanie ľudu", "J": "iný prameň"}
NEUVEDENY = ("otec neuveden", "matka neuvedena", "matka neuvedená")   # zástupný rodič (otec neuvedený – nemanželské dieťa)
TA_ISTA = ("TÁŽ OSOBA", "TÁ ISTÁ OSOBA")   # fakt aliasu (SAME) – na webe sa vynechá
sys.path.insert(0, TOOLS)
from vitalne import vitalne   # horní část stránky osoby: narození, sňatky, úmrtí (datum a místo) – ck-pedigree
from cisty_text import cisti, cisti_prepis, nacitaj_mena   # texty na webu bez stop práce (deník #, čteno mnou, OPRAVA …)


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
            summary=cisti(z.get("shrnuti", "")), scan=z.get("snimek", ""),
            archive=cisti_prepis(sv.get("archiv", "")), volume=cisti_prepis(sv.get("svazek", "")), vdesc=cisti_prepis(sv.get("popis", "")),
            portal=sv.get("portal", "archivu"), url=z.get("odkaz") or sv.get("url", ""),
            img=os.path.exists(os.path.join(VYREZY, key + ".jpg")),
            full=os.path.exists(os.path.join(ZDROJE, key + ".jpg")),
        ))
    return rows


def strip_comments(md):
    """Poznámky <!-- … --> v markdowne sú pre Clauda, nie pre web."""
    return re.sub(r"<!--.*?-->\n?", "", md, flags=re.S)


def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def norm_answer(text):
    """Rovnaká normalizácia ako v prihlaseni.html: bez diakritiky, malé písmená, len a-z0-9."""
    t = unicodedata.normalize("NFD", text)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]", "", t)



def answer_list(login):
    """Odpoveď môže byť text, alebo zoznam prijatých tvarov (["Alík", "Alik", "pes Alík"]); vracia normalizované
    neprázdne odpovede bez duplicít (ck-pedigree)."""
    raw = login.get("odpoved", "")
    raw = raw if isinstance(raw, list) else [raw]
    out = []
    for a in raw:
        n = norm_answer(str(a))   # i číslo („1923“ bez uvozovek)
        if n and n not in out:
            out.append(n)
    return out


def tvar(n, jeden, dva_styri, pat):
    """Slovenský tvar podľa počtu: 1 osoba, 2–4 osoby, 5 (a 0) osôb."""
    return jeden if n == 1 else dva_styri if 2 <= n <= 4 else pat


def years(y):
    """Roky pri mene na webe („1801–1850“, „† pred 1743“, „žil 1921“); rozumie „před“ aj „pred“."""
    y = (y or "").strip()
    pred = "před" in y or "pred" in y
    ys = re.findall(r"\d{4}", y)
    if not ys:
        return ""
    approx = "≈" if re.match(r"^(asi|≈)", y) else ""
    head, dash, tail = y.partition("–")
    if y.startswith(("?", "†")) or (dash and not re.search(r"\d", head)) or re.match(r"po\b", y):
        # neznámé narození: ukázat jen úmrtí („? – před 1743“ → „† před 1743“, „– po 1921“ → „žil 1921“)
        if re.search(r"\bpo\b", tail or y):
            return "žil " + ys[-1]
        return "† " + ("pred " if pred else "") + ys[-1]
    if y.startswith("*"):
        return "* " + ys[0]
    if len(ys) == 1:
        return approx + ys[0]
    second = "?" if ("před" in tail or "pred" in tail) else ("po " if re.search(r"\bpo\b", tail) else "") + \
        ("≈" if re.search(r"(asi|≈)", tail) else "") + ys[-1]
    return f"{approx}{ys[0]}–{second}"


def gen(k):
    return k.bit_length() - 1


def relation(k):
    g, male = gen(k), (k % 2 == 0)
    if g == 0:
        return "východisková osoba rodokmeňa"
    if g == 1:
        return "otec" if male else "matka"
    base = "dedo" if male else "babka"
    if g <= 5:
        return "pra" * (g - 2) + base
    return f"{'predok' if male else 'predkyňa'} v {g}. generácii ({'pra' * (g - 2)}{base})"


def placeholder(p):
    return p["n"].startswith(NEUVEDENY) or p["n"] in ("", "?")


def magick_bin():   # ImageMagick 7 (magick), jinak 6 (convert) – ten ale ne na Windows, tam je convert.exe jiný program
    return shutil.which("magick") or (os.name != "nt" and shutil.which("convert")) or None


def size(path):
    w, h = subprocess.run([magick_bin(), path + "[0]", "-format", "%w %h", "info:"],
                          capture_output=True, text=True, check=True).stdout.split()
    return int(w), int(h)


def draw_boxes(src, dst, boxes, small):
    """Kópia výrezu v plnom rozlíšení s nakreslenými rámčekmi (ak má rovnaký pomer strán ako webový výrez,
    na ktorom sa rámčeky merali). Vracia False, potom sa kopíruje bez rámčekov."""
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
    """Prihlasovacia brána: otázka na webe, na serveri (nginx aj Netlify) len odtlačok odpovede (SHA-256).
    Rovnaký odtlačok vypočíta prihlasovacia stránka a uloží ho do cookie – samotná odpoveď sa nikam neukladá."""
    login = cfg.get("prihlaseni") or {}
    answers = answer_list(login)
    answer = bool(answers)
    tpl = open(os.path.join(WEB, "prihlaseni.sablona.html"), encoding="utf-8").read()
    if "rodokmen:" not in tpl:   # stará šablona (do 0.4.0) ukládá do cookie odpověď – s novou bránou by se nikdo nepřihlásil
        sys.exit("CHYBA: web/ má starú šablónu prihlásenia. Aktualizuj projekt: python3 -I <skill>/tools/novy_projekt.py <priečinok projektu>")
    contact = cfg.get("kontakt") or {}
    hint = ""
    if contact.get("email"):
        hint = (f'Neviete odpoveď? Napíšte {html.escape(contact.get("jmeno", ""))} na '
                f'<a href="mailto:{html.escape(contact["email"])}">{html.escape(contact["email"])}</a>.')
    page = (tpl.replace("{{NAZEV}}", html.escape(cfg.get("nazev", "Rodokmeň")))
               .replace("{{UVOD}}", html.escape(login.get("uvod", "Tento web je len pre rodinu a príbuzných.")))
               .replace("{{OTAZKA}}", html.escape(login.get("otazka", "Odpoveď na rodinnú otázku")))
               .replace("{{NAPOVEDA}}", hint))
    write(os.path.join(WEB, "public", "prihlaseni.html"), page)

    edge = os.path.join(WEB, "netlify", "edge-functions", "brana.js")
    if answer:
        digests = [hashlib.sha256(("rodokmen:" + a).encode()).hexdigest() for a in answers]
        nginx_map = "\n".join(f'  "{d}" 1;' for d in digests)
        brana = open(os.path.join(WEB, "netlify", "brana.sablona.js"), encoding="utf-8").read()
        write(edge, brana.replace("{{HASHES}}", json.dumps(digests)).replace("{{HASH}}", digests[0]))   # {{HASH}} = starší projekt
    else:   # bez přihlášení – web je otevřený
        nginx_map = "  default 1;"
        if os.path.exists(edge):
            os.remove(edge)
    ht = os.path.join(WEB, "public", ".htaccess")
    if answer and os.path.exists(os.path.join(WEB, "htaccess.sablona")):   # Apache (FTP hosting, npm run nasadit-ftp)
        cond = ("  RewriteCond %{REQUEST_URI} !^/prihlaseni\\.html$\n"
                "  RewriteCond %{HTTP_COOKIE} !(^|;\\s*)rodokmen=(" + "|".join(digests) + ")(;|$)\n"
                "  RewriteRule ^ - [R=401,L]")   # bez správné cookie přihlašovací stránka se stavem 401
        write(ht, open(os.path.join(WEB, "htaccess.sablona"), encoding="utf-8").read().replace("{{PODMINKY}}", cond))
    elif os.path.exists(ht):
        os.remove(ht)
    nginx = open(os.path.join(WEB, "nginx.sablona.conf"), encoding="utf-8").read()
    if not answer:   # otevřený web: default 0 v mapě přihlášení nahradí default 1 (dva default nginx odmítne)
        nginx = re.sub(r"(map \$cookie_rodokmen \$rodokmen_ok \{.*?)\n *default 0;", r"\1", nginx, count=1, flags=re.S)
    nginx = nginx.replace("{{ODPOVED}}", nginx_map)
    write(os.path.join(WEB, "nginx.conf"), nginx)
    cloudflare_files(cfg, digests if answer else [])
    return bool(answer)


def cloudflare_files(cfg, digests):
    """Brána pre Cloudflare (web/cloudflare/worker.js) a web/wrangler.jsonc pre `npm run nasadit-cloudflare`."""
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
            sys.exit(f"CHYBA: cloudflare.{pole} v data/web.json „{hodnota}“ sa nedá použiť – len malé písmená bez diakritiky, "
                     f"číslice a pomlčky (najviac 50 znakov), napr. „{priklad}“.")
    web_nazev = (cf.get("web") or "").strip() or "rodokmen"
    worker = (open(tpl, encoding="utf-8").read().replace("{{HASHES}}", json.dumps(digests))
              .replace("{{HASH}}", digests[0] if digests else "")   # starší šablóna s jednou odpoveďou
              .replace("{{OTEVRENY}}", "false" if digests else "true"))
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
          "// Vyrába tools/export_web.py – ručne neupravovať. Nasadenie: npm run nasadit-cloudflare.\n"
          + json.dumps(wrangler, ensure_ascii=False, indent=2) + "\n")


def main():
    ns = load_people()
    P, LINES, SIDE, ISSUES = ns["P"], ns["LINES"], ns["SIDE"], ns["ISSUES"]
    if 1 not in P:
        sys.exit("V data/osoby.py chýba východisková osoba (číslo 1).")
    SAME = ns["SAME"]                       # alias Kekulé → kanonické Kekulé (předek v rodokmenu vícekrát)
    nacitaj_mena(P, SIDE, jload("mista.json", {}).keys())   # vlastní jména pro čištění textů (cisty_text.py)
    cfg = jload("web.json", {})
    login = cfg.get("prihlaseni") or {}
    if "--nasazeni" in sys.argv and not answer_list(login) and not login.get("otevreny"):
        if (any(str(a).strip() for a in login["odpoved"]) if isinstance(login.get("odpoved"), list)
                else str(login.get("odpoved", "")).strip()):
            sys.exit("CHYBA: odpoveď na prihlasovaciu otázku musí obsahovať písmená alebo číslice z latinky "
                     "(azbuka a samotné symboly nejdú, diakritika nevadí). Zvoľ s používateľom inú odpoveď.")
        sys.exit("CHYBA: v data/web.json nie je odpoveď na prihlasovaciu otázku – web by bol otvorený komukoľvek.\n"
                 "Nastav prihlaseni.odpoved, alebo (len keď to naozaj chcete) prihlaseni.otevreny: true.")
    docs_cfg = jload("dokumenty.json", [])
    recs = {r["key"]: r for r in record_rows()}
    # Ochrana žijúcich: chránená osoba len s menom a rokom; zápisy a fotky len chránených osôb vypadnú.
    # Režim z web.json „ochrana_zijucich“, jednorazovo --ochrana=plna|vyberova|vypnuta. Zlé nastavenie = stop.
    import zijuci
    ochrana = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--ochrana=")), None)
    if "--ochrana" in sys.argv:   # „--ochrana plna“ s medzerou by sa potichu ignorovalo a platilo by nastavenie z web.json
        sys.exit("CHYBA: režim ochrany píš s rovná sa: --ochrana=plna | --ochrana=vyberova | --ochrana=vypnuta")
    otvoreny = zijuci.otvoreny_bez_ochrany(cfg, ochrana)
    if otvoreny and "--nasazeni" in sys.argv:
        sys.exit(f"CHYBA: {otvoreny}")
    try:
        P, SIDE, docs_cfg, recs, ochr = zijuci.ocisti_web(P, SIDE, docs_cfg, recs, ns["HYPOTEZY"], cfg, SAME, ochrana)
    except ValueError as e:
        sys.exit(f"CHYBA: {e}")
    if ochr["osoby"]:
        print(f"ochrana žijúcich ({ochr['rezim']}): {len(ochr['osoby'])} osôb len s menom a rokom, vyradené zápisy "
              f"{len(ochr['zapisy'])}, fotky {len(ochr['fotky'])} – voľný text (denník, príbeh…) ochrana neprepisuje, "
              f"zoznam výskytov: kontrola.py --zijuci")
        if ochr["zapisy_spolocne"]:
            print("  z toho zápisy z posledných 100 rokov (alebo bez roku), ktoré chránená osoba cituje spolu s inými: "
                  + ", ".join(ochr["zapisy_spolocne"]))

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
            print(f"POZOR: SAME {a} -> {c} – osoba {c} je zástupná alebo chýba, alias vynechávam (oprav data/osoby.py)")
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
            k=k, slug=slugs[k], name=p["n"], cz=p.get("cz", ""), variants=p.get("varianty", []), y=p.get("y", ""), years=years(p.get("y")), st=p.get("st", "unk"),
            status=STATUS.get(p.get("st"), ""), gen=gen(k), sex="M" if k == 1 and p.get("sex", "M") == "M" or k > 1 and k % 2 == 0 else "F",
            rel=relation(k), line=line_of(k), facts=[cisti(x) for x in p.get("f", [])], top=vitalne(p, k, P)[0],
            summary=cisti(p.get("souhrn", "")), details=[cisti(x) for x in vitalne(p, k, P)[1]],
            note=cisti(p["note"]) if isinstance(p.get("note"), str) else [(cisti(h), [cisti(x) for x in t] if isinstance(t, (list, tuple)) else cisti(t)) for h, t in (p.get("note") or [])],
            records=[r for r in p.get("r", []) if r in recs],
            father=slugs.get(2 * k), mother=slugs.get(2 * k + 1),
            fatherUnknown=(2 * k in P and placeholder(P[2 * k])), motherUnknown=(2 * k + 1 in P and placeholder(P[2 * k + 1])),
            child=slugs.get(k // 2) if k > 1 else None, spouse=slugs.get(k ^ 1) if k > 1 else None,
            family=None, ownFamily=None, path=path,
            side=[dict(name=s["n"], text=cisti(s.get("t", "")), records=[r for r in s.get("r", []) if r in recs]) for s in SIDE if s["k"] == k],
            docs=[dict(img=d["img"], caption=cisti(d.get("popis", ""))) for d in docs_cfg if k in d.get("osoby", [])],
            children=[slugs[c] for c in [k // 2] + [a // 2 for a in aliases_of.get(k, [])] if k > 1 and c in slugs],
            also=[dict(k=a, rel=relation(a), line=line_of(a), child=slugs.get(a // 2)) for a in aliases_of.get(k, [])],
        )
        if aliases_of.get(k):
            for a in aliases_of[k]:
                people[slugs[k]]["records"] = list(dict.fromkeys(people[slugs[k]]["records"] + [r for r in P.get(a, {}).get("r", []) if r in recs]))
            people[slugs[k]]["facts"] = [f for f in people[slugs[k]]["facts"] if not f.startswith(TA_ISTA)]

    families = {}
    for k in sorted(P):
        f, m = 2 * k, 2 * k + 1
        if k not in slugs or k in SAME or (f not in slugs and m not in slugs):
            continue
        fs, ms = slugs.get(f), slugs.get(m)
        fid = "-a-".join(x for x in (fs, ms) if x) if fs and ms else (fs or ms) + "-rodina"
        surname = ((P[m]["n"].split() or [""])[-1] if m in P else "").strip("()?")   # i zástupná matka bez jména
        mfacts = [cisti(x) for x in P.get(f, {}).get("f", []) + P.get(m, {}).get("f", []) if x.startswith("×")]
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
        r["orig"], r["cs"] = cisti_prepis(tr.get("orig", "")), cisti_prepis(tr.get("cs", ""))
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
            print(f"POZOR: rody {lines[ls]['k']} a {k} majú rovnaký názov „{name}“ – rozlíš ich v LINES (data/osoby.py)")
            ls = f"{ls}-{k}"
        lines[ls] = dict(k=k, slug=ls, name=name, desc=desc.split("\n\n")[0], more=desc.split("\n\n")[1:], color=LINE_COLORS[k],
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
        hits = [p for p in people.values() if rx.search(" ".join(p["facts"]))]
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
    hypotheses = [dict(line=h.get("rod"), title=cisti(h.get("nadpis", "Hypotéza")), text=cisti(h.get("text", "")),
                       items=[dict(name=cisti(x[0]), text=cisti(x[1])) for x in h.get("polozky", [])
                              if isinstance(x, (tuple, list)) and len(x) == 2],
                       records=[r for r in h.get("zaznamy", []) if r in recs])
                  for h in ns["HYPOTEZY"] if isinstance(h, dict)]   # jiný zápis hlásí kontrola.py

    has_story = os.path.exists(os.path.join(DATA, "pribeh.md"))
    public_cfg = {k: v for k, v in cfg.items() if k != "prihlaseni"}
    public_cfg["maPribeh"] = has_story
    site = dict(config=public_cfg, places=places, root=slugs[1], aliases={a: slugs[a] for a in SAME}, people=people,
                families=families, records=records, lines=lines,
                issues=[dict(title=cisti(i), text="") if isinstance(i, str) else dict(title=cisti(i[0]), text=cisti(i[1])) for i in ISSUES
                        if isinstance(i, str) or (isinstance(i, (tuple, list)) and len(i) == 2)],   # jiné hlásí kontrola.py
                stats=stats, hypotheses=hypotheses,
                docs=[dict(img=d["img"], caption=cisti(d.get("popis", "")), people=[slugs[k] for k in d.get("osoby", []) if k in slugs])
                      for d in docs_cfg if os.path.exists(os.path.join(VYREZY, d["img"] + ".jpg"))])

    write(os.path.join(WEB, "src", "data", "site.json"), json.dumps(site, ensure_ascii=False, indent=1))
    gen_dir = os.path.join(WEB, "src", "generated")
    for src, dst in (("archivni_dotazy.md", "dotazy.md"), ("research_log.md", "denik.md"), ("zajimavosti.md", "zajimavosti.md")):
        path = os.path.join(DATA, src)
        text = open(path, encoding="utf-8-sig").read() if os.path.exists(path) else ""
        write(os.path.join(gen_dir, dst), strip_comments(re.sub(r"^# .*\n", "", text, count=1)))
    story = os.path.join(DATA, "pribeh.md")
    write(os.path.join(gen_dir, "pribeh.md"), strip_comments(open(story, encoding="utf-8-sig").read()) if has_story else "---\ntitle: Príbeh\nlead: ''\n---\n")

    hrefs = os.path.join(gen_dir, "fan_hrefs.json")
    json.dump({k: f"/osoba/{s}/" for k, s in slugs.items()}, open(hrefs, "w", encoding="utf-8", newline="\n"))
    subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "fan_chart.py"),
                    os.path.join(gen_dir, "fan.svg"), "--web", hrefs], check=True, capture_output=True)

    gated = login_files(cfg)

    # web/public/img a web/public/zdroje vyrába len tento export: obrázok, ktorý už na web nepatrí (chránená osoba,
    # zápis alebo fotka zmazaná z dát), sa musí zmazať aj tu – inak ostane v dist/ a na serveri
    patri = set(recs) | {d["img"] for d in docs_cfg} | ({cfg["uvod"]["foto"]} if cfg.get("uvod", {}).get("foto") else set())
    zmazane = 0
    for sub in ("img", "zdroje"):
        dst_dir = os.path.join(WEB, "public", sub)
        for f in (os.listdir(dst_dir) if os.path.isdir(dst_dir) else []):
            if f.lower().endswith(".jpg") and f[:-4] not in patri:
                os.remove(os.path.join(dst_dir, f))
                zmazane += 1
    if zmazane:
        print(f"zmazané obrázky, ktoré už na web nepatria: {zmazane} (web/public/img, web/public/zdroje)")

    copied = 0
    zv = os.path.join(DATA, "zvyrazneni.json")
    hl_mtime = os.path.getmtime(zv) if os.path.exists(zv) else 0
    for sub, src_dir in (("img", VYREZY), ("zdroje", ZDROJE)):
        dst_dir = os.path.join(WEB, "public", sub)
        os.makedirs(dst_dir, exist_ok=True)
        for key in list(recs) + [d["img"] for d in docs_cfg] + ([cfg["uvod"]["foto"]] if cfg.get("uvod", {}).get("foto") else []):
            src = os.path.join(src_dir, key + ".jpg")
            dst = os.path.join(dst_dir, key + ".jpg")
            if not os.path.exists(src):
                continue
            boxes = hl.get(key, {}).get("boxes", [])
            stale = not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst) \
                or (sub == "zdroje" and boxes and hl_mtime > os.path.getmtime(dst))
            if not stale:
                continue
            if sub == "zdroje" and boxes and draw_boxes(src, dst, boxes, os.path.join(VYREZY, key + ".jpg")):
                copied += 1
                continue
            shutil.copy2(src, dst)
            copied += 1
    print(f"{len(people)} {tvar(len(people), 'osoba', 'osoby', 'osôb')}, {len(families)} {tvar(len(families), 'rodina', 'rodiny', 'rodín')}, "
          f"{len(records)} {tvar(len(records), 'zápis', 'zápisy', 'zápisov')}, {len(lines)} {tvar(len(lines), 'rod', 'rody', 'rodov')}, "
          f"{len(places)} {tvar(len(places), 'miesto', 'miesta', 'miest')}; skopírované obrázky: {copied}; "
          f"prihlásenie {'zapnuté' if gated else 'VYPNUTÉ (web je otvorený)'}")

    # odkazy v textech, které nikam nevedou (adresa osoby se změní třeba doplněním roku narození: jan-novak → jan-novak-1798)
    targets = dict(osoba=people, zdroj=recs, rod=lines, rodina=families)
    texts = {f: open(os.path.join(gen_dir, f), encoding="utf-8").read() for f in ("pribeh.md", "zajimavosti.md")}
    texts["web.json"] = json.dumps(cfg, ensure_ascii=False)
    texts["osoby.py (hypotézy)"] = json.dumps(hypotheses, ensure_ascii=False)
    broken = [(f, m.group(0)) for f, t in texts.items()
              for m in re.finditer(r"/(osoba|zdroj|rod|rodina)/([^/\s)\"'#?<>\]]+)", t) if m.group(2) not in targets[m.group(1)]]
    for f, link in dict.fromkeys(broken):
        print(f"POZOR: nefunkčný odkaz {link}/ v {f} – oprav ho (adresy stránok sú vo web/src/data/site.json)")


if __name__ == "__main__":
    main()
