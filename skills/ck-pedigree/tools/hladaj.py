#!/usr/bin/env python3
"""Hľadanie naprieč projektom pred ohlásením nálezu (ck-pedigree).

Prehľadá textové súbory v data/ (denník, osoby.py vrátane SIDE a komentárov, zápisy, prepisy, zväzky, karty kandidátov,
prípady, plány, STAV …) a v pracovni/ (návrhy, priebehy behov, výstupy pomocníkov) a vypíše každý výskyt s pôvodom:
číslo riadku denníka, číslo osoby a pole, kľúč zápisu a pole, kartu alebo riadok súboru – s úryvkom okolo zhody.

Použitie (z koreňa projektu):
  python3 -I tools/hladaj.py "andre mayer|meyer"     slová v ľubovoľnom poradí v okne ±220 znakov
  python3 -I tools/hladaj.py "seifert"               jedno slovo (koreň)
  voľby: --aj CESTA     prehľadá aj ďalší súbor alebo priečinok (napr. features/; cesta voči aktuálnemu priečinku
                        alebo projektu; súbor iného typu ako text, binárny .doc/.pdf nie)
         --len-data     len data/ (bez pracovni/)
         --okno N       znakov na každú stranu (predvolene 220)
         --max N        vypísaných položiek (predvolene 40; ostatné sa vypíšu aspoň menovkou), --vsetko = všetky
         --vnutri       koreň aj vnútri slova (nielen na začiatku) – viac náhodných zhôd
         --presne       bez zjednotenia pravopisu (diakritika, veľkosť a zvláštne písmená sa zjednotia vždy)
  (Windows: python -I -X utf8 tools/hladaj.py …)

Dotaz: slová oddelené medzerou; každé slovo je koreň (začiatok slova, aspoň 3 znaky; kratšie slovo, napr. „sn.“,
len popri dlhšom), alternatívy oddeľ „|“ („andre|ondr mayer|meyer“). Interpunkcia na okraji slova sa ignoruje
(„Mayer“, (Mayer), #1816); čísla sa hľadajú celé (266 nenájde 2661). Text aj dotaz sa porovnávajú zjednotené:
bez diakritiky a veľkosti písmen (aj samostatné ˇ ´), ß = ss, æ = ae, œ = oe, ø = o, ł = l, azbukové písmená podobné
latinským (а, е, о …) ako latinské, y = i, w = v, th = t, ph = f, ei/ej = i, zdvojené písmená ako jedno: Meyer = Meier
= Mejer, Seyffert = Seifert, Wolf = Volf, Mathias = Matthias, Mariæ = Mariae. Koreň končiaci na e/p hľadá aj
zjednotený tvar (meye → Meyer, josep → Joseph). Slovo rozdelené spojovníkom na konci riadku sa hľadá spojené
(Sei-⏎fert) aj ako dve slová (Horná-⏎Lhota). Súbor, ktorý nie je v UTF-8, sa číta ako Windows-1250 (s upozornením).
Iné zmeny (a/e: Mayer/Meyer, c/k/z, latinské a nemecké tvary, skratky, Andreas/Ondřej) zadaj ako alternatívy.

Viac slov v rôznych poliach tej istej položky (meno osoby v `n`, rok vo faktoch `f`; názov zápisu a jeho zhrnutie;
meno a text v SIDE) sa vypíše v druhej časti „Slová v rôznych poliach tej istej položky“ – jeden úryvok na slovo.
Platí pre osoby.py, .json a .jsonl; položka = osoba, prvok SIDE, zápis (kľúč), riadok .jsonl.

Čo výsledok znamená: len textové výskyty v uvedených súboroch. Nástroj nič nezapisuje, nespája osoby a nerozhoduje
o totožnosti. Nulový výsledok znamená iba „tieto reťazce tu nie sú“ – nie že osoba v dátach alebo v prameňoch nie je.
Kód ukončenia: 0 = našiel, 1 = nenašiel nič, 2 = chyba (napr. osoby.py sa nedá načítať – výsledok by bol neúplný).
"""
import argparse
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # skutočná cesta (odkazy)
DATA = os.path.join(ROOT, "data")
PRACOVNI = os.path.join(ROOT, "pracovni")
TEXTOVE = (".md", ".txt", ".csv", ".tsv")
PODPOROVANE = TEXTOVE + (".json", ".jsonl")
PREDNOST = ("research_log.md", "osoby.py", "zaznamy.json", "kandidati.md", "prepisy.json")
ZAKLADNE = ("research_log.md", "osoby.py", "zaznamy.json", "kandidati.md")
VYNECHANE_ADRESARE = {"__pycache__", "node_modules", ".git"}
MIN_KOREN = 3
VAROVANIA = []

# ---------------------------------------------------------------- zjednotenie textu

_ODSTRAN = {cp: None for cp in list(range(0x10000)) + list(range(0xE0000, 0xE0080))
            if unicodedata.combining(chr(cp)) or unicodedata.category(chr(cp)) == "Cf"}   # diakritika, mäkký spojovník
_PRED = {cp: None for cp in range(0x80, 0x10000) if unicodedata.category(chr(cp)) == "Sk"}  # samostatné ˇ ´ ¨ ˘ …
_PRED.update({cp: None for cp in range(0x02C2, 0x02E0)})                                   # ˇ ˘ ˙ ˚ ˛ ˝ (písmená)
_PRED.update({0x200B: " ", 0x2060: " ", 0xFEFF: " "})                                     # neviditeľné medzery
_ZNAKY = str.maketrans({"æ": "ae", "œ": "oe", "ø": "o", "ł": "l", "đ": "d", "ı": "i", "ƒ": "f", "ʒ": "z",
                        # azbukové písmená, ktoré vyzerajú ako latinské (napr. „Veronа“ s azbukovým а)
                        "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i",
                        "ј": "j", "ѕ": "s", "ԁ": "d", "ԛ": "q", "ԝ": "w"})
_ZAMENA = {ord("y"): "i", ord("w"): "v"}
# jeden prechod po rozklade: diakritika preč + písmená bez rozkladu (+ y/w pri zjednotenom pravopise)
_TAB_PRESNE = {**_ODSTRAN, **_ZNAKY}
_TAB = {**_ODSTRAN, **{k: v.translate(_ZAMENA) for k, v in _ZNAKY.items()}, **_ZAMENA}
_PRED_RX = re.compile("[" + "".join(re.escape(chr(c)) for c in _PRED) + "]")
_SPOJ = re.compile(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=\w)")      # Sei-⏎fert
_PRAVIDLA = [
    (re.compile(r"th"), "t"),
    (re.compile(r"ph"), "f"),
    (re.compile(r"e[ij]|ii"), "i"),                        # ey (po y→i), ei, ej
    (re.compile(r"([^\W\d_])\1+"), r"\1"),                 # zdvojené písmená
]
_CACHE = {}


def _znak(c, presne):
    k = (c, presne)
    f = _CACHE.get(k)
    if f is None:
        f = unicodedata.normalize("NFKD", c.translate(_PRED).casefold()).translate(_TAB_PRESNE if presne else _TAB)
        _CACHE[k] = f
    return f


def _pravidla(s, mapa, pravidla):
    """Pravidlá; mapa (pozícia → pôvodná pozícia) sa upravuje spolu s textom (None = bez mapy)."""
    for rx, repl in pravidla:
        if mapa is None:
            s = rx.sub(repl, s)
            continue
        casti, nova, poz = [], [], 0
        for m in rx.finditer(s):
            casti.append(s[poz:m.start()])
            nova.extend(mapa[poz:m.start()])
            r = m.expand(repl)
            casti.append(r)
            nova.extend([mapa[m.start()]] * len(r))
            poz = m.end()
        casti.append(s[poz:])
        nova.extend(mapa[poz:])
        s, mapa = "".join(casti), nova
    return s, mapa


def spojenia(text):
    """Slovo rozdelené spojovníkom na konci riadku: hľadá sa spojené (Sei-⏎fert) aj oddelené (Horná-⏎Lhota)."""
    return (True, False) if _SPOJ.search(text) else (False,)


def zjednot(text, presne=False, spoj=False):
    """Rýchla verzia bez mapy pozícií (predbežný filter, dotaz)."""
    if _PRED_RX.search(text):
        text = text.translate(_PRED)
    s = unicodedata.normalize("NFKD", text.casefold()).translate(_TAB_PRESNE if presne else _TAB)
    pravidla = ([(_SPOJ, "")] if spoj else []) + ([] if presne else _PRAVIDLA)
    return _pravidla(s, None, pravidla)[0]


def zjednot_mapa(text, presne=False, spoj=False):
    out, mapa = [], []
    for i, c in enumerate(text):
        f = _znak(c, presne)
        out.append(f)
        mapa.extend([i] * len(f))
    pravidla = ([(_SPOJ, "")] if spoj else []) + ([] if presne else _PRAVIDLA)
    return _pravidla("".join(out), mapa, pravidla)


# ---------------------------------------------------------------- dotaz

class Chyba(Exception):
    pass


def parse_dotaz(dotaz, vnutri=False, presne=False):
    slova, kratke = [], []
    zaciatok = "" if vnutri else r"(?<![^\W_])"     # začiatok slova; podčiarnik (kľúče zápisov) slovo oddeľuje
    for slovo in dotaz.split():
        alt, najkratsi = [], None
        for a in slovo.split("|"):
            if not a.strip():
                continue
            z = re.sub(r"^[\W_]+|[\W_]+$", "", zjednot(a, presne))   # „Mayer“, (Mayer), #1816
            dlzka = len(re.sub(r"\W", "", z))
            if dlzka == 0:
                continue
            if dlzka < MIN_KOREN:
                kratke.append(f"„{a}“ (po zjednotení „{z}“)")
            najkratsi = dlzka if najkratsi is None else min(najkratsi, dlzka)
            varianty = [z]
            if not presne:      # koreň končí uprostred dvojice, ktorú zjednotenie mení: meye → Meyer, josep → Joseph
                if z.endswith("e"):
                    varianty.append(z[:-1] + "i")          # ei/ej/ey → i
                if z.endswith("p"):
                    varianty.append(z[:-1] + "f")          # ph → f
            for v in varianty:
                if v not in alt:
                    alt.append(v)
        if alt:
            vzor = "|".join(re.escape(a) + (r"(?!\d)" if a.isdigit() else "") for a in alt)   # 266 ≠ 2661
            slova.append((najkratsi, alt, re.compile(zaciatok + "(?:" + vzor + ")")))
    if not slova:
        raise Chyba("prázdny dotaz")
    # hľadá sa od najdlhšieho slova (poradie slov je jedno); krátke slovo smie byť len popri dlhom
    slova.sort(key=lambda x: -x[0])
    if slova[0][0] < MIN_KOREN or (len(slova) == 1 and kratke):
        raise Chyba(f"príliš krátky koreň {', '.join(kratke)} – aspoň {MIN_KOREN} znaky, inak veľa náhodných zhôd "
                    "(kratšie slovo je možné len popri dlhšom, napr. „sn. 8174“; pri zjednotenom pravopise skús --presne)")
    return [(alt, rx) for _, alt, rx in slova]


CAST = 20000      # dlhú položku (napr. celý .txt bez prázdnych riadkov) spracovať po prekrývajúcich sa častiach


def najdi(text, slova, okno, presne):
    """Okná (od, do, zvýraznenia) v pôvodnom texte, kde sú všetky slová dotazu (v ľubovoľnom poradí)."""
    def koniec_slova(i):          # zvýrazní celé slovo (koreň „andre“ → «Andreas»), aj s rozloženou diakritikou
        while i < len(text) and (text[i].isalnum() or _znak(text[i], presne) == ""):
            i += 1
        return i

    okna = []
    if len(text) <= CAST:
        casti = [(0, len(text))]
    else:                                   # prekryv dosť veľký na celé okno okolo zhody aj s dlhými slovami
        prekryv = 2 * okno + 400

        def medzera(i):                     # časť začína a končí na medzere, nie uprostred slova
            m = re.compile(r"\s").search(text, i)
            return m.start() if m else len(text)
        casti = [(0 if i == 0 else medzera(i), medzera(min(len(text), i + CAST + prekryv)))
                 for i in range(0, len(text), CAST)]
    for od, do in casti:
        okna.extend([oa + od, ob + od, {(s_ + od, e_ + od) for s_, e_ in zv}]
                    for oa, ob, zv in _okna(text[od:do], slova, okno, presne))
    for w in okna:                          # zvýrazniť celé slovo (aj cez hranicu časti)
        w[2] = {(s_, koniec_slova(e_)) for s_, e_ in w[2]}
        w[1] = max([w[1]] + [e_ for _, e_ in w[2]])
    okna.sort(key=lambda w: w[0])
    vysledok = []
    for oa, ob, zvyr in okna:
        if vysledok and oa <= vysledok[-1][1]:
            vysledok[-1][1] = max(vysledok[-1][1], ob)
            vysledok[-1][2] |= zvyr
        else:
            vysledok.append([oa, ob, set(zvyr)])
    out = []
    for oa, ob, zvyr in vysledok:
        while ob < len(text) and _znak(text[ob], presne) == "":
            ob += 1
        zv = []                                 # prekrývajúce sa zvýraznenia (dve varianty, dve časti) zlúčiť
        for s_, e_ in sorted(zvyr):
            if zv and s_ < zv[-1][1]:
                zv[-1] = (zv[-1][0], max(zv[-1][1], e_))
            else:
                zv.append((s_, e_))
        out.append((oa, ob, zv))
    return out


def _okna(text, slova, okno, presne):
    """Okná v jednej časti textu (pôvodné súradnice časti), bez zlúčenia."""
    okna = []
    for spoj in spojenia(text):
        if not all(rx.search(zjednot(text, presne, spoj)) for _, rx in slova):
            continue
        ft, mapa = zjednot_mapa(text, presne, spoj)
        for m in slova[0][1].finditer(ft):
            a, b = max(0, m.start() - okno), min(len(ft), m.end() + okno)
            useky = [(m.start(), m.end())]
            for _, rx in slova[1:]:
                zh = [(x.start(), x.end()) for x in rx.finditer(ft, a, b) if x.end() <= b]
                if not zh:
                    break
                useky.extend(zh)
            else:
                oa = mapa[a] if a < len(mapa) else len(text)
                ob = mapa[b - 1] + 1 if 0 < b <= len(mapa) else len(text)
                zvyr = {(mapa[s], mapa[e - 1] + 1) for s, e in useky if e > s}
                okna.append([oa, max([ob] + [e for _, e in zvyr]), zvyr])
    return okna


def prejde(text, slova, presne):
    """Predbežný filter: sú v texte všetky slová dotazu (kdekoľvek)?"""
    return any(all(rx.search(zjednot(text, presne, spoj)) for _, rx in slova) for spoj in spojenia(text))


def uryvok(text, oa, ob, zvyr):
    casti, poz = [], oa
    for s, e in zvyr:
        if s < poz or e > ob:
            continue
        casti.append(text[poz:s])
        casti.append("«" + text[s:e] + "»")
        poz = e
    casti.append(text[poz:ob])
    s = re.sub(r"\s+", " ", "".join(casti)).strip()
    return ("…" if oa > 0 else "") + s + ("…" if ob < len(text) else "")


# ---------------------------------------------------------------- položky zo súborov

def pocet(n, jeden, dva, vela):
    return f"{n} " + (jeden if n == 1 else dva if 2 <= n <= 4 else vela)


def rel(p):
    """Cesta voči koreňu projektu, vždy s „/“ (aj na Windows – rovnaký výpis ako v návodoch)."""
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def citaj(path, varovania):
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    try:
        text = raw.decode("cp1250")             # staršie súbory z Windows (čeština, slovenčina)
        varovania.append(f"{rel(path)}: nie je v UTF-8 – čítané ako Windows-1250")
        return text
    except UnicodeDecodeError:
        varovania.append(f"{rel(path)}: nie je v UTF-8 – čítané s náhradou chybných znakov (diakritika môže chýbať)")
        return raw.decode("utf-8", errors="replace")


def polozky_md(path, text):
    """Riadok tabuľky = jedna položka (v denníku „#N (dátum)“), inak odsek; menovka s nadpisom."""
    dennik = os.path.basename(path) == "research_log.md"
    nadpis, odsek, od, out = "", [], 0, []

    def uzavri():
        if odsek:
            out.append((f"r. {od}" + (f" [{nadpis}]" if nadpis else ""), "\n".join(odsek)))

    for i, l in enumerate(text.splitlines(), 1):
        s = l.lstrip()
        if s.startswith("#"):
            uzavri(); odsek = []
            nadpis = s.strip("# ").strip()[:50]
            out.append((f"r. {i} (nadpis)", l))
            continue
        if s.startswith("|"):
            uzavri(); odsek = []
            m = re.match(r"\|\s*(\d+)\s*\|\s*([^|]*)\|", l) if dennik else None
            out.append((f"#{m.group(1)} ({m.group(2).strip()[:10]})" if m
                        else f"r. {i}" + (f" [{nadpis}]" if nadpis else ""), l))
            continue
        if not l.strip():
            uzavri(); odsek = []
            continue
        if not odsek:
            od = i
        odsek.append(l)
    uzavri()
    return out


def listy(o, cesta=""):
    """Objekt JSON / Python → (cesta poľa, text) pre každú hodnotu; kľúče slovníkov ako samostatné „(kľúč)“."""
    if isinstance(o, dict):
        for k, v in o.items():
            c = f"{cesta}.{k}" if cesta else str(k)
            if not isinstance(k, str) or not re.fullmatch(r"[a-z_]{1,20}", k):   # dátový kľúč, nie názov poľa
                yield (f"{c} (kľúč)", str(k))
            yield from listy(v, c)
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from listy(v, f"{cesta}[{i}]")
    elif o is not None:
        yield (cesta, str(o))


def menovka(o, inak):
    if isinstance(o, dict):
        for k in ("klic", "kluc", "id", "key"):
            if o.get(k):
                return str(o[k])
        if o.get("n"):
            return str(o["n"])[:45]
    return inak


def polozky_json(path, text):
    try:
        data = json.loads(text)
    except ValueError as e:      # poškodený súbor: hľadá sa aspoň v riadkoch textu
        VAROVANIA.append(f"{rel(path)} nie je platný JSON ({e}) – prehľadaný ako text po riadkoch")
        return [(f"r. {i} (text)", l) for i, l in enumerate(text.splitlines(), 1) if l.strip()]
    out = []
    if isinstance(data, list):
        for i, o in enumerate(data):
            m = menovka(o, f"[{i}]")
            out.extend((f"{m} · {c}" if c else m, t) for c, t in listy(o))
    elif isinstance(data, dict):
        for k, o in data.items():
            out.append((f"{k} (kľúč)", str(k)))
            out.extend((f"{k} · {c}" if c else str(k), t) for c, t in listy(o))
    else:
        out.append(("", str(data)))
    return out


def polozky_jsonl(path, text):
    out = []
    for i, l in enumerate(text.splitlines(), 1):
        if not l.strip():
            continue
        try:
            o = json.loads(l)
        except ValueError:
            out.append((f"r. {i} (nie je JSON)", l))
            continue
        m = f"r. {i}" + (f" (denník #{o['dennik']})" if isinstance(o, dict) and o.get("dennik") else "")
        out.extend((f"{m} · {c}", t) for c, t in listy(o))
    return out


def polozky_osoby(path, text):
    ns = {}
    povodny, sys.stdout = sys.stdout, open(os.devnull, "w")      # prípadné výpisy osoby.py nemiešať do výsledku
    try:
        exec(compile(text, path, "exec"), ns)     # osoby.py je dátový súbor projektu; tak ho čítajú všetky nástroje
    except (Exception, SystemExit) as e:  # noqa: BLE001 – akákoľvek chyba = neúplný výsledok
        raise Chyba(f"{rel(path)} sa nedá načítať ({type(e).__name__}: {e}) – výsledok by bol neúplný")
    finally:
        sys.stdout.close()
        sys.stdout = povodny
    out = []
    P = ns.get("P", {})
    if isinstance(P, dict):
        for k, p in P.items():
            m = f"osoba {k}" + (f" ({str(p.get('n', ''))[:40]})" if isinstance(p, dict) and p.get("n") else "")
            out.extend((f"{m} · {c}", t) for c, t in listy(p))
    for meno, hodnota in ns.items():
        if meno == "P" or not meno.isupper() or meno.startswith("_"):
            continue
        if isinstance(hodnota, (list, tuple)):
            for i, o in enumerate(hodnota):
                if meno == "SIDE" and isinstance(o, dict):
                    m = f"SIDE[{i}] k={o.get('k')}" + (f" ({str(o.get('n', ''))[:40]})" if o.get("n") else "")
                else:
                    m = f"{meno}[{i}]"
                out.extend((f"{m} · {c}" if c else m, t) for c, t in listy(o))
        elif isinstance(hodnota, dict):
            for k, o in hodnota.items():
                out.extend((f"{meno}[{k!r}] · {c}" if c else f"{meno}[{k!r}]", t) for c, t in listy(o))
    for i, l in enumerate(text.splitlines(), 1):          # komentáre exec nevidí
        if l.strip().startswith("#"):
            out.append((f"komentár r. {i}", l.strip()))
    return out


def polozky(path, text):
    b = os.path.basename(path).lower()
    if b == "osoby.py":
        return polozky_osoby(path, text)
    if b.endswith(".jsonl"):
        return polozky_jsonl(path, text)
    if b.endswith(".json"):
        return polozky_json(path, text)
    return polozky_md(path, text)


KOPIE = []      # kópie projektu v pracovni/ (majú vlastné data/osoby.py) – preskočené, len by zdvojovali výsledky


def prechadzaj(koren, bez_kopii=False):
    for k, adresare, mena in os.walk(koren):
        adresare[:] = sorted(d for d in adresare if d not in VYNECHANE_ADRESARE and not d.startswith("."))
        if bez_kopii:
            for d in list(adresare):
                if os.path.isfile(os.path.join(k, d, "data", "osoby.py")) or (
                        d == "data" and os.path.isfile(os.path.join(k, d, "osoby.py"))):
                    adresare.remove(d)
                    KOPIE.append(rel(os.path.join(k, d)))
        for m in sorted(mena):
            yield os.path.join(k, m)


def subory(extra, len_data):
    korene = [DATA] + ([] if len_data or not os.path.isdir(PRACOVNI) else [PRACOVNI])
    zoznam = [p for k in korene for p in prechadzaj(k, bez_kopii=(k == PRACOVNI))]
    vyslovne = set()
    for e in extra:
        p = next((os.path.realpath(c) for c in ([e] if os.path.isabs(e) else [os.path.abspath(e), os.path.join(ROOT, e)])
                  if os.path.exists(c)), None)
        if p is None:
            raise Chyba(f"--aj {e}: súbor ani priečinok neexistuje")
        if os.path.isdir(p):
            zoznam.extend(prechadzaj(p))
        else:
            zoznam.append(p)
            vyslovne.add(p)
    vidane, hladat, preskocene = set(), [], 0
    for p in zoznam:      # cesty z prechádzania sú pod skutočnou cestou projektu, výslovne zadané sú skutočné
        ap = os.path.abspath(p)
        if ap in vidane:
            continue
        vidane.add(ap)
        b = os.path.basename(ap).lower()
        if (b == "osoby.py" and os.path.dirname(ap) == DATA) or b.endswith(PODPOROVANE):
            hladat.append(ap)
        elif ap in vyslovne:                   # výslovne zadaný súbor iného typu: ako text, ak nie je binárny
            with open(ap, "rb") as fh:
                if b"\0" in fh.read(8192):
                    VAROVANIA.append(f"{rel(ap)}: binárny súbor (napr. .doc, .pdf) – neprehľadaný")
                else:
                    hladat.append(ap)
        else:
            preskocene += 1

    def kluc(p):
        b = os.path.basename(p)
        v_data = os.path.dirname(p) == DATA
        return (0 if p.startswith(DATA + os.sep) else 1,
                PREDNOST.index(b) if v_data and b in PREDNOST else len(PREDNOST), rel(p))
    return sorted(hladat, key=kluc), preskocene


# ---------------------------------------------------------------- hlavný program

def main(argv=None):
    ap = argparse.ArgumentParser(description="Hľadanie naprieč projektom (bez diakritiky, zjednotený pravopis).")
    ap.add_argument("dotaz")
    ap.add_argument("--aj", action="append", default=[])
    ap.add_argument("--len-data", action="store_true")
    ap.add_argument("--okno", type=int, default=220)
    ap.add_argument("--max", type=int, default=40)
    ap.add_argument("--vsetko", action="store_true")
    ap.add_argument("--vnutri", action="store_true")
    ap.add_argument("--presne", action="store_true")
    a = ap.parse_args(argv)
    try:
        slova = parse_dotaz(a.dotaz, a.vnutri, a.presne)
        files, preskocene = subory(a.aj, a.len_data)
    except Chyba as e:
        print(f"CHYBA: {e}", file=sys.stderr)
        return 2

    vysledky, rozdelene, pocty, varovania, chyby = [], [], [], VAROVANIA, []
    for p in files:
        try:
            text = citaj(p, varovania)
        except OSError as e:
            chyby.append(f"{rel(p)}: {e}")
            continue
        textovy = not p.lower().endswith((".json", ".jsonl")) and os.path.basename(p) != "osoby.py"
        if textovy and not prejde(text, slova, a.presne):   # rýchly filter celého súboru
            pocty.append((rel(p), 0))
            continue
        try:
            pol = polozky(p, text)
        except Chyba as e:
            chyby.append(str(e))
            continue
        if not textovy:     # JSON a osoby.py až po načítaní (\u-kódy a \n v reťazcoch sa v surovom texte nenájdu)
            if not prejde("\n".join(t for _, t in pol), slova, a.presne):
                pocty.append((rel(p), 0))
                continue
        n, trafene = 0, set()
        for men, t in pol:
            nal = najdi(t, slova, a.okno, a.presne)
            if nal:
                vysledky.append((rel(p), men, t, nal))
                trafene.add(men.split(" · ")[0])
                n += 1
        if not textovy and len(slova) > 1:   # slová v rôznych poliach tej istej položky (meno v n, rok vo f …)
            skupiny = {}
            for men, t in pol:
                skupiny.setdefault(men.split(" · ")[0], []).append((men, t))
            for ent, polia in skupiny.items():
                if ent in trafene or len(polia) < 2 or not prejde("\n".join(t for _, t in polia), slova, a.presne):
                    continue
                casti = []
                for slovo in slova:
                    for men, t in polia:
                        nal = najdi(t, [slovo], a.okno // 3, a.presne)
                        if nal:
                            casti.append((men, t, nal[0]))
                            break
                    else:        # slovo sa našlo len cez hranicu polí (spojený text) – nie je to výskyt
                        break
                else:
                    rozdelene.append((rel(p), ent, casti))
                    n += 1
        pocty.append((rel(p), n))

    if any(os.path.basename(c.split(" ")[0]) == "osoby.py" for c in chyby):
        for c in chyby:
            print(f"CHYBA: {c}", file=sys.stderr)
        return 2

    print("Hľadané (bez diakritiky a veľkosti písmen" + ("" if a.presne else ", zjednotený pravopis")
          + ("" if a.vnutri else ", od začiatku slova") + (f", slová v okne ±{a.okno} znakov" if len(slova) > 1 else "")
          + "): " + " + ".join("(" + " | ".join(x + "…" for x in alt) + ")" if len(alt) > 1 else alt[0] + "…"
                                for alt, _ in slova))
    print()
    limit = None if a.vsetko else a.max
    posledny = None
    for f, men, t, nal in (vysledky if limit is None else vysledky[:limit]):
        if f != posledny:
            print(f)
            posledny = f
        for j, (oa, ob, zvyr) in enumerate(nal[:3]):
            print(f"  {men if j == 0 else ''}\n      {uryvok(t, oa, ob, zvyr)}" if j == 0
                  else f"      {uryvok(t, oa, ob, zvyr)}")
        if len(nal) > 3:
            print(f"      (+{pocet(len(nal) - 3, 'ďalší výskyt', 'ďalšie výskyty', 'ďalších výskytov')} v tejto položke)")

    if rozdelene:
        if vysledky:
            print()
        print("Slová v rôznych poliach tej istej položky (napr. meno v jednom poli, rok v inom – prečítaj položku celú):")
        posledny = None
        for f, ent, casti in (rozdelene if limit is None else rozdelene[:limit]):
            if f != posledny:
                print(f)
                posledny = f
            print(f"  {ent}")
            for men, t, (oa, ob, zvyr) in casti:
                pole = men.split(" · ", 1)[1] if " · " in men else "(kľúč)"
                print(f"      [{pole}] {uryvok(t, oa, ob, zvyr)}")
        if limit is not None and len(rozdelene) > limit:
            print(f"  … a ďalších {len(rozdelene) - limit} položiek (--vsetko): "
                  + ", ".join(e for _, e, _ in rozdelene[limit:limit + 15])
                  + (" …" if len(rozdelene) > limit + 15 else ""))
    print()
    if vysledky or rozdelene:
        print("Výskyty po súboroch: " + ", ".join(f"{f} {n}" for f, n in pocty if n))
        if limit is not None and len(vysledky) > limit:
            print(f"Vypísané {limit} z {len(vysledky)} položiek (všetky: --vsetko; spresniť: dlhší koreň, ďalšie slovo"
                  " – meno, obec, rok – alebo --presne bez zjednotenia pravopisu). Nevypísané:")
            skryte = {}
            for f, men, _, _ in vysledky[limit:]:
                skryte.setdefault(f, []).append(men.split(" · ")[0])
            for i, (f, m) in enumerate(skryte.items()):
                if i == 30:
                    zvysok = list(skryte.values())[30:]
                    print(f"  … a ďalšie súbory: {len(zvysok)} "
                          f"({pocet(sum(len(x) for x in zvysok), 'položka', 'položky', 'položiek')}) – --vsetko")
                    break
                m = list(dict.fromkeys(m))
                print(f"  {f}: " + ", ".join(m[:10]) + (f" … (+{len(m) - 10})" if len(m) > 10 else ""))
    else:
        print("Reťazec sa v prehľadaných súboroch nevyskytuje. Neznamená to, že osoba v dátach ani v prameňoch nie je.")
        print("Skús ďalšie tvary: latinsky a nemecky (Andreas/Ondřej, -ius, -in, -ová), a/e a c/k/z, skratky, kratší koreň"
              + ("" if a.vnutri else ", koreň vnútri slova (--vnutri)") + ".")
    v_data = sum(1 for f, _ in pocty if f.startswith("data/"))
    v_prac = sum(1 for f, _ in pocty if f.startswith("pracovni/"))
    S = ("súbor", "súbory", "súborov")
    print("Prehľadané: data/ " + pocet(v_data, *S)
          + ("" if a.len_data or not os.path.isdir(PRACOVNI) else ", pracovni/ " + pocet(v_prac, *S))
          + (", ďalšie " + pocet(len(pocty) - v_data - v_prac, *S) if a.aj else "")
          + (f"; preskočené iného typu (obrázky, PDF, .doc …): {preskocene}" if preskocene else "") + ".")
    if KOPIE:
        print("Preskočené kópie projektu v pracovni/ (vlastné data/): " + ", ".join(KOPIE[:10])
              + (f" … (+{len(KOPIE) - 10})" if len(KOPIE) > 10 else "") + " – ak treba, --aj <priečinok>/data")
    chybaju = [z for z in ZAKLADNE if not os.path.exists(os.path.join(DATA, z))]
    if chybaju:
        print("Chýba (neprehľadané): " + ", ".join("data/" + z for z in chybaju))
    for c in chyby:
        print(f"Nedalo sa prečítať (neprehľadané): {c}")
    for v in varovania:
        print(f"Upozornenie: {v}")
    ine = sorted(d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d)) and not d.startswith(".")
                 and d not in ("data", "pracovni", "tools", "web", "node_modules", "__pycache__"))
    pridane = {os.path.realpath(c) for e in a.aj for c in ([e] if os.path.isabs(e) else [e, os.path.join(ROOT, e)])}
    ine = [d for d in ine if os.path.realpath(os.path.join(ROOT, d)) not in pridane]
    if ine:
        print("Nehľadalo sa v: " + ", ".join(d + "/" for d in ine) + " (ak treba, --aj <priečinok>).")
    return 0 if vysledky or rozdelene else 1


if __name__ == "__main__":
    import sys as _sys_utf8
    for _s in (_sys_utf8.stdout, _sys_utf8.stderr):   # UTF-8 výstup aj na Windows (konzola cp1252, -I ignoruje PYTHONUTF8)
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
