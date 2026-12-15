#!/usr/bin/env python3
"""Kontrola konzistencie dát rodokmeňa. Spúšťaj po každej väčšej zmene a pred stavbou webu.

Použitie: kontrola.py [--obrazky]
Vypíše CHYBY (rozbijú web alebo sú vecne zlé) a UPOZORNENIA (niečo chýba, doplniť).
Návratový kód 1, ak sú chyby.
Chýbajúce výrezy a rámčeky vypíše súhrnne podľa archívu (s radou, ako výrez urobiť); zápisy, pri ktorých
výrez ide urobiť hneď (ARON, Porta fontium, Matricula, iné), vypíše menom.
  --obrazky   vypíše každý zápis bez výrezu alebo rámčeka zvlášť
  --zijuci    vypíše chránené, nejasné a bočné osoby bez roku (ochrana žijúcich, tools/zijuci.py)
Ďalšie kontroly (duplicitné čísla, veky, rodič na zlom mieste, istota spojenia): tools/kontrola_plus.py
"""
# UTF-8 výstup aj na Windows (konzola je cp1252) – doplnené pri migrácii na Windows 8. 12. 2026
import sys as _sys_utf8
for _stream in (_sys_utf8.stdout, _sys_utf8.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass
import datetime, json, os, re, sys, unicodedata
if sys.argv[1:2] in (["-h"], ["--help"]):   # nápověda místo pádu
    sys.exit(__doc__.strip())
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


# Prepínače: preklep sa nesmie potichu ignorovať (napr. --zijici z ged_export.py = --zijuci tu)
_ALIAS = {"--zijici": "--zijuci", "--zivi": "--zijuci", "--obrázky": "--obrazky"}
sys.argv = [sys.argv[0]] + [_ALIAS.get(a, a) for a in sys.argv[1:]]
_nezname = [a for a in sys.argv[1:] if a not in ("--obrazky", "--zijuci")]
if _nezname:
    sys.exit(f"kontrola.py: neznámy prepínač {' '.join(_nezname)} – povolené sú --zijuci, --obrazky (--help)")
OBRAZKY = "--obrazky" in sys.argv
# Kde a jak výřez udělat – podle archivu zápisu (podmínky archivů viz reference/portaly.md)
RADA_ARCHIV = {
    "MZA": "MZA – výrez len zo snímky obrazovky v prehliadači",
    "FamilySearch": "FamilySearch – výrez zo snímky obrazovky v prehliadači",
    "ZA Opava": "ZA Opava – výrez zo snímky obrazovky v prehliadači",
    "SOA Třeboň": "SOA Třeboň (DigiArchiv) – výrez len zo snímky, ktorú exportuje používateľ (tools/trebon_rucne.py)",
    "SOA Praha (eBadatelna)": "SOA Praha (eBadatelna) – výrez zo snímky uloženej z prehliadača (tools/ebadatelna.py)",
}
VYPSAT_JMENEM = ("ARON (SOA Zámrsk)", "Porta fontium", "Matricula", "iné")   # výřez jde udělat hned nástrojem
# zástupný rodič bez mena v dátach – staršie zápisy po česky, nové po slovensky
ZASTUPNY = ("otec neuveden", "matka neuvedena", "otec neuvedený", "matka neuvedená")


def pocet(n, jeden, dva, pat):
    """Číslo so slovenským tvarom podstatného mena: 1 / 2–4 / 0 a 5+ (pocet(3, "osoba", "osoby", "osôb"))."""
    return f"{n} {jeden if n == 1 else dva if 2 <= n <= 4 else pat}"


def archiv_zapisu(z, svazky):
    """Archív zápisu podľa odkazu a zväzku – kvôli výrezom (kde a ako snímku uložiť)."""
    u = (z.get("odkaz") or "") + " " + json.dumps(svazky.get(z.get("svazek", ""), {}), ensure_ascii=False)
    for znak, nazev in (("digi.ceskearchivy.cz", "SOA Třeboň"), ("Třeboň", "SOA Třeboň"), ("mza.cz", "MZA"),
                        ("familysearch", "FamilySearch"), ("matricula", "Matricula"),
                        ("vychodoceskearchivy", "ARON (SOA Zámrsk)"), ("portafontium", "Porta fontium"),
                        ("digi.archives.cz", "ZA Opava"), ("soapraha", "SOA Praha (eBadatelna)")):
        if znak.lower() in u.lower():
            return nazev
    return "iné"


def trebon_seznam():
    """Zoznam snímok na stiahnutie z DigiArchivu (tools/trebon_rucne.py): [(číslo, stiahnutá?, vzory kľúčov, kniha,
    snímky)]; bez nástroja None."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import trebon_rucne
        radky, _ = trebon_rucne.nacitaj_zoznam()
        mame = trebon_rucne.subory_v_cieli()
    except Exception:  # noqa: BLE001 – bez nástroje nebo seznamu jen obecná rada
        return None
    vys = []
    for r in radky:
        vzory = []
        for tok in re.findall(r"`([a-z0-9_*/]+)`", " ".join((r["zapis"], r["preco"], r["stav"]))):   # `klic`, `obec_krest_*_1897/1898`
            zaklad, *alt = tok.split("/")
            vzory.append(zaklad)
            vzory += [zaklad[:len(zaklad) - len(a)] + a for a in alt
                      if a and zaklad.endswith(tuple("0123456789")) and len(a) <= len(zaklad)]
        rx = [re.compile("^" + re.escape(v).replace(r"\*", "[a-z0-9_]+") + "$") for v in vzory]
        stazeny = any((r["kniha"], s) in mame for s in r["snimky"])
        vys.append((r["cislo"], stazeny, rx, r["kniha"], set(r["snimky"])))
    return vys


def najdi_v_seznamu(z, radky):
    """Riadok zoznamu na stiahnutie, ktorého sa zápis týka (podľa kľúča, inak podľa knihy a snímky v odkaze)."""
    k = z.get("klic", "")
    for r in radky:
        if any(x.match(k) for x in r[2]):
            return r
    m = re.search(r"digi\.ceskearchivy\.cz/(?:DA\?[^ ]*id=)?(\d{4,})(?:/|&page=)(\d+)", z.get("odkaz") or "")
    if m:
        for r in radky:
            if r[3] == m.group(1) and ({int(m.group(2)), z.get("snimek")} & r[4]):
                return r
    return None


def obrazky_souhrn(bez_vyrezu, bez_ramecku, svazky, warn):
    """Chýbajúce výrezy a rámčeky súhrnne podľa archívu; kde výrez ide urobiť hneď, vypíše zápisy menom.
    SOA Třeboň podľa zoznamu na stiahnutie: čaká na snímku od používateľa / stiahnutá, výrez ešte nie je / mimo zoznamu."""
    skup, seznam = {}, None
    for z in bez_vyrezu:
        a = archiv_zapisu(z, svazky)
        if a == "SOA Třeboň":
            seznam = trebon_seznam() if seznam is None else seznam
        if a == "SOA Třeboň" and seznam:
            r = najdi_v_seznamu(z, seznam)
            if r is None:
                a = "SOA Třeboň – nie je v zozname na stiahnutie (tools/trebon_rucne.py pridaj, keď je výrez potrebný)"
            elif r[1]:
                a = f"SOA Třeboň – snímka stiahnutá (zoznam č. {r[0]}), výrez ešte nie je → urobiť výrez"
            else:
                a = "SOA Třeboň – čaká na snímku od používateľa (tools/trebon_rucne.py zoznam --otvor)"
        skup.setdefault(RADA_ARCHIV.get(a, a), []).append(z.get("klic", "?"))
    if bez_vyrezu:
        warn.append(f"chýba výrez pri {pocet(len(bez_vyrezu), 'zápise', 'zápisoch', 'zápisoch')} – podľa archívu"
                    + ("" if OBRAZKY else " (po zápisoch: kontrola.py --obrazky)") + ":")
        for a in sorted(skup, key=lambda s: (s not in VYPSAT_JMENEM and "urobiť výrez" not in s, s)):
            kl = skup[a]
            podrobne = OBRAZKY or a in VYPSAT_JMENEM or len(kl) <= 3 or "urobiť výrez" in a
            warn.append(f"  · {a}: {len(kl)}" + (": " + ", ".join(kl) if podrobne else ""))
    if bez_ramecku:
        warn.append(f"chýba rámček pri {pocet(len(bez_ramecku), 'zápise', 'zápisoch', 'zápisoch')} s výrezom (tools/ramecek.py)"
                    + (": " + ", ".join(z.get("klic", "?") for z in bez_ramecku) if OBRAZKY or len(bez_ramecku) <= 3
                       else " – zoznam: kontrola.py --obrazky"))


def note_text(n):
    """Poznámka osoby: reťazec, alebo zoznam oddielov [(nadpis, text | [odrážky]), ...] -> obyčajný text."""
    if isinstance(n, str) or not n:
        return n or ""
    return " ".join(h + ": " + (" ".join(x) if isinstance(x, (list, tuple)) else x) for h, x in n)


def jload(name, default):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding="utf-8-sig")) if os.path.exists(p) else default


_SLOVO = "[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽÄÖÜĽĹŔÔ][a-záčďéěíňóřšťúůýžäöüßľĺŕô]+"
OBEC_RE = re.compile(rf"(?:\b(?i:v|ve|vo|z|ze|zo|na|u|pri)\s+|[*†×]\s*[\d.\s]*\d\s+)"
                     rf"((?:{_SLOVO[:-1]}*(?:[áéíý]|[éíý]m|[ýí]ch|ého|ou|ej|om)\s+)?{_SLOVO})")   # „Nové Vsi“, „Vysokém Mýtě“


def slova_obce(fakty):
    """Slová z faktov, ktoré vyzerajú ako obec (po „v/z/na/u/pri“ alebo po dátume pri */†/×): ukáže, či chýba obec,
    alebo tvar."""
    return list(dict.fromkeys(OBEC_RE.findall(" ".join(fakty))))[:4]


def hlidac_bez_pythonu(root):
    """Interpretery hookov strážcu siete (hlidac_site.py), ktoré na tomto počítači nefungujú."""
    import shutil
    cesta = os.path.join(root, ".claude", "settings.json")
    try:
        pre = json.load(open(cesta, encoding="utf-8-sig")).get("hooks", {}).get("PreToolUse", [])
    except (OSError, ValueError, AttributeError):
        return []
    zle = []
    for h in (x for g in pre if isinstance(g, dict) for x in g.get("hooks", []) if "hlidac_site.py" in json.dumps(x)):
        cmd = str(h.get("command", ""))
        m = re.match(r'\s*"([^"]+)"|\s*(\S+)', cmd) if "args" not in h else None
        exe = cmd if "args" in h else ((m.group(1) or m.group(2)) if m else "")
        najdeny = exe if (os.path.isabs(exe) or "/" in exe or "\\" in exe) else shutil.which(exe)
        if not najdeny or not os.path.isfile(najdeny) or "WindowsApps" in najdeny:
            zle.append(exe)
    return zle


def main():
    err, warn, info = [], [], []
    ns = {}
    try:
        exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    except Exception as e:  # noqa: BLE001
        sys.exit(f"CHYBA: data/osoby.py sa nedá načítať: {e}")
    P, SIDE, LINES, SAME = ns.get("P", {}), ns.get("SIDE", []), ns.get("LINES", {}), ns.get("SAME", {})
    zaz = jload("zaznamy.json", [])
    svazky, prep, hl = jload("svazky.json", {}), jload("prepisy.json", {}), jload("zvyrazneni.json", {})
    keys = [z.get("klic") for z in zaz]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        err.append(f"zápisy s rovnakým kľúčom: {sorted(dup)}")
    keys = set(keys)

    if 1 not in P:
        err.append("chýba osoba 1 (východisková osoba rodokmeňa)")
    for k, p in P.items():
        if not isinstance(k, int) or k < 1:
            err.append(f"osoba {k!r}: číslo musí byť kladné celé číslo")
            continue
        if k > 1 and k // 2 not in P and k not in SAME:
            warn.append(f"osoba {k} ({p.get('n')}): v rodokmeni chýba jej dieťa {k // 2} – je číslo správne?")
        st = p.get("st", "unk")
        if st not in ("doc", "prob", "fam", "mh", "unk"):
            err.append(f"osoba {k}: neznámy stav '{st}'")
        for r in p.get("r", []):
            if r not in keys:
                err.append(f"osoba {k} ({p.get('n')}) cituje neexistujúci zápis '{r}'")
        if st == "doc" and not p.get("r"):
            warn.append(f"osoba {k} ({p.get('n')}) je 'doc' (doložené), ale necituje žiadny zápis")
    for s in SIDE:
        if s.get("k") not in P:
            err.append(f"bočný príbuzný '{s.get('n')}' patrí k neexistujúcej osobe {s.get('k')}")
        for r in s.get("r", []):
            if r not in keys:
                err.append(f"bočný príbuzný '{s.get('n')}' cituje neexistujúci zápis '{r}'")
        if not (s.get("t") or "").strip():
            warn.append(f"bočný príbuzný '{s.get('n')}' nemá text (t) – na webe bude len meno")
    ids = {}
    for s in SIDE:
        if s.get("id"):
            ids[s["id"]] = ids.get(s["id"], 0) + 1
        if s.get("sex") not in (None, "M", "F"):
            warn.append(f"bočný príbuzný '{s.get('n')}': sex má byť M alebo F, nie {s.get('sex')!r} – export GEDCOM ho vynechá")
    for i in sorted(x for x, n in ids.items() if n > 1):
        err.append(f"SIDE: id „{i}“ má viac bočných príbuzných ({ids[i]}×) – RODINY by nemali jednoznačný odkaz")
    for j, rd in enumerate(ns.get("RODINY", []), 1):
        if not isinstance(rd, dict):
            err.append(f"RODINY[{j}]: má byť dict(husb=…, wife=…, deti=[…]), nie {type(rd).__name__} {str(rd)[:60]}")
            continue
        deti = rd.get("deti") or []
        if not isinstance(deti, (list, tuple)):
            err.append(f"RODINY[{j}]: deti majú byť zoznam, nie {type(deti).__name__}")
            deti = []
        for kde, x in [("husb", rd.get("husb")), ("wife", rd.get("wife"))] + [(f"deti[{n}]", c) for n, c in enumerate(deti)]:
            if x is None:
                continue
            if isinstance(x, bool) or not isinstance(x, (int, str)):
                err.append(f"RODINY[{j}] {kde}: má byť číslo osoby alebo id zo SIDE, nie {x!r}")
            elif isinstance(x, int) and x not in P:
                err.append(f"RODINY[{j}] {kde}: osoba {x} v P neexistuje")
            elif isinstance(x, str) and x not in ids:
                err.append(f"RODINY[{j}] {kde}: id „{x}“ nemá žiadny bočný príbuzný v SIDE")
    for a, c in SAME.items():
        if c not in P:
            err.append(f"SAME: {a} -> {c}, ale osoba {c} neexistuje")
        elif not P[c].get("n") or P[c]["n"] in ("?",) or P[c]["n"].startswith(ZASTUPNY):
            err.append(f"SAME: {a} -> {c}, ale osoba {c} je zástupná (bez mena) – alias musí ukazovať na skutočnú osobu")
    for k in LINES:
        if k not in range(8, 16):
            err.append(f"LINES: rod {k} – rody majú čísla 8 až 15 (pradedovia a prababky)")
    nazvy = {}
    for k, v in sorted(LINES.items()):
        nazvy.setdefault(str(v[0]).strip().lower(), []).append(k)
    for n, ks in nazvy.items():
        if len(ks) > 1:
            err.append(f"LINES: rody {', '.join(map(str, ks))} majú rovnaký názov „{LINES[ks[0]][0]}“ – rozlíš ich "
                       "(napr. „Novákovci z Holíc“ a „Novákovci z Chrudimi“), web by ich inak nerozlíšil")
    for d in jload("dokumenty.json", []):
        if isinstance(d, dict) and not (d.get("popis") or "").strip():
            warn.append(f"dokument {d.get('img')} nemá popis – na webe bude bez popisu")
        if isinstance(d, dict) and d.get("img") and not os.path.exists(os.path.join(ROOT, "vyrezy", d["img"] + ".jpg")):
            warn.append(f"dokument {d.get('img')}: chýba vyrezy/{d['img']}.jpg – na webe sa nezobrazí "
                        "(originál z dokumenty/ zmenši do vyrezy/, reference/data.md)")
    for i, x in enumerate(ns.get("ISSUES", [])):
        if not (isinstance(x, str) or (isinstance(x, (tuple, list)) and len(x) == 2
                                       and all(isinstance(y, str) for y in x))):
            err.append(f"ISSUES[{i}]: má byť text alebo dvojica (\"Otázka\", \"Stav…\"), nie {type(x).__name__} "
                       f"{str(x)[:60]} – export webu by na tom spadol")
    for i, h in enumerate(ns.get("HYPOTEZY", [])):
        if not isinstance(h, dict):
            err.append(f"HYPOTEZY[{i}]: má byť dict(rod=…, nadpis=…, text=…, polozky=[…], zaznamy=[…]), nie "
                       f"{type(h).__name__} {str(h)[:60]} – na webe by sa nezobrazila (reference/data.md)")
        elif any(not (isinstance(x, (tuple, list)) and len(x) == 2) for x in h.get("polozky", [])):
            err.append(f"HYPOTEZY[{i}]: každá položka v „polozky“ má byť dvojica (\"meno\", \"text\") – export by spadol")
        if isinstance(h, dict):
            for r in h.get("zaznamy") or []:
                if r not in keys:
                    err.append(f"HYPOTEZY[{i}] ({h.get('nadpis') or h.get('rod') or '?'}) cituje neexistujúci zápis '{r}'")
    obrazky_dok = {d.get("img") for d in jload("dokumenty.json", []) if isinstance(d, dict)}
    for subor, polozky in (("prepisy.json", prep), ("zvyrazneni.json", hl)):
        osirele = sorted(set(polozky) - keys - obrazky_dok)
        if osirele:
            warn.append(f"{subor}: {len(osirele)}× kľúč, ktorý nie je v zaznamy.json (preklep alebo zmazaný zápis; "
                        f"zmaž cez zapis.py smaz): {', '.join(osirele[:8])}{' …' if len(osirele) > 8 else ''}")
    for k, t in jload("prepisy.json", {}).items():
        if not isinstance(t, dict):
            err.append(f"prepisy.json „{k}“: má byť {{\"orig\": …, \"cs\": …}}")
            continue
        nezname = sorted(set(t) - {"orig", "cs"})
        if nezname:
            warn.append(f"prepisy.json „{k}“: neznámy kľúč {', '.join(nezname)} – web číta len „orig“ (prepis) "
                        "a „cs“ (preklad), text sa nezobrazí")
        elif not (t.get("cs") or "").strip():
            warn.append(f"prepisy.json „{k}“: chýba preklad („cs“)")

    cited = ({r for p in P.values() for r in p.get("r", [])} | {r for s in SIDE for r in s.get("r", [])}
             | {r for h in ns.get("HYPOTEZY", []) if isinstance(h, dict) for r in h.get("zaznamy", [])})
    bez_vyrezu, bez_ramecku = [], []
    for z in zaz:
        k = z.get("klic", "?")
        for f in ("klic", "druh", "datum", "nazev", "shrnuti"):
            if not z.get(f):
                err.append(f"zápis {k}: chýba pole '{f}'")
        if z.get("svazek") and z["svazek"] not in svazky:
            err.append(f"zápis {k}: zväzok '{z['svazek']}' nie je v data/svazky.json")
        if z.get("ukazka"):   # vymyšlený zápis ukázkové rodiny – nemá snímek ani přepis
            continue
        if not z.get("odkaz") and not svazky.get(z.get("svazek", ""), {}).get("url"):
            warn.append(f"zápis {k}: chýba odkaz na snímku (pole 'odkaz')")
        if not os.path.exists(os.path.join(ROOT, "vyrezy", k + ".jpg")):
            bez_vyrezu.append(z)
        elif k not in hl:
            bez_ramecku.append(z)
        if k not in prep:
            warn.append(f"zápis {k}: chýba prepis a preklad v data/prepisy.json")
        if k not in cited:
            warn.append(f"zápis {k}: necituje ho žiadna osoba (doplniť do 'r' pri osobe alebo bočnom príbuznom)")
    obrazky_souhrn(bez_vyrezu, bez_ramecku, svazky, warn)

    znamy = [k for k in range(8, 16) if P.get(k, {}).get("st") in ("doc", "prob")]
    chybi = [f"{k} ({P[k].get('n', '?')})" for k in znamy if k not in LINES]
    if chybi:   # bez LINES web neukáže rody ani barvy ve vějíři
        warn.append(f"LINES: chýba rod pre {', '.join(chybi)}"
                    " – keď poznáš pradedov a prababky (8–15), vyplň v data/osoby.py LINES (reference/data.md)")

    mista = jload("mista.json", {})
    vzory = []
    for n, e in mista.items():
        try:
            vzory += [re.compile(e.get("re") or re.escape(n))] if "lat" in e else []
        except re.error:   # špatný výraz hlásí kontrola míst níž
            pass
    bez_mista = [k for k, p in sorted(P.items()) if isinstance(k, int) and p.get("st") == "doc" and p.get("f")
                 and not any(rx.search(" ".join(p["f"])) for rx in vzory)]
    if bez_mista:   # mapa na webu ukáže jen obce z data/mista.json
        ukazka = ", ".join(f"{k} {P[k].get('n', '?')}" + (f" [{', '.join(s)}]" if (s := slova_obce(P[k]["f"])) else "")
                           for k in bez_mista[:3])
        warn.append(f"mapa: {pocet(len(bez_mista), 'doložený predok nemá', 'doložení predkovia nemajú', 'doložených predkov nemá')}"
                    f" v údajoch žiadnu obec z data/mista.json (napr. {ukazka})"
                    " – pridaj ich obce: tools/mista.py pridej \"Obec\", potom tools/mista.py")

    def kmeny(s):   # první 4 písmena slov bez diakritiky; text v závorce se nepočítá
        s = "".join(c for c in unicodedata.normalize("NFD", re.sub(r"\(.*?\)", "", s).lower())
                    if not unicodedata.combining(c))
        return {w[:4] for w in re.findall(r"[a-z]{3,}", s)}

    obce = []   # všechny platné výrazy obcí, i bez souřadnic (vzory výš jsou jen obce na mapě)
    for n, e in mista.items():
        try:
            obce.append(re.compile(e.get("re") or re.escape(n)))
        except re.error:
            pass

    def bez_obce(f):   # „× 1950 Holice Karel Hrubý“ → bez obce hned za datem (Holice ≠ Holický), jméno zůstane
        i = re.match(r"×[\s\d.,?/–-]*", f).end()
        for rx in obce:
            m = rx.match(f, i)
            if m and m.end() > i:
                return f[:i] + " " + f[re.compile(r"\w*").match(f, m.end()).end():]
        return f

    def neznamy(p):   # jako placeholder() v export_web.py
        return p.get("n", "").startswith(ZASTUPNY) or p.get("n", "") in ("", "?")

    # vazba na původní strom (ged/uid z ged_import.py) – pro sloučení s MyHeritage (ged_export.py --rozdil)
    gedy = {}
    for k, p in P.items():
        g = p.get("ged")
        if g is None:
            continue
        if not isinstance(g, str) or not re.fullmatch(r"@[^@\s]+@", g):
            err.append(f"osoba {k}: ged {g!r} nie je ID osoby z GEDCOM (tvar @I123@)")
            continue
        gedy.setdefault(g, []).append(k)
    for g, ks in gedy.items():
        hlavni = {SAME.get(k, k) for k in ks}
        if len(hlavni) > 1:
            warn.append(f"osoby {', '.join(map(str, sorted(ks)))} majú rovnaké ged {g} – ide o tú istú osobu (potom SAME), "
                        "alebo je jedno ID zlé")
    if gedy:
        bez = sorted(k for k, p in P.items() if isinstance(k, int) and k not in SAME and not neznamy(p) and not p.get("ged"))
        if bez:
            info.append(f"{pocet(len(bez), 'osoba', 'osoby', 'osôb')} bez väzby na pôvodný strom (ged) – novo zistené, "
                        f"pri zlúčení s MyHeritage budú nové osoby: {', '.join(map(str, bez[:20]))}{' …' if len(bez) > 20 else ''}")
    for k, p in P.items():   # sňatek „× Jméno“ má jmenovat partnera na sousedním čísle (k ^ 1, SAME vzít v úvahu)
        satky = [kmeny(bez_obce(f)) for f in p.get("f", []) if isinstance(f, str) and f.startswith("×")]
        satky = [s for s in satky if s]
        if not isinstance(k, int) or not satky:
            continue
        kandidati = {k ^ 1} | {a ^ 1 for a, c in SAME.items() if c == k and isinstance(a, int)}
        partneri = {sp for sp in {SAME.get(sp, sp) for sp in kandidati} if sp in P and not neznamy(P[sp])}
        if partneri and not any(kmeny(P[sp].get("n", "")) & s for sp in partneri for s in satky):
            sp = min(partneri)
            warn.append(f"osoba {k} ({p.get('n')}): žiadny sobáš (×) nemenuje partnera {sp} ({P[sp].get('n')})"
                        " – patrí sobáš k tejto osobe, je číslo správne?")

    # Číslo domu v zápisu: za „čp.“, „č.“, „čís.“, „No“, „N.“, „N°“, „Nro“, „Nr.“, „Haus“, „domu“, v poli „[Dům] …“
    # nebo hned za obcí z mista.json („z Břilic 23“). Datum („5. 1. 1767“, „23. února“, „9. 9bris“), věk, rok
    # ani číslo zápisu, strany či snímku („zápis č. 23“) dům nedokládají.
    mesic = (r"ledna|února|března|dubna|května|června|července|srpna|září|října|listopadu|prosince|"
             r"jänner|januar|feber|februar|märz|april|mai|juni|juli|august|september|oktober|october|november|"
             r"dezember|december|januarii|februarii|martii|aprilis|maii|junii|julii|augusti|septembris|octobris|"
             r"novembris|decembris|[7-9x]bris|10bris|jan|feb|mär|apr|aug|sept?|okt|oct|nov|dez|dec|"
             r"januára|februára|marca|apríla|mája|júna|júla|augusta|septembra|októbra|novembra|decembra")
    ne_datum = rf"(?!\d|\.\s*(?:\d|(?:{mesic})(?![^\W\d_])))"
    za_cislo = r"(\d+)" + ne_datum
    s_predponou = re.compile(r"(?<![^\W\d_])(?:čp|čís|č\.\s*d|č|nro|nr|no|n°|n|haus|dům|domu|domě|dome)\.?\s*" + za_cislo,
                             re.I)
    pole_domu = re.compile(r"\[[^\]\n]*(?:dům|domu|dome?\b|haus)[^\]\n]*\]([^\n|\[]*)", re.I)
    po_obci = re.compile(r"\w*,?\s+(\d{1,3})" + ne_datum, re.I)   # číslo hned za obcí, ne rok
    ne_dum = re.compile(r"(?<![^\W\d_])(?:zápis\w*|záznam\w*|stran\w*|str|list\w*|fol|folio|sním\w*|sn|pag)\.?\s*$",
                        re.I)

    def cisla_domu(t):   # každé pole zvlášť, aby se pole „[Dům]“ nepřelilo do dalšího textu
        cisla = {m.group(1) for m in s_predponou.finditer(t) if not ne_dum.search(t[max(0, m.start() - 12):m.start()])}
        cisla |= {c for v in pole_domu.findall(t) for c in re.findall(r"(?<!\d)" + za_cislo, v, re.I)}
        for rx in obce:   # výraz obce se jen hledá, do jiných výrazů se nevkládá (vlastní příznaky a skupiny)
            for m in rx.finditer(t):
                c = po_obci.match(t, m.end())
                if c and m.end() > m.start():
                    cisla.add(c.group(1))
        return cisla
    cisla_zaz = {z.get("klic"): cisla_domu(str(z.get("shrnuti", ""))) | cisla_domu(str(z.get("nazev", ""))) for z in zaz}
    ukazka_zaz = {z.get("klic") for z in zaz if z.get("ukazka")}
    zapisy_osoby = {}   # předek v rodokmenu dvakrát (SAME): zápisy hlavní osoby i všech aliasů
    for k, p in P.items():
        zapisy_osoby.setdefault(SAME.get(k, k), set()).update(p.get("r", []))
    for k, p in P.items():   # čp. z faktů má být v citovaném zápisu
        zapisy = zapisy_osoby.get(SAME.get(k, k), set())
        if p.get("st") != "doc" or not zapisy - ukazka_zaz:   # vymyšlené zápisy ukázky přepis nemají
            continue
        dolozena = set().union(*(cisla_zaz.get(r, set()) | cisla_domu(str(prep.get(r, {}).get("orig", "")))
                                 | cisla_domu(str(prep.get(r, {}).get("cs", ""))) for r in zapisy))
        fakta = [f for f in p.get("f", []) if isinstance(f, str)   # „(podle stromu)“, „(z vyprávění)“ = zdroj označený
                 and not re.search(r"\([^)]*\b(?:strom|vyprávění|rodin|rozpráv)", f, re.I)]
        for c in sorted(set(re.findall(r"čp\.\s*(\d+)", " ".join(fakta))) - dolozena, key=int):
            warn.append(f"osoba {k} ({p.get('n')}): čp. {c} nie je v žiadnom citovanom zápise – overiť, "
                        "alebo označiť zdroj (strom, rozprávanie)")

    for name, e in mista.items():
        if "lat" not in e:
            warn.append(f"miesto {name}: nemá súradnice (spusti tools/mista.py)")
        try:
            re.compile(e.get("re") or "")
        except re.error as ex:
            err.append(f"miesto {name}: zlý výraz '{e.get('re')}': {ex}")

    cfg = jload("web.json", {})
    # Chybějící přihlašovací otázku nehlásit pořád – ohlídá ji až nasazení (export_web.py --nasazeni).
    ukazka = ("Rodokmen Novákových", "(ukázka", "vymyšlená rodina", "kovárnu v Holicích čp. 112",
              "Rodokmeň Novákovcov", "(ukážka", "vymyslená rodina", "kováreň v Holiciach čp. 112")
    web_text = json.dumps(cfg, ensure_ascii=False).lower()   # aj „(Ukážka – …“ s veľkým písmenom
    if any(u.lower() in web_text for u in ukazka) and "Novák" not in P.get(1, {}).get("n", ""):
        warn.append("web.json: sú v ňom ešte ukážkové texty (Novákovci) – nastav názov, príbeh a kontakt")

    # Citlivé věci, které jdou na web: ISSUES („Co hledáme“), poznámky a fakta osob, boční příbuzní, texty.
    citlive = re.compile(r"sebevra|vzal[a]? si život|oběsil|zastřelil[a]? se|utopil[a]? se|alkohol|vězen|kriminál|"
                         r"rozvod|rozvedl|psychiatr|léčebn|duševn|rakovin|nemanželsk|cizoložst|dluh|exekuc|interrupc|potrat|"
                         # slovenské tvary; „dlh“ len ako podstatné meno (nie „dlhý“, „dlho“, „dlhoročný“)
                         r"samovra[žh]|obesil|zastrelil[a]? sa|utopil[a]? sa|väzen|väzeň|väzn|rozvied|rozveden|liečeb[nň]|"
                         r"cudzolož|\bdlh(?:u|y|ov|mi|och)?\b|dlžob|zadlž|exekúci", re.I)

    hranice = datetime.date.today().year - 100   # posledních ~100 let; staré matriční údaje (nemanželské dítě v 18. stol.) nevadí

    def recent(text):   # datum v závorce („Dovětek (3. 11. 2026)“) je datum zápisu poznámky, ne události
        text = re.sub(r"\(\s*\d{1,2}\.\s*\d{1,2}\.\s*\d{4}\s*\)", "", text)
        return any(int(y) >= hranice for y in re.findall(r"\b(19\d\d|20\d\d)\b", text))

    def popreno(text, m):   # „nejsou dluhy“, „bez dluhů“, „nebyl rozveden“ – slovo je popřené
        return re.search(r"(?:^|\s)(?:bez|žádn\w*|nejsou|nebyl\w*|neměl\w*|nemá\w*|není|"
                         r"žiadn\w*|nie\s+(?:je|sú)|nebol\w*|nemal\w*)\s+(?:\w+\s+)?$",
                         text[max(0, m.start() - 30):m.start()], re.I)
    schvaleno = [s for s in (cfg.get("citlive_schvaleno") if isinstance(cfg.get("citlive_schvaleno"), list) else [])
                 if isinstance(s, str) and len(s.strip()) >= 3]

    def schvalene(text, m):   # uživatel to na web pustil: v web.json „citlive_schvaleno“ je úryvek textu s tímto slovem
        for s in schvaleno:
            i = text.find(s)
            while i >= 0:
                if i <= m.start() and m.end() <= i + len(s):
                    return True
                i = text.find(s, i + 1)
        return False
    texty = [("ISSUES", i if isinstance(i, str) else " ".join(map(str, i.values() if isinstance(i, dict) else i)))
             for i in ns.get("ISSUES", []) if isinstance(i, (str, tuple, list, dict))]
    for k, p in P.items():
        text = " ".join(p.get("f", [])) + " " + note_text(p.get("note", ""))
        roky = [int(y) for y in re.findall(r"\b1[5-9]\d\d|20\d\d\b", p.get("y", "") + " " + text)]
        texty.append((f"osoba {k}", text + (f" {hranice}" if roky and min(roky) >= 1870 or k < 8 else "")))
    texty += [(f"bočný príbuzný {s.get('n')}", s.get("n", "") + " " + s.get("t", "")) for s in SIDE]
    for f in ("zajimavosti.md", "pribeh.md", "archivni_dotazy.md"):   # aj archívne dotazy idú na web („Čo hľadáme“)
        if os.path.exists(os.path.join(DATA, f)):
            obsah = open(os.path.join(DATA, f), encoding="utf-8-sig").read()
            texty += [(f, odst) for odst in re.split(r"\n\s*\n|\n(?=#)", obsah)]   # odstavce i oddíly „## …“
    # Denník ide na web celý. Každý riadok má dátum práce (2026 …), preto sa roky 2020–2039 pri posudzovaní „posledných
    # 100 rokov“ neberú; riadky s citlivým slovom pri roku 1926–2019 sa hlásia súhrnne s číslami záznamov.
    dennik = os.path.join(DATA, "research_log.md")
    if os.path.exists(dennik):
        cisla = []
        for riadok in open(dennik, encoding="utf-8-sig").read().split("\n"):
            bez_prace = re.sub(r"\b20[23]\d-\d\d-\d\d\b|\b\d{1,2}\.\s?\d{1,2}\.\s?20[23]\d\b|\b20[23]\d\b", "", riadok)
            if recent(bez_prace) and any(not schvalene(riadok, m) and not popreno(riadok, m) for m in citlive.finditer(riadok)):
                c = re.match(r"\s*\|\s*#?(\d+)\s*\|", riadok)
                cisla.append("#" + c.group(1) if c else "„" + riadok.strip()[:40] + "…“")
        if cisla:
            warn.append(f"CITLIVÉ (denník data/research_log.md): {len(cisla)} "
                        f"{'záznam' if len(cisla) == 1 else 'záznamy' if len(cisla) < 5 else 'záznamov'} s citlivým slovom pri "
                        f"roku z posledných 100 rokov – denník ide na web celý: {', '.join(cisla[:20])}"
                        + (f" a ďalších {len(cisla) - 20}" if len(cisla) > 20 else "") + ". Prejdi ich s používateľom "
                        "(reference/soukromi.md); čo smie ostať, pridaj úryvkom do web.json „citlive_schvaleno“")
    for kde, text in texty:
        if not recent(text):
            continue
        m = next((m for m in citlive.finditer(text) if not schvalene(text, m) and not popreno(text, m)), None)
        if m:
            warn.append(f"CITLIVÉ ({kde}): „…{text[max(0, m.start() - 40):m.end() + 40].strip()}…“ – ide na web; "
                        f"opýtaj sa používateľa, či to tam smie byť (reference/soukromi.md); ak áno, "
                        f"pridaj úryvok textu s tým slovom do web.json „citlive_schvaleno“")

    # Ochrana žijúcich: nastavenie web.json „ochrana_zijucich“, deti do 18 rokov,
    # nejasné osoby. Skrývanie na webe robí export_web.py (zijuci.ocisti_web). Podrobne: kontrola.py --zijuci
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import zijuci
    except ImportError:
        zijuci = None
        warn.append("chýba tools/zijuci.py (ochrana žijúcich na webe) – aktualizuj projekt (novy_projekt.py)")
    if zijuci:
        _res = zijuci.rozbor(P, SIDE, jload("web.json", {}), same=ns.get("SAME", {}))
        if "--zijuci" in sys.argv and not _res["chyba"]:
            _res["vyskyty"] = zijuci.vyskyty_mien(ROOT, P, SIDE, _res["web"], ns.get("ISSUES", []), ns.get("HYPOTEZY", []))
        _e, _w, _i = zijuci.riadky(_res, podrobne="--zijuci" in sys.argv)
        err += _e
        warn += _w
        info += _i
        _o = zijuci.otvoreny_bez_ochrany(jload("web.json", {}))
        if _o:
            warn.append(f"ŽIJÚCI: {_o} Nasadenie dovtedy skončí chybou.")

    # Strážca siete (hook v .claude/settings.json) sa nespustí, keď Python v hooku na tomto počítači nie je – typicky po
    # prenose projektu z macOS na Windows („python3“ je tam len zástupca z Microsoft Store) alebo na iný počítač.
    for _h in hlidac_bez_pythonu(ROOT):
        warn.append(f"strážca siete sa na tomto počítači nespustí: Python „{_h}“ v .claude/settings.json nefunguje – "
                    f"spusti aktualizáciu projektu (python -I <skill>/tools/novy_projekt.py <priečinok projektu>), "
                    f"tá zapíše Python tohto počítača")

    if not os.path.exists(os.path.join(DATA, "pribeh.md")):
        hlavni = min(LINES) if LINES else 8   # bez LINES rod po meči (otec otce otce)
        jmeno = (LINES[hlavni][0] if LINES else
                 (P.get(8) or P.get(1) or {}).get("n", "").split()[-1:] or ["po meči"])
        jmeno = jmeno if isinstance(jmeno, str) else jmeno[0]
        n = max((k.bit_length() for k in P if isinstance(k, int) and k >= 8 and k >> (k.bit_length() - 4) == hlavni),
                default=0)
        if n >= 6:
            warn.append(f"rod {jmeno} má už {n} generácií – je čas napísať príbeh rodu "
                        f"(data/pribeh.md, reference/pribehy.md); koncept najprv ukáž používateľovi v chate")

    log = os.path.join(DATA, "research_log.md")
    rows = sum(1 for l in open(log, encoding="utf-8-sig") if re.match(r"^\| \d+ \|", l)) if os.path.exists(log) else 0
    print(f"{pocet(len(P), 'osoba', 'osoby', 'osôb')}, {pocet(len(zaz), 'zápis', 'zápisy', 'zápisov')}, "
          f"{pocet(len(svazky), 'zväzok', 'zväzky', 'zväzkov')}, "
          f"{pocet(rows, 'riadok denníka', 'riadky denníka', 'riadkov denníka')}")
    for e in err:
        print("CHYBA:", e)
    for w in warn:
        print("upozornenie:", w)
    for i in info:
        print("informácia:", i)
    if not err and not warn:
        print("Všetko v poriadku.")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
