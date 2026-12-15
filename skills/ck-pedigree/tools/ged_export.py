#!/usr/bin/env python3
"""Export rodokmeňa do GEDCOM 5.5.1 (pre MyHeritage, Gramps, Ancestry a iné rodokmeňové programy).

Použitie (z koreňa projektu, na Windows `python -I -X utf8 tools/ged_export.py …`):
  python3 -I tools/ged_export.py                  -> pracovni/rodokmen.zip (rodokmen.ged + priečinok media/ s obrázkami)
  python3 -I tools/ged_export.py --slozka         -> pracovni/rodokmen/ (rodokmen.ged + media/ rovno rozbalené
                                                     – na import vo Family Tree Builderi alebo Gramps; cesty
                                                     k obrázkom absolútne, FTB relatívne nenačíta; výrezy
                                                     zápisov aj priamo pri osobe a zdroj = jeden zápis s výrezom,
                                                     FTB obrázky z citácií zahodí; obrázky v plnom
                                                     rozlíšení zo zdroje/, ako detail na webe)
  python3 -I tools/ged_export.py --bez-obrazku    -> pracovni/rodokmen.ged (len text, bez odkazov na obrázky)
  … --plne-rozliseni   pridá k zápisom aj výrezy v plnom rozlíšení (zdroje/); so --slozka zbytočné – tá berie
                       plné rozlíšenie rovno
  … --cp-v-miste       číslo domu aj do miesta udalosti („Holice čp. 112, okres Pardubice, …“) – pre MyHeritage,
                       ktorý adresu (ADDR) pri narodení, sobáši a úmrtí nezobrazí; ADDR ostane pre iné programy
  … --koren <číslo>    len táto osoba a jej predkovia (napr. --koren 3 = mamina strana); čísla osôb ostanú,
                       predvolený súbor pracovni/rodokmen_koren3.zip
  … --vystup <súbor>   iný výstup (.zip, s --bez-obrazku .ged, so --slozka priečinok; nie v priečinku web/)
  … --prepsat          prepísať existujúci výstup (inak nástroj skončí a nič nezmení; v priečinku len rodokmen.ged
                       a media/ – priečinok s inými súbormi neprepíše nikdy)
  … --zijici           aj údaje žijúcich a nedávno zomrelých – len na výslovné želanie používateľa (Claude sa vopred
                       opýta); do cudzej služby len s vedomím, že údaje dostane aj ona; nikdy na web
  … --rozdil <strom.ged>  zlúčenie so stromom na MyHeritage: len nové osoby (bez väzby ged) a kotvy (osoby zo
                       stromu, ku ktorým sa nové pripájajú; meno a dátumy zo stromu) + prehľad pracovni/rozdil_zmeny.md
                       (predvolený výstup pracovni/rozdil…); väzbu ged dá ged_import.py --ged-id
  … --se-zmenenymi     s --rozdil aj osoby zo stromu s novými zápismi a obrázkami (každá = ručné spojenie vo FTB)
  … --url              každý zápis z matriky je zdroj s odkazom na snímku: citácia má PAGE = adresa snímky (pole `odkaz`
                       zápisu, inak `url` zväzku) a zdroj sa volá „<názov zápisu> — <adresa>“ (MyHeritage ukáže
                       odkaz priamo v profile osoby); bez voľby sa nič nemení
  … --ciste            čistý export: bez poznámok (NOTE), udalosti len s dátumom a miestom (a len keď ich poznáme) a bez
                       bočných príbuzných s neistým vzťahom (do súboru len tí, čo sú zaradení do rodiny);
                       ochrana žijúcich ostáva

Boční príbuzní (SIDE) sa zaradia do rodín: „syn/dcéra/dieťa … (N)“ = dieťa osoby N, „brat/sestra/súrodenec … (N)“ =
súrodenec osoby N (aj české tvary; neistý vzťah sa nepripojí); výslovne cez zoznam RODINY v osoby.py (pozri
reference/data.md). Číta data/osoby.py, zaznamy.json, svazky.json, prepisy.json, mista.json, dokumenty.json a obrázky
z vyrezy/ (zdroje/). Rodiny odvodzuje z Kekulého čísel, fakty (`* 14. 2. 1890 Holice čp. 112`) prevádza na udalosti
GEDCOM. Zápis z matriky cituje pri udalosti len vtedy, keď sedí druh aj rok (krst syna v `r` otca nie je otcovo
narodenie); ostatné zápisy cituje pri osobe. Žijúci ostanú v strome len ako „Žijúca osoba“, zomrelí do 30 rokov ako
„Chránená osoba“ (bez údajov). Kotva v --rozdil má aj pri chránenej osobe meno a dátumy zo stromu (vracia len to, čo
strom už má). Na konci vypíše súhrn: čo v exporte je, čo vynechal a čo sa nepodarilo previesť.
"""
import datetime, json, os, re, shutil, sys, unicodedata, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepridá priečinok nástroja
import zijuci   # noqa: E402 – spoločný odhad pri osobe bez roku narodenia (horna_hranica, pribuzny_moze_zit)

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
DATA = os.path.join(ROOT, "data")
VYREZY = os.path.join(ROOT, "vyrezy")
ZDROJE = os.path.join(ROOT, "zdroje")

MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
STATUS = {"doc": "doložené matrikou", "prob": "pravdepodobné", "fam": "údaj od rodiny",
          "mh": "len z cudzieho rodokmeňa", "unk": "neznáme"}
QUAY = {"doc": "3", "prob": "2"}
KIND_EVENT = {"N": "BIRT", "O": "MARR", "Z": "DEAT"}
MARKERS = {"*": "BIRT", "†": "DEAT", "×": "MARR"}
DATE_TOKEN = re.compile(r"^(?:asi|≈\S*|cca|kolem|okolo|před|pred|po|mezi|medzi|od|a|do|[\d./–-]+,?)$")
NOT_OCCU = ("dcera", "syn ", "vdova", "vdovec", "bratr", "sestra", "manžel", "nemanžel", "provd", "roz.", "žil",
            "bydl", "zemřel", "narozen", "pohřben", "křtěn", "táž osoba",
            "dcéra", "brat ", "vyd.", "vydat", "rod.", "býval ", "bývala ", "bydlisk", "zomrel", "narod", "pochovan",
            "pokrsten", "krsten", "tá istá osoba")
LIVING_NOTE = ("žijící", "žijúci", "žijúca", "žijúce")   # poznámka žijúcej osoby (staré české aj nové slovenské)
SAME_PERSON = ("TÁŽ OSOBA", "TÁ ISTÁ OSOBA")             # fakt aliasu SAME „TÁŽ OSOBA jako 140“
MARRIED = re.compile(r"(?:provd|vyd)\.\s+(\S+)")         # priezvisko po sobáši: „provd. Nováková“, „vyd. Nováková“
PROTECT_DEATH_YEARS = 30    # nedávno zemřelí (stejná lhůta jako u archivu pro úmrtí)
LIVING_BIRTH_YEARS = 100    # bez úmrtí a narozen v posledních 100 letech = žijící
PROTECTED_RECORD = "zápis s chránenou osobou"   # názov zápisu chránenej osoby v GEDCOM-e (bez mena a roku)
RECENT_YEARS = 100          # poznámky a příčiny úmrtí jen u lidí starších než ~100 let
CLOUD = ("Google Drive", "Můj disk", "My Drive", "GoogleDrive", "OneDrive", "Dropbox", "iCloud", "Mobile Documents")


# ---------- pomocné ----------

def jload(name, default):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def load_people():
    ns = {}
    exec(open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read(), ns)
    for name, default in (("P", {}), ("SIDE", []), ("SAME", {}), ("RODINY", [])):
        ns.setdefault(name, default)
    return ns


def note_text(n):
    """Poznámka osoby: reťazec, alebo zoznam oddielov [(nadpis, text | [odrážky]), …] → prostý text „Nadpis: text …“."""
    if isinstance(n, str) or not n:
        return n or ""
    return " ".join(h + ": " + (" ".join(x) if isinstance(x, (list, tuple)) else x) for h, x in n)


SUFFIX = re.compile(r"(?i)(starší|mladší|st\.|ml\.|senior|junior|sen\.|jun\.)")


def clean_name(n):
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", n).replace("?", "")).strip()


def split_name(n):
    """„Josef Novák starší“ → („Josef“, „Novák“, „starší“); prívlastok starší/st./mladší/ml. nie je priezvisko (je to NSFX)."""
    parts = n.split()
    nsfx = ""
    if len(parts) >= 3 and SUFFIX.fullmatch(parts[-1]):
        nsfx = parts.pop()
    if len(parts) <= 1:
        return (parts[0] if parts else ""), "", nsfx
    return " ".join(parts[:-1]), parts[-1], nsfx


def name_lines(given, surname, nsfx="", typ=None):
    """NAME s GIVN, SURN a NSFX (a prípadne TYPE)."""
    val = f"{given} /{surname}/" + (f" {nsfx}" if nsfx else "")
    L = ["1 NAME " + val.replace("  ", " ")]
    if typ:
        L.append(f"2 TYPE {typ}")
    if given:
        L.append(f"2 GIVN {given}")
    if surname:
        L.append(f"2 SURN {surname}")
    if nsfx:
        L.append(f"2 NSFX {nsfx}")
    return L


def rid(x):
    """Odkaz na osobu: číslo z osoby.py → @I<číslo>@, boční príbuzný (kľúč „X<poradie>“) → @X<poradie>@."""
    return f"@I{x}@" if isinstance(x, int) else f"@{x}@"


# Boční příbuzní do rodin – vzory vztahu v textu SIDE (jméno `n` a text `t`)
UNSURE = re.compile(r"možná|možno|snad|snáď|\bazda\b|kandidát|nevlastn|\bnení\b|\bnie je\b|\bne\b|\bnie\b|\?", re.I)
CHILD = re.compile(r"\b(syn|dcera|dcéra|dítě|dieťa|synek|dcerka|synček|dcérka)\b[^()\n]{0,80}?\((\d+)\)", re.I)
SIB = re.compile(r"\b(bratr|brat|sestra|sourozen\w*|súroden\w*)\b[^()\n]{0,80}?\((\d+)\)", re.I)
SEX_WORD = {"syn": "M", "synek": "M", "synček": "M", "bratr": "M", "brat": "M", "dcera": "F", "dcéra": "F", "dcerka": "F",
            "dcérka": "F", "sestra": "F"}


def side_relation(s):
    """(„child“, N, pohlavie) = dieťa osoby N, („sib“, N, pohlavie) = súrodenec osoby N podľa textu n a t; neistý vzťah
    (UNSURE) alebo žiadny → None. „pravdepodobne brat“ sa pripojí."""
    for text in (s.get("n", ""), s.get("t", "")):
        best = None
        for kind, rx in (("child", CHILD), ("sib", SIB)):
            m = rx.search(text)
            if m and (best is None or m.start() < best[2].start()):
                best = (kind, int(m.group(2)), m)
        if best:
            kind, x, m = best
            win = text[max(0, m.start() - 30):m.end()]
            if UNSURE.search(win.replace("?", "")) or "?" in m.group(0):
                return None
            return kind, x, SEX_WORD.get(m.group(1).lower(), "U")
    head = re.split(r",", s.get("n", ""), maxsplit=1)
    if len(head) == 2 and s.get("k") and not UNSURE.search(head[1]):
        m = re.search(r"\b(bratr|brat|sestra)\b", head[1], re.I)
        if m:
            return "sib", s["k"], SEX_WORD[m.group(1).lower()]
    return None


def side_name(n):
    """Meno bočného príbuzného bez popisu: „Marie Nováková, rozená Pokorná (1858)“ → (krstné, priezvisko, prípona, rodné)."""
    n = re.sub(r"\s*\([^)]*\)", "", n).strip()
    m = re.match(r"^(.*?),\s*(?:rodená|rodena|rozená|roz\.|rod\.)\s+(\S+)", n)
    maiden = None
    if m:
        n, maiden = m.group(1), m.group(2)
    else:
        n = re.split(r"\s+[–—-]\s+|,|;|:", n)[0]
    given, sur, nsfx = split_name(n.strip())
    return given, sur, nsfx, maiden


def side_group(s):
    """Záznam SIDE, ktorý nie je jedna osoba (skupina súrodencov, pár, upozornenie „POZOR – iný pár“)."""
    n = s.get("n", "")
    head = re.sub(r"\s*\([^)]*\)", "", n)
    head = re.split(r"\s+[–—-]\s+|;|:", head)[0]
    sur = side_name(n)[1]
    return (n.strip().upper().startswith("POZOR") or not sur or "×" in head
            or re.search(r"\s(?:a|i)\s+[A-ZÁÄČĎÉÍĹĽŇÓÔŔŘŠŤÚŮÝŽ]|\brodina\b", head) is not None
            or re.search(r"\),\s*[A-ZÁÄČĎÉÍĹĽŇÓÔŔŘŠŤÚŮÝŽ][a-záäčďéěíĺľňóôŕřšťúůýž]+\s*\(", n) is not None)


def side_facts(s):
    """Fakty bočného príbuzného: z poľa f, inak zo zátvorky v mene „(* 17. 7. 1858 Holice, † 1927)“ alebo „(1865–1920)“."""
    out = list(s.get("f", []))
    n = s.get("n", "")
    if not any(x.strip().startswith("*") for x in out):
        m = re.search(r"\(\s*\*\s*([^,;)]+)", n)
        if m:
            out.append("* " + m.group(1).strip())
        else:
            m = re.search(r"\(\s*(?:asi\s+)?(\d{4})\s*[–-]\s*(\d{4})\s*\)", n)
            if m:
                out.append("* " + m.group(1))
                if not any(x.strip().startswith("†") for x in out):
                    out.append("† " + m.group(2))
    if not any(x.strip().startswith("†") for x in out):
        m = re.search(r"†\s*([^,;)]+)", n)
        if m:
            out.append("† " + m.group(1).strip())
    return out


def placeholder(p):
    return p["n"].startswith(("otec neuveden", "matka neuvedena", "otec neuvedený", "matka neuvedená")) or p["n"] in ("", "?")


def is_portrait(key):
    """Portrét osoby = dokument s „portret“ kdekoľvek v názve (bez ohľadu na diakritiku a veľkosť písmen) a jednou osobou."""
    name = unicodedata.normalize("NFD", os.path.basename(key))
    return "portret" in "".join(c for c in name if not unicodedata.combining(c)).casefold()


def year(text):
    m = re.search(r"\d{4}", text or "")
    return int(m.group()) if m else None


def chunks(s, n=240):
    """Dlhý text na kusy pre CONC (GEDCOM 5.5.1 má riadok najviac 255 znakov); nedelí pri medzere, aby sa nestratila."""
    out = []
    while len(s) > n:
        i = n
        while i > n // 2 and (s[i - 1].isspace() or s[i].isspace()):
            i -= 1
        out.append(s[:i])
        s = s[i:]
    return out + [s]


def gtext(level, tag, value):
    out = []
    for k, line in enumerate((value or "").replace("\r", "").split("\n")):
        parts = chunks(line.rstrip())
        head = f"{level} {tag}" if k == 0 else f"{level + 1} CONT"
        out.append(f"{head} {parts[0]}" if parts[0] else head)
        out += [f"{level + 1} CONC {p}" for p in parts[1:]]
    return out


# ---------- data a místa ----------

def _one_date(t):
    t = t.strip().rstrip(",")
    m = re.fullmatch(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{3,4})", t)
    if m and 1 <= int(m[1]) <= 31 and 1 <= int(m[2]) <= 12:
        return f"{int(m[1])} {MONTHS[int(m[2]) - 1]} {m[3]}"
    m = re.fullmatch(r"(\d{1,2})\s*[./]\s*(\d{3,4})", t)     # „3/1867“, „8. 1945“ = měsíc a rok
    if m and 1 <= int(m[1]) <= 12:
        return f"{MONTHS[int(m[1]) - 1]} {m[2]}"
    if re.fullmatch(r"\d{3,4}", t):
        return t
    return None


def ged_date(text):
    """České alebo slovenské dátum → GEDCOM. Vracia (hodnota, prevedené); čo nejde previesť, je fráza v zátvorkách."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    if not t:
        return "", True
    t = re.sub(r"^≈\s*", "asi ", t)
    m = re.fullmatch(r"(?:mezi|medzi|od) (.+?) (?:a|do|–|-) (.+)", t)
    if m and _one_date(m[1]) and _one_date(m[2]):
        return f"BET {_one_date(m[1])} AND {_one_date(m[2])}", True
    for pre, tag in (("asi ", "ABT"), ("cca ", "ABT"), ("kolem ", "ABT"), ("okolo ", "ABT"), ("před ", "BEF"),
                     ("pred ", "BEF"), ("po ", "AFT")):
        if t.startswith(pre) and _one_date(t[len(pre):]):
            return f"{tag} {_one_date(t[len(pre):])}", True
    v = _one_date(t)
    if v:
        return v, True
    return "(" + t.replace("(", "").replace(")", "") + ")", False


class Places:
    """Obce z mista.json (výraz `re`) → názov pre PLAC a súradnice."""

    def __init__(self, mista):
        self.items = []
        for name, e in mista.items():
            if e.get("hypoteza"):
                continue
            try:
                rx = re.compile(e.get("re") or re.escape(name))
            except re.error:
                continue
            self.items.append((name, e, rx))

    def find(self, text):
        """Najskoršia (pri zhode najdlhšia) nájdená obec → (názov, záznam, text bez celých slov názvu)."""
        best = None
        for name, e, rx in self.items:
            m = rx.search(text)
            if m and (best is None or (m.start(), -(m.end() - m.start())) < (best[0], -best[1])):
                best = (m.start(), m.end() - m.start(), name, e)
        if not best:
            return None, None, text
        s, e = best[0], best[0] + best[1]
        while s > 0 and text[s - 1].isalnum():     # „Holic“ v „Holicích“ – odebrat celé slovo
            s -= 1
        while e < len(text) and text[e].isalnum():
            e += 1
        return best[2], best[3], re.sub(r"\s+", " ", text[:s] + " " + text[e:]).strip()

    @staticmethod
    def plac(name, e):
        """Plný názov z OpenStreetMap (bez PSČ), keď začína názvom obce; inak len názov."""
        parts = [p.strip() for p in (e.get("osm") or "").split(",") if p.strip()]
        parts = [p for p in parts if not re.fullmatch(r"\d{3} ?\d{2}", p)]
        return ", ".join(parts) if parts and parts[0] == name else name


def parse_fact(fact, places, partner_names=()):
    """„* 14. 2. 1890 Holice čp. 112 (pozn.)“ → udalosť. Vracia dict alebo None (fakt bez značky)."""
    fact = fact.strip()
    tag = MARKERS.get(fact[:1])
    if not tag:
        return None
    tokens = fact[1:].split()
    i = 0
    while i < len(tokens) and DATE_TOKEN.match(tokens[i]):
        i += 1
    date_text, rest = " ".join(tokens[:i]).rstrip(","), " ".join(tokens[i:])
    date, ok = ged_date(date_text)
    notes = [n.strip() for n in re.findall(r"\(([^)]*)\)", rest) if n.strip()]
    rest = re.sub(r"\s*\([^)]*\)", "", rest)
    head, _, extra = rest.partition(",")
    addr = None
    m = re.search(r"\b(?:čp\.|č\.\s?p\.)\s*(\d+\w*)", head)
    if m:
        addr = "čp. " + m[1]
        head = head[:m.start()] + " " + head[m.end():]
    if tag == "MARR":
        for pn in partner_names:
            if pn and pn in head:
                head = head.replace(pn, " ")
    head = re.sub(r"\s+", " ", head).strip()
    name, entry, left = places.find(head) if head else (None, None, "")
    if name:
        plac = Places.plac(name, entry)
        if left and tag != "MARR":              # u sňatku je zbytek jméno partnera
            notes.append(left)
    else:
        plac, entry = head, None
        if tag == "MARR" and len(head.split()) >= 3:   # „Holice Kateřina Ryšavá“ s neznámou obcí: konec je jméno partnera
            plac = " ".join(head.split()[:-2])
        if plac and not plac[:1].isupper():            # „v Holicích“ – nejde o název obce, jen poznámka
            notes.append(plac)
            plac = ""
    return dict(tag=tag, date=date, date_ok=ok, date_text=date_text, plac=plac, place=entry, addr=addr,
                notes=notes, extra=extra.strip(), raw=fact, year=year(date_text))


def pocet(n, jeden, dva, vela):
    """Počet so slovenským tvarom: 1 osoba, 2–4 osoby, 5 a viac (aj 0) osôb."""
    return f"{n} " + (jeden if n == 1 else dva if 2 <= n <= 4 else vela)


def coord(v, pos, neg):
    return f"{pos if v >= 0 else neg}{abs(v):.4f}"


# ---------- soukromí ----------

def death_year(fact):
    """Rok úmrtia z textu faktu „†“, keď dátum nejde previesť („† 14. februára 2011 Holice“): prvý rok za krížom."""
    m = re.search(r"(?<!\d)(1\d{3}|20\d{2})(?!\d)", fact or "")
    return int(m[1]) if m else None


def life_years(p, events):
    # „† manžel Karel 1999“ je úmrtie niekoho iného (zijuci._vlastny_kriz_faktu)
    events = [e for e in events if e["tag"] != "DEAT" or zijuci._vlastny_kriz_faktu(e["raw"])]
    by = next((e["year"] for e in events if e["tag"] == "BIRT" and e["year"]), None)
    umrtia = [e["year"] or death_year(e["raw"]) for e in events if e["tag"] == "DEAT"]
    dy = next((r for r in umrtia if r), None)
    died = any(e["tag"] == "DEAT" for e in events)
    y = re.sub(r"(\d{4})\s*[-—]\s*", r"\1–", (p.get("y") or "").strip())   # „1920-2005“ = „1920–2005“
    head, dash, tail = y.partition("–")
    if y.startswith("†"):
        died, dy = True, dy or year(y)
    elif dash and year(tail) and not re.search(r"\bpo\b", tail):
        died, dy = True, dy or year(tail)
    if by is None and not y.startswith(("†", "?")) and year(head):
        by = year(head)
    return by, dy, died


BORN_YEAR = re.compile(r"\*\s*(?:asi\s*|cca\s*|okolo\s*|~\s*)?(?:\d{1,2}\.\s*){0,2}(?:[^\W\d_]+\s+)?(\d{4})")


def born_years(text):
    """Roky za „*“ v texte: „* 1990“, „* 14. 2. 1955“, „* 14. februára 1955“, „* asi 1985“."""
    return [int(y) for y in BORN_YEAR.findall(text or "")]


def is_protected(p, events, now, horna=False):
    """horna = najneskorší možný rok narodenia osoby bez známeho roku (zijuci.horna_hranica; None = nedá sa odhadnúť,
    False = neodhadovať)."""
    if note_text(p.get("note")).strip().lower().startswith(LIVING_NOTE):
        return True
    by, dy, died = life_years(p, events)
    if by is None:   # dátum, ktorý parse_fact nepozná („* 14. februára 1955“) – rok aspoň z textu faktu
        by = next(iter(born_years(" ".join(str(f) for f in p.get("f", []) if str(f).lstrip().startswith("*")))), None)
    if died:
        if dy is None:   # „† ?“ – zomrel, nevieme kedy: chrániť, ak sa narodil v posledných 100 rokoch
            if by is None:   # nepoznáme ani narodenie: odhad ako pri osobe bez roku
                return horna is not False and (horna is None or now - horna <= LIVING_BIRTH_YEARS)
            return now - by <= LIVING_BIRTH_YEARS
        return now - dy <= PROTECT_DEATH_YEARS
    if by is None:   # bez roku narodenia a bez úmrtia: chrániť, kým sa nedá vylúčiť, že žije (nielen pri st="fam")
        return p.get("st") == "fam" or (horna is not False and (horna is None or now - horna <= LIVING_BIRTH_YEARS))
    return now - by <= LIVING_BIRTH_YEARS


def side_is_protected(s, now, events=None):
    """Bočný príbuzný: chránený podľa faktov a mena („(* 1990)“, „(1865–1920)“), roku za „*“ v texte („dcéra (2),
    * 1990, býva v Bratislave“) a slova „žijúci/žijúca…“ kdekoľvek v mene alebo texte."""
    n, t = s.get("n", ""), s.get("t") or ""
    if any(w in (n + " " + t).lower() for w in LIVING_NOTE):
        return True
    if events is None:
        events = [e for e in (parse_fact(f, Places({})) for f in side_facts(s)) if e and e["tag"] in ("BIRT", "DEAT")]
    by, dy, died = life_years({"y": ""}, events)
    if died:   # pôvodné pravidlo (ostáva celé – nové len pridáva ochranu)
        prot = dy is not None and now - dy <= PROTECT_DEATH_YEARS
    else:
        prot = by is not None and now - by <= LIVING_BIRTH_YEARS
    prot = prot or side_protected(n, now)
    if not died or dy is None:   # rok za „*“ v texte; pri „† ?“ bez roku aj tak chrániť mladých
        prot = prot or any(now - y <= LIVING_BIRTH_YEARS for y in born_years(t) + ([by] if by else []))
    return prot


def side_unknown(s, events=None):
    """Bočný príbuzný, pri ktorom nepoznáme rok narodenia ani úmrtie (žiadny rok v mene, žiadne „*“ ani „†“)."""
    n, t = s.get("n", ""), s.get("t") or ""
    if events is None:
        events = [e for e in (parse_fact(f, Places({})) for f in side_facts(s)) if e and e["tag"] in ("BIRT", "DEAT")]
    by, _dy, died = life_years({"y": ""}, events)
    _z, ys, zomrel, _b = zijuci.osoba_SIDE(s)
    return by is None and not died and not ys and not zomrel and not born_years(t) and not re.search(r"\b\d{4}\b", n)


def side_protected(n, now):
    """Boční príbuzný „Josef Novák (1865–1920)“: chránený, keď môže žiť alebo zomrel nedávno."""
    ys = [int(x) for x in re.findall(r"\b\d{4}\b", n)]
    if not ys:
        return False
    if len(ys) == 1 and "†" not in n:
        return now - ys[0] <= LIVING_BIRTH_YEARS
    return now - ys[-1] <= RECENT_YEARS


# ---------- export ----------

class Export:
    def __init__(self, with_images=True, full_res=False, living=False, now=None, root=None, cp_in_place=False,
                 url=False, clean=False):
        self.with_images, self.full_res, self.living, self.root = with_images, full_res, living, root
        self.cp_in_place = cp_in_place
        self.url_mode, self.clean = url, clean   # --url: odkaz na snímek v citaci a názvu zdroje; --ciste: bez poznámek
        self.now = now or datetime.date.today().year
        self.media = {}            # cesta v ZIP → zdrojový soubor
        self.file_base = None      # s --slozka: FILE jako absolutní cesta do této složky (FTB relativní nenačte)
        self.cutouts_on_person = False  # s --slozka: výřezy zápisů i přímo u osoby (FTB obrázky z citací zahodí)
        self._cited = None         # výřezy zapsané v citacích právě zpracovávané osoby
        self.personal_photo = False  # s --slozka: portrét i jako osobní fotka FTB (okénko osoby ve stromu)
        self.photo_rin = 500000    # čísla fotek jako FTB (MH:P500001…); malá čísla kolidují s čísly, která FTB dá
                                   # ostatním obrázkům při importu – osobní fotka pak ukáže prázdný soubor
        self.prefer_full = False   # s --slozka: obrázek v plném rozlišení ze zdroje/, je-li (jinak vyrezy/)
        self.source_per_record = False  # s --slozka: zdroj = jeden zápis s výřezem (FTB dá obrázek ke zdroji, ne k citaci)
        self.diff_path = None      # --rozdil <strom.ged>: jen nové osoby, kotvy (a se --se-zmenenymi změněné)
        self.with_changed = False
        self.warn, self.unparsed, self.missing = [], [], set()
        self.stats = dict(protected=0, notes_skipped=0, side_skipped=0, docs_skipped=0,
                          rec_protected=set(), causes_skipped=0, unknown=[])   # unknown: chránení len pre chýbajúci rok

    # --- načtení ---
    def load(self):
        ns = load_people()
        self.P, self.SAME, self.SIDE = ns["P"], dict(ns["SAME"]), ns["SIDE"]
        self.RODINY = ns["RODINY"]
        if 1 not in self.P:
            sys.exit("V data/osoby.py chýba východisková osoba (číslo 1).")
        self.rok_P = {}   # rok narodenia priamych predkov – odhad pri osobách bez roku (zijuci.horna_hranica)
        for k, p in self.P.items():
            ys = zijuci.osoba_P(k, p)[1] if isinstance(p, dict) else []
            if ys:
                self.rok_P[k] = max(ys)
        self.places = Places(jload("mista.json", {}))
        self.recs = {z["klic"]: z for z in jload("zaznamy.json", []) if z.get("klic")}
        self.svazky = jload("svazky.json", {})
        self.prepisy = jload("prepisy.json", {})
        self.docs = jload("dokumenty.json", [])
        P, SAME = self.P, self.SAME
        for a, c in list(SAME.items()):
            if c not in P or placeholder(P[c]):
                self.warn.append(f"SAME {a} -> {c}: osoba {c} je zástupná alebo chýba, alias vynechaný")
                del SAME[a]
        self.persons = [k for k in sorted(P) if k not in SAME and not placeholder(P[k])]
        if self.root is not None:
            r = SAME.get(self.root, self.root)
            if r not in P or placeholder(P[r]):
                sys.exit(f"--koren {self.root}: osoba s týmto číslom v data/osoby.py nie je (alebo je zástupná).")
            self.root = r
            inc = self.subtree(r)
            self.persons = [k for k in self.persons if k in inc]
        self.pset = set(self.persons)
        self.aliases = {}
        for a, c in SAME.items():
            self.aliases.setdefault(c, []).append(a)

    def subtree(self, r):
        """Čísla osoby r a všetkých jej predkov (k >> d == r). Alias SAME vnútri, ktorého hlavná osoba leží v inej
        vetve, pridá aj ju a jej predkov – je to tá istá osoba."""
        def under(k, c):
            d = k.bit_length() - c.bit_length()
            return d >= 0 and k >> d == c
        cisla = set(self.P) | set(self.SAME)   # alias nemusí mít v P vlastní řádek (reference/data.md)
        inc = {k for k in cisla if under(k, r)}
        changed = True
        while changed:
            changed = False
            for a, c in self.SAME.items():
                if a in inc and c not in inc:
                    inc |= {k for k in cisla if under(k, c)}
                    changed = True
        return inc

    def canon(self, k):
        k = self.SAME.get(k, k)
        return k if k in self.pset else None

    def sex(self, k):
        if k == 1:
            return "F" if self.P[1].get("sex") == "F" else "M"
        return "M" if k % 2 == 0 else "F"

    def partner_names(self, k):
        out = []
        for c in {k ^ 1} | {a ^ 1 for a in self.aliases.get(k, [])}:
            c = self.canon(c)
            if c:
                out.append(self.P[c]["n"])
        return out

    def records_of(self, k):
        rs = list(self.P[k].get("r", []))
        for a in self.aliases.get(k, []):
            rs += self.P.get(a, {}).get("r", [])   # alias bez vlastního řádku v P nemá vlastní zápisy
        return [r for r in dict.fromkeys(rs) if r in self.recs]

    def rec_year(self, key):
        z = self.recs[key]
        m = re.search(r"_(\d{4})$", key)
        return year(z.get("datum")) or (int(m[1]) if m else None)

    # --- příprava osob ---
    def prepare(self):
        self.info = {}
        for k in self.persons:
            p = self.P[k]
            facts = [f for f in p.get("f", []) if not f.startswith(SAME_PERSON)]
            events, free, marr = [], [], []
            for f in facts:
                e = parse_fact(f, self.places, self.partner_names(k))
                if e is None:
                    free.append(f.strip())
                elif e["tag"] == "MARR":
                    marr.append(e)
                else:
                    events.append(e)
                if e is not None and not e["date_ok"]:
                    self.unparsed.append(f"{k} {p['n']}: dátum „{e['date_text']}“ vo fakte „{f}“")
            prot = not self.living and is_protected(p, events, self.now,
                                                    zijuci.horna_hranica(k, p, self.rok_P, self.SAME))
            by, dy, died = life_years(p, events)
            if prot and by is None and not died and p.get("st") != "fam" \
                    and not is_protected(p, events, self.now):
                self.stats["unknown"].append(f"{k} {p.get('n', '')}")
            recent = not self.living and (dy or by or 0) >= self.now - RECENT_YEARS
            self.info[k] = dict(events=events, free=free, marr=marr, protected=prot, recent=recent, died=died)
            if prot:
                self.stats["protected"] += 1
                self.stats["rec_protected"].update(self.records_of(k))

    # --- rodiny ---
    def families(self):
        fams = {}
        for k in self.persons:   # rodič zapsaný jen jako alias SAME (bez řádku v P) je hlavní osoba – dítě se k ní připojí
            fa = self.canon(2 * k) if 2 * k in self.P or 2 * k in self.SAME else None
            mo = self.canon(2 * k + 1) if 2 * k + 1 in self.P or 2 * k + 1 in self.SAME else None
            if not fa and not mo:
                continue
            fams.setdefault((fa, mo), []).append(k)
        self.fams = []
        for n, ((fa, mo), kids) in enumerate(sorted(fams.items(), key=lambda x: min(x[1])), 1):
            self.fams.append(dict(id=f"@F{n}@", h=fa, w=mo, c=sorted(set(kids))))
        self.index_fams()
        self.side, self.sidep = [], {}
        if not self.diff_path:
            self.side_families()

    def index_fams(self):
        self.famc, self.fams_of = {}, {}
        for f in self.fams:
            for c in f["c"]:
                self.famc.setdefault(c, []).append(f["id"])
            for x in (f["h"], f["w"]):
                if x:
                    self.fams_of.setdefault(x, []).append(f["id"])

    # --- boční příbuzní v rodinách (SIDE a RODINY) ---
    def side_families(self):
        """Do rodín zaradí bočných príbuzných: výslovne podľa RODINY, inak podľa textu SIDE („syn … (N)“, „brat … (N)“).
        Kto je zaradený, je v súbore ako osoba (kľúč „X<poradie v SIDE>“); ostatní ostávajú len poznámkou pri osobe."""
        ids = {}
        for i, s in enumerate(self.SIDE, 1):
            if s.get("id") and s["id"] not in ids:
                ids[s["id"]] = f"X{i}"
        sex_hint = {}

        def ref(x):
            if isinstance(x, int):
                return self.canon(x)
            return ids.get(x)

        def new_fam(h, w, kids):
            f = dict(id=f"@F{len(self.fams) + 1}@", h=h, w=w, c=list(dict.fromkeys(kids)))
            self.fams.append(f)
            return f

        used, rod_ids = set(), set()
        for rd in self.RODINY:
            if not isinstance(rd, dict):
                continue
            rod_ids |= {x for x in [rd.get("husb"), rd.get("wife"), *rd.get("deti", [])] if isinstance(x, str)}
            h, w = ref(rd.get("husb")), ref(rd.get("wife"))
            kids = [c for c in (ref(x) for x in rd.get("deti", [])) if c]
            members = [m for m in (h, w, *kids) if m]
            if self.root is not None and not any(isinstance(m, int) for m in members):
                continue    # --koren: rodina bez nikoho z vybrané větve
            fam = next((f for f in self.fams if (f["h"], f["w"]) == (h, w) and (h or w)), None)
            if fam is None:
                if not ((h or w) and (kids or (h and w))):
                    continue
                fam = new_fam(h, w, [])
            for c in kids:
                if c not in fam["c"]:
                    fam["c"].append(c)
            if rd.get("rozvod"):
                fam["rozvod"] = True
            if rd.get("misto"):
                fam["misto"] = str(rd["misto"])
            if h and isinstance(rd.get("husb"), str):
                sex_hint.setdefault(h, "M")
            if w and isinstance(rd.get("wife"), str):
                sex_hint.setdefault(w, "F")
            used |= {m for m in members if isinstance(m, str)}
        self.index_fams()
        sibs = {}
        for i, s in enumerate(self.SIDE, 1):
            key = f"X{i}"
            if key in used or s.get("id") in rod_ids or side_group(s):
                continue
            rel = side_relation(s)
            x = self.canon(rel[1]) if rel else None
            if x is None:
                continue
            kind, _, hint = rel
            fam = None
            if kind == "child":
                mine = [f for f in self.fams if x in (f["h"], f["w"])]
                fam = next((f for f in mine if self.canon(x ^ 1) in (f["h"], f["w"])), mine[0] if mine else None)
            elif self.famc.get(x):
                fam = next(f for f in self.fams if f["id"] == self.famc[x][0])
            else:
                fam = sibs.get(x) or new_fam(None, None, [x])    # rodiče nejsou známi: rodina jen se sourozenci
                sibs[x] = fam
            if fam is None:
                continue
            fam["c"].append(key)
            used.add(key)
            sex_hint.setdefault(key, hint)
        self.index_fams()
        for i, s in enumerate(self.SIDE, 1):
            key = f"X{i}"
            if key in self.famc or key in self.fams_of:
                self.prepare_side(key, s, sex_hint.get(key, "U"))
                self.side.append(key)

    def side_unknown_protected(self, s, events=None):
        """Bočný príbuzný bez roku narodenia a bez úmrtia pri osobe, ktorej príbuzní ešte môžu žiť."""
        return side_unknown(s, events) and zijuci.pribuzny_moze_zit(self.canon(s.get("k")), self.P, self.rok_P,
                                                                     self.SAME, self.now)

    def prepare_side(self, key, s, hint):
        given, sur, nsfx, maiden = side_name(s.get("n", ""))
        events = [e for e in (parse_fact(f, self.places) for f in side_facts(s)) if e and e["tag"] in ("BIRT", "DEAT")]
        by, dy, died = life_years({"y": ""}, events)
        prot = not self.living and side_is_protected(s, self.now, events)
        if not self.living and not prot and self.side_unknown_protected(s, events):
            prot = True
            self.stats["unknown"].append(f"pri {s.get('k')}: {s.get('n', '')}")
        recs = [r for r in s.get("r", []) if r in self.recs]
        sex = s.get("sex") if s.get("sex") in ("M", "F") else hint
        self.sidep[key] = dict(s=s, name=(given, sur, nsfx, maiden), recs=recs, sex=sex)
        self.info[key] = dict(events=events, free=[], marr=[], protected=prot, recent=prot, died=died)
        if prot:
            self.stats["protected"] += 1
            self.stats["rec_protected"].update(recs)

    def marriage(self, f):
        """Sobáš páru: fakt „×“ menujúci partnera; z oboch vezme najpresnejší dátum a miesto."""
        h, w = f["h"], f["w"]
        if not h or not w or not isinstance(h, int) or not isinstance(w, int):
            return None, []
        cands = []
        for k, other in ((h, w), (w, h)):
            surname = (self.P[other]["n"].split() or [""])[-1].strip("()?")
            for e in self.info[k]["marr"]:
                if surname and surname[:5] in e["raw"]:
                    e["used"] = True
                    cands.append(e)
        if not cands:
            return None, []
        best = max(cands, key=lambda e: (e["date_ok"] and bool(e["date"]), len(e["date"]), bool(e["plac"])))
        if not best["plac"]:
            with_place = [e for e in cands if e["plac"]]
            if with_place:
                best = dict(best, plac=with_place[0]["plac"], place=with_place[0]["place"], addr=with_place[0]["addr"])
        y = best["year"]
        recs = [r for r in dict.fromkeys(self.records_of(h) + self.records_of(w))
                if self.recs[r].get("druh") == "O" and y and self.rec_year(r) == y]
        return best, recs

    # --- zápisy ---
    def match_records(self, k):
        """Zápis → udalosť len pri zhode druhu a roku (±1 pri narodení a úmrtí: krst či pohreb až ďalší rok)."""
        rs = self.records_of(k)
        used, by_event = set(), {}
        for e in self.info[k]["events"]:
            kind = {"BIRT": "N", "DEAT": "Z"}[e["tag"]]
            for r in rs:
                ry = self.rec_year(r)
                if r not in used and self.recs[r].get("druh") == kind and e["year"] and ry and abs(ry - e["year"]) <= 1:
                    by_event.setdefault(id(e), []).append(r)
                    used.add(r)
        return by_event, used

    def obje(self, level, key, title, src_dir=None, sub="", prim=False):
        src = os.path.join(src_dir or VYREZY, key + ".jpg")
        if self.prefer_full and src_dir is None and os.path.isfile(os.path.join(ZDROJE, key + ".jpg")):
            src = os.path.join(ZDROJE, key + ".jpg")   # plné rozlišení jako detail na webu (vyrezy/ ~1800 px)
        if not self.with_images:
            return []
        if not os.path.isfile(src):
            self.missing.add(os.path.relpath(src, ROOT).replace(os.sep, "/"))
            return []
        path = f"media/{sub}{key}.jpg"
        self.media[path] = src
        file = os.path.join(self.file_base, *path.split("/")) if self.file_base else path
        out = [f"{level} OBJE", f"{level + 1} FILE {file}", f"{level + 2} FORM jpeg"]
        out += gtext(level + 1, "TITL", title)
        if self.personal_photo and not prim:
            # Jako export FTB: číslo fotky a velikost u každého obrázku. Když je má jen dvojice portrétu, FTB ostatní
            # obrázky nenačte (zkoušky T12/T15, plán-myheritage-obrázky.md).
            self.photo_rin += 1
            out += [f"{level + 1} _PHOTO_RIN MH:P{self.photo_rin}", f"{level + 1} _FILESIZE {os.path.getsize(src)}"]
        if prim:
            out.append(f"{level + 1} _PRIM Y")
            if self.personal_photo:
                # Jako export Family Tree Builderu: původní fotka (_PRIM_CUTOUT) + osobní fotka (_CUTOUT) jako samostatný
                # soubor s odkazem _PARENTRIN. Bez _POSITION je osobní fotka celý obrázek. Jen tak ji FTB ukáže
                # v okénku osoby ve stromu – samotné _PRIM (ani _PRIM_CUTOUT) nestačí. Ověřeno zkouškami ve FTB
                # 24. 11. 2026 (plán-myheritage-obrázky.md): nutné i RIN osoby a čísla fotek od 500001.
                self.photo_rin += 2
                parent, cut = self.photo_rin - 1, self.photo_rin
                size = os.path.getsize(src)
                cpath = f"media/{sub}{key}_osobni.jpg"
                self.media[cpath] = src
                cfile = os.path.join(self.file_base, *cpath.split("/")) if self.file_base else cpath
                out += [f"{level + 1} _PRIM_CUTOUT Y", f"{level + 1} _PHOTO_RIN MH:P{parent}",
                        f"{level + 1} _FILESIZE {size}",
                        f"{level} OBJE", f"{level + 1} FILE {cfile}", f"{level + 2} FORM jpeg"]
                out += gtext(level + 1, "TITL", title)
                out += [f"{level + 1} _PRIM Y", f"{level + 1} _CUTOUT Y", f"{level + 1} _PHOTO_RIN MH:P{cut}",
                        f"{level + 1} _FILESIZE {size}", f"{level + 1} _PARENTRIN @P{parent}@"]
        return out

    def citation(self, level, key, st, note=""):
        z = self.recs[key]
        out = [f"{level} SOUR {self.sour_id(key)}"]
        hidden = key in self.stats["rec_protected"] and not self.living
        # zápis s chránenou osobou: bez názvu (meno, rok), dátumu a odkazu – len zväzok a snímka
        nazov = PROTECTED_RECORD if hidden else z.get("nazev", key)
        page = f"snímka {z['snimek']} – {nazov}" if z.get("snimek") not in (None, "") else nazov
        url = self.rec_url(key) if self.url_mode and not hidden else ""
        out += gtext(level + 1, "PAGE", url or page)
        date, ok = ged_date("" if hidden else z.get("datum", ""))
        text = "" if hidden else z.get("shrnuti", "")
        tr = {} if hidden else self.prepisy.get(key, {})
        if tr.get("orig"):
            text += ("\n\n" if text else "") + "Prepis:\n" + tr["orig"]
        if tr.get("cs"):
            text += ("\n\n" if text else "") + "Preklad:\n" + tr["cs"]
        if (date and ok) or text:
            out.append(f"{level + 1} DATA")
            if date and ok:
                out.append(f"{level + 2} DATE {date}")
            if text:
                out += gtext(level + 2, "TEXT", text)
        if not hidden:
            img = self.obje(level + 1, key, z.get("nazev", key))
            if img and self._cited is not None:
                self._cited.append(key)
            out += img
            if self.full_res and not self.prefer_full and os.path.isfile(os.path.join(ZDROJE, key + ".jpg")):
                out += self.obje(level + 1, key, z.get("nazev", key) + " (plné rozlíšenie)", ZDROJE, "plne/")
        if z.get("odkaz") and not self.clean and not hidden and url != z["odkaz"].strip():
            out += gtext(level + 1, "NOTE", "Odkaz na snímku: " + z["odkaz"])
        if note and not self.clean:
            out += gtext(level + 1, "NOTE", note)
        if st in QUAY:
            out.append(f"{level + 1} QUAY {QUAY[st]}")
        return out

    def rec_url(self, key):
        """Adresa snímky zápisu (pole `odkaz`), inak adresa zväzku (`url`); prázdna, keď ju zápis nemá."""
        z = self.recs[key]
        sv = self.svazky.get(z.get("svazek") or "") or {}
        return (z.get("odkaz") or sv.get("url") or "").strip()

    def sour_id(self, key):
        z = self.recs[key]
        sv = z.get("svazek") or ""
        sk = sv if sv in self.svazky and not (self.source_per_record or self.url_mode) else "zapis:" + key
        if sk not in self.sources:
            self.sources[sk] = f"@S{len(self.sources) + 1}@"
        return self.sources[sk]

    # --- výstup ---
    def event_lines(self, e, recs, st, level=1):
        out = [f"{level} {e['tag']}"]
        if e["date"]:
            out.append(f"{level + 1} DATE {e['date']}")
        if e["plac"]:
            plac = e["plac"]
            if self.cp_in_place and e["addr"]:   # MyHeritage adresu u události nezobrazí – číslo domu do místa
                obec, sep, rest = plac.partition(", ")
                plac = f"{obec} {e['addr']}{sep}{rest}"
            out += gtext(level + 1, "PLAC", plac)
            pl = e.get("place") or {}
            if "lat" in pl and "lon" in pl:
                out += [f"{level + 2} MAP", f"{level + 3} LATI {coord(pl['lat'], 'N', 'S')}",
                        f"{level + 3} LONG {coord(pl['lon'], 'E', 'W')}"]
        if e["addr"] and not self.clean:
            out.append(f"{level + 1} ADDR {e['addr']}")
        return out, recs

    def person_lines(self, k):
        p, inf = self.P[k], self.info[k]
        L = [f"0 @I{k}@ INDI"]
        if self.personal_photo:
            L.append(f"1 RIN MH:I{k}")   # bez RIN osoby FTB osobní fotku (_PARENTRIN) nepřiřadí
        if inf["protected"]:   # zemřelí do 30 let nejsou „žijící“ – jen chránění
            L += [f"1 NAME {'Chránená osoba' if inf['died'] else 'Žijúca osoba'}", f"1 SEX {self.sex(k)}", "1 RESN privacy"]
            L += [f"1 FAMC {x}" for x in self.famc.get(k, [])] + [f"1 FAMS {x}" for x in self.fams_of.get(k, [])]
            return L
        given, surname, nsfx = split_name(clean_name(p["n"]))
        L += name_lines(given, surname, nsfx)
        st = p.get("st", "unk")
        self._cited = []
        by_event, used = self.match_records(k)
        free_out = []
        for f in inf["free"]:
            m = MARRIED.match(f)
            if m:
                L += [f"1 NAME {given} /{m[1]}/", "2 TYPE married"]
                continue
            free_out.append(f)
        # další podoby jména: česká podoba (cz) a tvary ze zápisů (varianty) jako alternativní jména (TYPE aka)
        seen = {(given, surname, nsfx)}
        for alt in ([p["cz"]] if p.get("cz") else []) + list(p.get("varianty") or []):
            a3 = split_name(clean_name(alt))
            if a3 not in seen and (a3[0] or a3[1]):
                seen.add(a3)
                L += name_lines(*a3, typ="aka")
        L.append(f"1 SEX {self.sex(k)}")
        deferred = []
        for e in inf["events"]:
            if self.clean and not (e["date"] or e["plac"]):
                deferred += by_event.get(id(e), [])   # čistý export: událost bez data a místa se nevypisuje
                continue
            ev, _ = self.event_lines(e, [], st)
            L += ev
            if self.clean:
                pass
            elif e["tag"] == "DEAT" and e["extra"]:
                if inf["recent"]:
                    self.stats["causes_skipped"] += 1
                else:
                    L += gtext(2, "CAUS", e["extra"])
            elif e["extra"]:
                e["notes"].append(e["extra"])
            if not self.clean:
                for n in e["notes"]:
                    L += gtext(2, "NOTE", n)
            for r in by_event.get(id(e), []):
                L += self.citation(2, r, st)
        for r in deferred:
            L += self.citation(1, r, st)
        for f in free_out:
            low = f.lower()
            if len(f) <= 60 and not re.search(r"\d", f) and not low.startswith(NOT_OCCU):
                L += gtext(1, "OCCU", f)
            elif not self.clean:
                L += gtext(1, "NOTE", f)
        for e in inf["marr"]:
            if not e.get("used") and not self.clean:
                L += gtext(1, "NOTE", "Sobáš: " + e["raw"].lstrip("× ").strip())
        if st != "doc" and not self.clean:
            L += gtext(1, "NOTE", "Pôvod údajov: " + STATUS.get(st, st))
        if p.get("note") and not self.clean:
            if inf["recent"]:
                self.stats["notes_skipped"] += 1
            else:
                L += gtext(1, "NOTE", note_text(p["note"]))
        for i, s in enumerate(self.SIDE, 1):
            if self.canon(s.get("k")) != k or f"X{i}" in self.side or self.clean:
                continue    # zařazený boční příbuzný je osoba v rodině; v čistém exportu nezařazení vypadnou
            if not self.living and (side_is_protected(s, self.now) or self.side_unknown_protected(s)):
                self.stats["side_skipped"] += 1
                continue
            L += gtext(1, "NOTE", "Príbuzný: " + s.get("n", "") + (" – " + s["t"] if s.get("t") else ""))
        marr_recs = {r for f in self.fams for r in f.get("mrecs", []) if k in (f["h"], f["w"])}
        for r in self.records_of(k):
            if r in used or r in marr_recs:
                continue
            kind = self.recs[r].get("druh")
            note = "Osoba je v zápise inej udalosti (napr. dieťaťa alebo rodičov)." if kind in KIND_EVENT else ""
            L += self.citation(1, r, st, note)
        cited, self._cited = self._cited, None
        if self.cutouts_on_person:
            # Family Tree Builder obrázky z citací zahodí (formulář citace pole pro obrázek nemá) a MyHeritage
            # ukazuje u osoby jen její fotky – výřez zápisu proto i přímo u osoby, každý jednou (i výřez sňatku).
            own_marr = [r for f in self.fams if k in (f["h"], f["w"]) for r in f.get("mrecs", [])
                        if not (r in self.stats["rec_protected"] and not self.living)]
            for r in dict.fromkeys(cited + own_marr):
                L += self.obje(1, r, self.recs[r].get("nazev", r))
        L += self.portrait.get(k, [])
        L += self.doc_links.get(k, [])
        L += [f"1 FAMC {x}" for x in self.famc.get(k, [])] + [f"1 FAMS {x}" for x in self.fams_of.get(k, [])]
        return L

    def side_lines(self, key):
        """Boční príbuzný zaradený do rodiny (SIDE, RODINY) ako osoba @X<poradie>@; chránený len ako „Žijúca osoba“."""
        sd, inf = self.sidep[key], self.info[key]
        s = sd["s"]
        L = [f"0 @{key}@ INDI"]
        links = [f"1 FAMC {x}" for x in self.famc.get(key, [])] + [f"1 FAMS {x}" for x in self.fams_of.get(key, [])]
        if inf["protected"]:
            return L + [f"1 NAME {'Chránená osoba' if inf['died'] else 'Žijúca osoba'}", f"1 SEX {sd['sex']}",
                        "1 RESN privacy"] + links
        given, sur, nsfx, maiden = sd["name"]
        if maiden:    # „rozená“: rodné příjmení je hlavní jméno, příjmení po sňatku druhé
            L += name_lines(given, maiden, nsfx, "birth") + name_lines(given, sur, nsfx, "married")
        else:
            L += name_lines(given, sur, nsfx)
        seen = {(given, sur, nsfx)}
        for alt in ([s["cz"]] if s.get("cz") else []) + list(s.get("varianty") or []):
            a3 = split_name(clean_name(alt))
            if a3 not in seen and (a3[0] or a3[1]):
                seen.add(a3)
                L += name_lines(*a3, typ="aka")
        L.append(f"1 SEX {sd['sex']}")
        st = s.get("st", "unk")
        self._cited = []
        for e in inf["events"]:
            if self.clean and not (e["date"] or e["plac"]):
                continue
            L += self.event_lines(e, [], st)[0]
        if not self.clean:
            L += gtext(1, "NOTE", s.get("n", "") + (" – " + s["t"] if s.get("t") else ""))
        for r in sd["recs"]:
            L += self.citation(1, r, st)
        cited, self._cited = self._cited, None
        if self.cutouts_on_person:
            for r in dict.fromkeys(cited):
                L += self.obje(1, r, self.recs[r].get("nazev", r))
        return L + links

    def family_lines(self, f):
        L = [f"0 {f['id']} FAM"]
        if f["h"]:
            L.append(f"1 HUSB {rid(f['h'])}")
        if f["w"]:
            L.append(f"1 WIFE {rid(f['w'])}")
        L += [f"1 CHIL {rid(c)}" for c in f["c"]]
        prot = any(x and self.info[x]["protected"] for x in (f["h"], f["w"]))
        if prot:
            L.append("1 RESN privacy")
        else:
            e = f.get("marr")
            if e:
                pair = [x for x in (f["h"], f["w"]) if isinstance(x, int)]
                st = "doc" if len(pair) == 2 and all(self.P[x].get("st") == "doc" for x in pair) else "prob"
                ev, _ = self.event_lines(e, [], st)
                L += ev
                if not self.clean:
                    for n in e["notes"] + ([e["extra"]] if e["extra"] else []):
                        L += gtext(2, "NOTE", n)
                for r in f["mrecs"]:
                    L += self.citation(2, r, st)
            if f.get("rozvod"):
                L.append("1 DIV Y")
        return L

    def documents(self):
        """Rodinné fotky a dokumenty (dokumenty.json) → OBJE pri osobách; portrét s _PRIM Y."""
        self.portrait, self.doc_links = {}, {}
        seen = set()
        for d in self.docs:
            key = d.get("img")
            if not key or key in seen:
                continue
            seen.add(key)
            persons = list(dict.fromkeys(c for c in (self.canon(k) for k in d.get("osoby", [])) if c))
            if not persons:
                continue
            if not self.living and any(self.info[c]["protected"] for c in persons):
                self.stats["docs_skipped"] += 1
                continue
            if is_portrait(key):
                if len(persons) != 1:
                    self.warn.append(f"portrét {key} musí mať práve jednu osobu – vynechaný")
                    continue
                if persons[0] in self.portrait:
                    self.warn.append(f"viac portrétov pre osobu {persons[0]} – ponechaný prvý, {key} vynechaný")
                    continue
                lines = self.obje(1, key, d.get("popis", "") or "Portrét", prim=True)
                if lines:
                    self.portrait[persons[0]] = lines
                continue
            for c in persons:
                self.doc_links.setdefault(c, []).extend(self.obje(1, key, d.get("popis", "") or key))

    def sources_lines(self):
        L, repos = [], {}
        for sk, sid in self.sources.items():
            L.append(f"0 {sid} SOUR")
            if sk.startswith("zapis:"):
                key = sk[len("zapis:"):]
                z = self.recs[key]
                sv = self.svazky.get(z.get("svazek") or "")
                hidden = key in self.stats["rec_protected"] and not self.living
                title = PROTECTED_RECORD if hidden else z.get("nazev", key)
                url = self.rec_url(key) if self.url_mode and not hidden else ""
                if url:
                    title += " — " + url    # MyHeritage ukáže odkaz na snímek přímo v profilu
                elif sv:
                    title += ", " + (sv.get("svazek") or z["svazek"])
                    if z.get("snimek") not in (None, ""):
                        title += f", snímka {z['snimek']}"
                L += gtext(1, "TITL", title)
                if sv:
                    L += self.volume_lines(sv, repos)
                if self.source_per_record and not (key in self.stats["rec_protected"] and not self.living):
                    L += self.obje(1, key, z.get("nazev", key))
                continue
            sv = self.svazky[sk]
            L += gtext(1, "TITL", sv.get("svazek") or sk)
            L += self.volume_lines(sv, repos)
        for name, rid in repos.items():
            L.append(f"0 {rid} REPO")
            L += gtext(1, "NAME", name)
        return L

    def volume_lines(self, sv, repos):
        """Archív (REPO, signatúra) a popis zväzku – pri zdroji-zväzku aj pri zdroji-zápise."""
        L = []
        if sv.get("archiv"):
            rid = repos.setdefault(sv["archiv"], f"@R{len(repos) + 1}@")
            L.append(f"1 REPO {rid}")
            m = re.search(r"sign\.\s*([^,;]+)", sv.get("svazek", ""))
            if m and m[1].strip(" .…"):
                L.append(f"2 CALN {m[1].strip()}")
        note = "; ".join(x for x in (sv.get("popis", ""), ("portál " + sv["portal"]) if sv.get("portal") else "",
                                     ("odkaz: " + sv["url"]) if sv.get("url") else "") if x)
        if note and not self.clean:
            L += gtext(1, "NOTE", note)
        return L

    # --- rozdílový export (fáze 2: sloučení se stromem na MyHeritage přes FTB) ---
    def has_new(self, k):
        """Má osoba v strome od skillu niečo nové: zápis z matriky alebo obrázok (dokument, portrét)?"""
        return bool(self.records_of(k)) or any(
            k in {self.canon(x) for x in d.get("osoby", [])} for d in self.docs if d.get("img"))

    def diff_classify(self):
        """Roztriedi osoby podľa väzby `ged` na pôvodný strom: nové (v strome nie sú), kotvy (sú v strome a nová
        osoba sa k nim pripája – rodičia/dieťa/partner v rodine s novou osobou), zmenené (sú v strome a majú nový
        zápis či obrázok). Do GEDCOM idú nové a kotvy, so --se-zmenenymi aj zmenené (bez rodinných väzieb)."""
        sys.path.insert(0, TOOLS)
        import ged_import
        self.tree = ged_import.read(self.diff_path)
        self.tree_date = datetime.date.fromtimestamp(os.path.getmtime(self.diff_path))
        self.tree_age_days = (datetime.date.today() - self.tree_date).days
        self.tree_ind = {r["_id"]: r for r in self.tree.values() if r["_type"] == "INDI"}
        in_tree = set()
        for k in self.persons:
            g = self.P[k].get("ged")
            if g and g in self.tree_ind:
                in_tree.add(k)
            elif g:
                self.warn.append(f"osoba {k} ({self.P[k]['n']}) má ged {g}, ktoré v strome {os.path.basename(self.diff_path)} "
                                 "nie je – exportujem ju ako novú (iný strom, alebo osoba v strome zmazaná?)")
        new = set(self.persons) - in_tree
        members = lambda f: [x for x in (f["h"], f["w"], *f["c"]) if x]
        fams = [f for f in self.fams if any(m in new for m in members(f))]
        anchors = {m for f in fams for m in members(f) if m in in_tree}
        changed = {k for k in in_tree - anchors if self.has_new(k)}
        sel = new | anchors | (changed if self.with_changed else set())
        self.persons = [k for k in self.persons if k in sel]
        self.fams = fams
        self.famc, self.fams_of = {}, {}
        for f in self.fams:
            for c in f["c"]:
                self.famc.setdefault(c, []).append(f["id"])
            for x in (f["h"], f["w"]):
                if x:
                    self.fams_of.setdefault(x, []).append(f["id"])
        # nová osoba na místě, kde strom už někoho má (rodič osoby ze stromu): jiný předek, nebo nespárovaná tatáž osoba
        occupied = {}
        for k in new:
            c = self.canon(k // 2) if k > 1 else None
            if c in in_tree:
                fa, mo = ged_import.parents(self.tree_ind[self.P[c]["ged"]], self.tree)
                there = fa if k % 2 == 0 else mo
                if there:
                    occupied[k] = there
        # nová osoba, která už ve stromu je jinde (strom ji má, jen ne na tomto místě): stejné jméno, rok ±2 nebo neznámý
        linked = {self.P[k].get("ged") for k in in_tree}
        similar = {}
        def tyear(ind, tags):
            return next((ged_import.year(d) for t, d, pl, x in ged_import.events(ind, self.tree)
                         if t in tags and ged_import.year(d)), None)

        for k in new:
            ev = self.info[k]["events"]
            nb = next((e["year"] for e in ev if e["tag"] == "BIRT" and e.get("year")), None)
            nd = next((e["year"] for e in ev if e["tag"] == "DEAT" and e.get("year")), None)
            married = [m for f in self.P[k].get("f", []) for m in MARRIED.findall(str(f))]
            one_word = len(ged_import.tokens(self.P[k]["n"])) < 2   # „Kateřina“, „Markéta“ – jen se shodou roku
            hits, occ = [], occupied.get(k)
            for gid, ind in self.tree_ind.items():
                if gid in linked or (occ and gid == occ["_id"]):
                    continue
                if not ged_import.same_name(self.P[k]["n"], ged_import.name(ind), married):
                    continue
                sx = ged_import.first(ind, "SEX")
                if sx in ("M", "F") and sx != self.sex(k):
                    continue
                tb, td = tyear(ind, ("BIRT", "CHR")), tyear(ind, ("DEAT", "BURI"))
                if (nb and tb and abs(nb - tb) > 2) or (nd and td and abs(nd - td) > 2) \
                        or (nd and tb and tb > nd) or (nb and td and td < nb):
                    continue   # roky se k sobě nehodí (narozen po smrti, zemřel před narozením…)
                if one_word and not ((nb and tb) or (nd and td)):
                    continue
                hits.append(ind)
            if hits:
                similar[k] = hits
        self.diff = dict(new=sorted(new), anchors=sorted(anchors), changed=sorted(changed), in_tree=in_tree,
                         occupied=occupied, similar=similar)
        self.stats["protected"] = sum(1 for k in sel if self.info[k]["protected"])

    def tree_name_lines(self, ind):
        """NAME osoby zo stromu aj s podriadenými (GIVN, SURN, _MARNM – FTB ukazuje priezvisko po sobáši)."""
        L = []
        for n in self.tree_sub(ind, "NAME")[:1]:
            L.append(f"1 NAME {n['val'].strip()}")
            L += [f"2 {s['tag']} {s['val'].strip()}" for s in n["_sub"] if s["tag"] in ("GIVN", "SURN", "_MARNM")]
        return L

    @staticmethod
    def tree_sub(node, tag):
        return [n for n in node["_sub"] if n["tag"] == tag]

    def anchor_lines(self, k):
        """Kotva: osoba zo stromu len tak, ako ju strom pozná (meno, pohlavie, narodenie, úmrtie) – po importe ju Kontrola
        duplicit vo FTB nájde a spojí s originálom; nové osoby sa pripoja cez ňu."""
        ind = self.tree_ind[self.P[k]["ged"]]
        L = [f"0 @I{k}@ INDI"]
        if self.personal_photo:
            L.append(f"1 RIN MH:I{k}")
        # I u chráněné osoby: kotva jen vrací do stromu, co v něm už je (jméno, data ze stromu) – nic z projektu.
        L += self.tree_name_lines(ind) or [f"1 NAME {self.P[k]['n']}"]
        sx = [n["val"].strip() for n in self.tree_sub(ind, "SEX")]
        L.append(f"1 SEX {sx[0] if sx else self.sex(k)}")
        for tag in ("BIRT", "DEAT"):
            for e in self.tree_sub(ind, tag)[:1]:
                L.append(f"1 {tag}" + (f" {e['val'].strip()}" if e["val"].strip() else ""))
                L += [f"2 {s['tag']} {s['val'].strip()}" for s in e["_sub"] if s["tag"] in ("DATE", "PLAC")]
        L += gtext(1, "NOTE", f"KOTVA na zlúčenie: táto osoba už je v strome ({self.P[k]['ged']}). Po importe ju "
                              "spojte s originálom (Nástroje → Kontrola duplicit, alebo Osoba → Sloučit osoby).")
        L += [f"1 FAMC {x}" for x in self.famc.get(k, [])] + [f"1 FAMS {x}" for x in self.fams_of.get(k, [])]
        return L

    def changed_lines(self, k):
        """Zmenená osoba (--se-zmenenymi) alebo kotva so zmenami: plné údaje projektu, ale meno ako v strome."""
        L = self.person_lines(k)
        ind = self.tree_ind[self.P[k]["ged"]]
        if not self.info[k]["protected"] and self.tree_name_lines(ind):
            i = next(i for i, l in enumerate(L) if l.startswith("1 NAME "))
            j = i + 1
            while j < len(L) and L[j].startswith(("2 GIVN", "2 SURN")):
                j += 1
            L[i:j] = self.tree_name_lines(ind)
        note = gtext(1, "NOTE", f"ZMENA na zlúčenie: osoba už je v strome ({self.P[k]['ged']}); po importe ju spojte "
                                "s originálom (Kontrola duplicit) – prenesú sa nové zápisy a obrázky.")
        at = next((i for i, l in enumerate(L) if l.startswith(("1 FAMC", "1 FAMS"))), len(L))
        return L[:at] + note + L[at:]

    def diff_report(self, ged_out):
        """Prehľad zmien pre používateľa (Markdown): kotvy na spojenie, nové osoby, zmeny pri osobách v strome."""
        d, tree_name = self.diff, os.path.basename(self.diff_path)

        def tname(k):
            ind = self.tree_ind[self.P[k]["ged"]]
            n = next((x for x in self.tree_sub(ind, "NAME")), None)
            nm = re.sub(r"\s+", " ", n["val"].replace("/", " ")).strip() if n else self.P[k]["n"]
            mar = next((s["val"].strip() for s in (n["_sub"] if n else []) if s["tag"] == "_MARNM"), "")
            return nm + (f" ({mar})" if mar else "")

        def life(k):
            return self.P[k].get("y") or "?"

        order = {k: i for i, k in enumerate(self.persons, 1)}
        fid = lambda k: order.get(k, "?")   # FTB dá importovaným osobám ID podle pořadí v souboru (strom má 500…)
        tid = lambda g: re.sub(r"\D", "", g) or g

        def oname(ind):   # osoba ze stromu podle záznamu
            n = next((x for x in self.tree_sub(ind, "NAME")), None)
            by = next((year(s["val"]) for e in self.tree_sub(ind, "BIRT") for s in e["_sub"] if s["tag"] == "DATE"), None)
            return (re.sub(r"\s+", " ", n["val"].replace("/", " ")).strip() if n else "?") + (f" (* {by})" if by else "")

        def rel(k):   # vztah nové osoby k osobám v exportu
            out = []
            for f in self.fams:
                if k in (f["h"], f["w"]):
                    out += [f"rodič osoby {self.P[c]['n']} ({c})" for c in f["c"]]
                if k in f["c"]:
                    out += [f"dieťa osoby {self.P[x]['n']} ({x})" for x in (f["h"], f["w"]) if x]
            return "; ".join(dict.fromkeys(out))

        def conflicts(k):
            ind, out = self.tree_ind[self.P[k]["ged"]], []
            for tag, label in (("BIRT", "narodenie"), ("DEAT", "úmrtie")):
                ty = next((year(s["val"]) for e in self.tree_sub(ind, tag) for s in e["_sub"] if s["tag"] == "DATE"), None)
                oy = next((e["year"] for e in self.info[k]["events"] if e["tag"] == tag and e.get("year")), None)
                if ty and oy and ty != oy:
                    out.append(f"{label}: strom {ty} × projekt {oy}" + (" (doložené zápisom)" if self.P[k].get("st") == "doc" else ""))
            return out

        anchors = [k for k in d["anchors"] if k in self.persons]
        L = [f"# Zmeny pre MyHeritage – {datetime.date.today():%d. %m. %Y}", "",
             f"Pôvodný strom: `{tree_name}` (stiahnutý {self.tree_date:%d. %m. %Y}). Súbor na import: `{ged_out}`.", "",
             *(["**POZOR: strom je starší ako týždeň** – osoby, ktoré doň medzitým pribudli, tu nie sú vidieť a po importe "
                "by vznikli duplicity. Stiahnite čerstvý GEDCOM a export zopakujte.", ""] if self.tree_age_days > 7 else []),
             "Postup vo Family Tree Builderi (na projekte synchronizovanom s MyHeritage; predtým Soubor → Záloha):",
             "1. Soubor → Import GEDCOM → tento súbor → **Merge into project**; potom FTB reštartujte (obrázky).",
             "2. Spojte kotvy (oddiel 1) – dvojice ID: importovaná osoba dostane vo FTB ID podľa poradia v súbore (1, 2, 3…),",
             "   originál má ID zo stromu (500…). Nástroje → **Kontrola duplicit** so zníženou citlivosťou (okolo 40 %) nájde",
             "   väčšinu kotiev (overené 8 z 10); spájajte **len dvojice z oddielu 1**, ostatné nálezy nechajte (staršie podobnosti",
             "   v strome, alebo iné osoby – pri nových osobách s upozornením „nespájajte“). Čo Kontrola nenájde, spojte ručne.",
             "3. Skontrolujte nové osoby (sú pripojené ku kotvám), potom **Sync**.",
             "4. Po Sync vo FTB znova Soubor → Export GEDCOM do `dokumenty/` (`strom_<datum>.ged`) a spustite "
             "`ged_import.py <nový strom> \"Východisková osoba\" --ged-id --zapsat` – inak by sa nové osoby nabudúce tvárili ako nové.",
             "", f"## 1. Kotvy – spojiť s originálom ({len(anchors)})", ""]
        if not anchors:
            L.append("Žiadne – nové osoby sa nepripájajú k nikomu zo stromu.")
        for k in anchors:
            novi = sorted({m for f in self.fams if k in (f["h"], f["w"], *f["c"]) for m in (f["h"], f["w"], *f["c"])
                           if m and m in d["new"]})
            L.append(f"- **{self.P[k]['n']}** ({life(k)}): spojiť **ID {fid(k)} × ID {tid(self.P[k]['ged'])}** "
                     f"({tname(k)} v strome); pripájajú sa: {', '.join(self.P[m]['n'] for m in novi)}")
            jini = [f"{'otca' if m % 2 == 0 else 'matku'} {oname(d['occupied'][m])} ({d['occupied'][m]['_id']})"
                    for m in novi if m in d["occupied"] and m // 2 == k]
            if jini:
                L.append(f"  - **POZOR: v strome už má {' a '.join(jini)}** – po spojení by mal dva páry rodičov. Rozhodnite "
                         "podľa prehľadu nových osôb nižšie (iný predok → pôvodných rodičov v strome odpojiť/zmazať; tá istá "
                         "osoba → zapísať väzbu a export zopakovať).")
        L += ["", f"## 2. Nové osoby ({len(d['new'])})", ""]
        for k in d["new"]:
            L.append(f"- {k} **{self.P[k]['n']}** ({life(k)}), vo FTB ID {fid(k)}" + (f" – {rel(k)}" if rel(k) else ""))
            for o in d["similar"].get(k, []):
                L.append(f"  - **Možno už v strome inde: {oname(o)} (ID {tid(o['_id'])}).** Tá istá osoba? Potom `zapis.py ged {k} "
                         f"{o['_id']}` a export zopakujte (inak duplicita); iná – v Kontrole duplicit dvojicu ID {fid(k)} × "
                         f"{tid(o['_id'])} **nespájajte**.")
            if k in d["occupied"]:
                o = d["occupied"][k]
                L.append(f"  - **V strome je na tomto mieste {oname(o)} ({o['_id']}).** Iná osoba (výskum našiel iného "
                         f"predka)? Potom vo FTB rozhodnite, koho ponechať. Tá istá osoba (iný pravopis, chyba v strome)? Potom "
                         f"`zapis.py ged {k} {o['_id']}` a export zopakujte – inak vznikne duplicita.")
        ch = [k for k in d["changed"]]
        L += ["", f"## 3. Osoby v strome s novými údajmi ({len(ch)})" +
              (" – v súbore, spojiť v Kontrole duplicit" if self.with_changed else
               " – v súbore nie sú (doplňte ručne, alebo export s --se-zmenenymi)"), ""]
        for k in ch:
            bits = []
            recs = self.records_of(k)
            if recs:
                bits.append("zápisy: " + "; ".join(f"{self.recs[r].get('nazev', r)}" for r in recs))
            docs = [d_.get("popis") or d_["img"] for d_ in self.docs if d_.get("img")
                    and k in {self.canon(x) for x in d_.get("osoby", [])}]
            if docs:
                bits.append(f"obrázky: {len(docs)}")
            bits += conflicts(k)
            L.append(f"- {k} **{self.P[k]['n']}** ({life(k)}) = {tname(k)} ({self.P[k]['ged']}): " + " | ".join(bits))
        rozpory = [(k, c) for k in sorted(d["in_tree"]) if k not in ch for c in conflicts(k)]
        if rozpory:
            L += ["", "## 4. Rozpory údajov pri ostatných osobách v strome", ""]
            L += [f"- {k} {self.P[k]['n']}: {c}" for k, c in rozpory]
        return "\n".join(L) + "\n"

    def marriage_place(self, e, misto):
        """Miesto sobáša z RODINY (`misto`): doplní sa k sobášu z faktov, alebo vznikne sobáš len s miestom."""
        if e and e["plac"]:
            return e
        name, entry, left = self.places.find(misto)
        plac, place = (Places.plac(name, entry), entry) if name and not left else (misto, None)
        base = e or dict(tag="MARR", date="", date_ok=True, date_text="", addr=None, notes=[], extra="", raw="", year=None)
        return dict(base, plac=plac, place=place)

    def build(self):
        self.load()
        self.prepare()
        self.families()
        if self.diff_path:
            self.diff_classify()
        self.sources = {}
        for f in self.fams:
            e, recs = self.marriage(f)   # i u chráněného páru – fakty „×“ se tím označí jako použité (nejdou do poznámek)
            if any(x and self.info[x]["protected"] for x in (f["h"], f["w"])):
                e, recs = None, []
            if f.get("misto") and not any(x and self.info[x]["protected"] for x in (f["h"], f["w"])):
                e = self.marriage_place(e, f["misto"])
            if self.clean and e and not (e["date"] or e["plac"]):
                e, recs = None, []    # čistý export: sňatek bez data a místa se nevypisuje (zápisy cituje osoba)
            f["marr"], f["mrecs"] = e, recs if e else []
        self.documents()
        verze = ""
        vf = os.path.join(ROOT, ".skill_verze")
        if os.path.isfile(vf):
            verze = open(vf, encoding="utf-8").read().strip()
        today = datetime.date.today()
        L = ["0 HEAD", "1 SOUR RODOKMEN", "2 NAME Rodokmeň (skill pre Claude Code)"]
        if verze:
            L.append(f"2 VERS {verze}")
        L += [f"1 DATE {today.day} {MONTHS[today.month - 1]} {today.year}", "1 SUBM @U1@",
              "1 GEDC", "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8", "1 LANG Czech",
              "0 @U1@ SUBM", "1 NAME Rodokmeň"]
        for k in self.persons:
            if self.diff_path and k in self.diff["in_tree"]:
                anchor_only = k in self.diff["anchors"] and not (self.with_changed and self.has_new(k))
                L += self.anchor_lines(k) if anchor_only else self.changed_lines(k)
            else:
                L += self.person_lines(k)
        for key in self.side:
            L += self.side_lines(key)
        for f in self.fams:
            L += self.family_lines(f)
        L += self.sources_lines()
        L.append("0 TRLR")
        return "\n".join(L) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] in (["-h"], ["--help"]):
        sys.exit(__doc__.strip())
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    known = {"--url", "--ciste", "--bez-obrazku", "--plne-rozliseni", "--zijici", "--vystup", "--koren", "--prepsat", "--slozka",
             "--cp-v-miste", "--rozdil", "--se-zmenenymi"}
    out, root = None, None
    if "--vystup" in argv:
        i = argv.index("--vystup")
        if i + 1 >= len(argv):
            sys.exit("--vystup potrebuje cestu k súboru.")
        out = argv[i + 1]
    if "--koren" in argv:
        i = argv.index("--koren")
        if i + 1 >= len(argv) or not argv[i + 1].isdigit() or int(argv[i + 1]) < 1:
            sys.exit("--koren potrebuje číslo osoby z data/osoby.py (napr. --koren 3).")
        root = int(argv[i + 1])
    diff = None
    if "--rozdil" in argv:
        i = argv.index("--rozdil")
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            sys.exit("--rozdil potrebuje pôvodný strom, napr. --rozdil dokumenty/strom.ged (GEDCOM z MyHeritage).")
        diff = os.path.abspath(argv[i + 1])
        if not os.path.isfile(diff):
            sys.exit(f"--rozdil: súbor {argv[i + 1]} neexistuje.")
    elif "--se-zmenenymi" in argv:
        sys.exit("--se-zmenenymi patrí k --rozdil <strom.ged>.")
    bad = [a for a in argv if a.startswith("--") and a not in known]
    if bad:
        sys.exit(f"Neznáma voľba {bad[0]}. Pomocník: --help")
    folder = "--slozka" in argv
    if folder and "--bez-obrazku" in argv:
        sys.exit("--slozka a --bez-obrazku nejdú spolu: priečinok je pre obrázky; samotný .ged dá --bez-obrazku.")
    ex = Export(with_images="--bez-obrazku" not in argv, full_res="--plne-rozliseni" in argv, living="--zijici" in argv,
                root=root, cp_in_place="--cp-v-miste" in argv, url="--url" in argv, clean="--ciste" in argv)
    if diff:
        ex.diff_path, ex.with_changed = diff, "--se-zmenenymi" in argv
        if not any(p.get("ged") for p in load_people()["P"].values()):
            sys.exit("--rozdil: žiadna osoba v data/osoby.py nemá väzbu na strom (ged). Najprv "
                     "python3 -I tools/ged_import.py <strom.ged> \"Východisková osoba\" --ged-id --zapsat.")
    ext = "" if folder else ".zip" if ex.with_images else ".ged"
    if out is None:
        out = os.path.join(ROOT, "pracovni", ("rozdil" if diff else "rodokmen") + (f"_koren{root}" if root else "") + ext)
    out = os.path.abspath(out)
    if folder and out.lower().endswith((".zip", ".ged")):
        sys.exit(f"--vystup {out}: so --slozka je výstup priečinok (bez prípony .zip/.ged).")
    if not folder and not out.lower().endswith(ext):
        why = "s obrázkami je výstup ZIP; samotný .ged dá --bez-obrazku, rozbalený priečinok --slozka" if ex.with_images \
            else "--bez-obrazku zapisuje samotný GEDCOM"
        sys.exit(f"--vystup {out}: súbor musí mať príponu {ext} ({why}).")
    web = os.path.abspath(os.path.join(ROOT, "web"))
    if os.path.normcase(out + os.sep).startswith(os.path.normcase(web + os.sep)):
        sys.exit(f"Výstup {out} je v priečinku web/ – odtiaľ by súbor išiel s webom von. Zvoľte iné miesto "
                 "(predvolené je pracovni/).")
    if folder:
        if os.path.exists(out) and not os.path.isdir(out):
            sys.exit(f"{out} je súbor, nie priečinok. Zvoľte iný názov cez --vystup.")
        taken = os.path.isdir(out) and os.listdir(out)
        if taken and "--prepsat" not in argv:
            sys.exit(f"Priečinok {out} už existuje a nie je prázdny. Prepísať export v ňom ide voľbou --prepsat "
                     "(nahradí sa len rodokmen.ged a media/), alebo zvoľte iný názov cez --vystup.")
        if taken and set(os.listdir(out)) - {"rodokmen.ged", "media"}:
            sys.exit(f"Priečinok {out} obsahuje aj iné súbory ako predchádzajúci export – nič neprepisujem. "
                     "Zvoľte iný priečinok cez --vystup.")
    elif os.path.exists(out) and "--prepsat" not in argv:
        sys.exit(f"Súbor {out} už existuje. Prepísať ho ide voľbou --prepsat, alebo zvoľte iný názov cez --vystup.")
    if folder:
        ex.file_base, ex.cutouts_on_person, ex.source_per_record, ex.prefer_full = out, True, True, True
        ex.personal_photo = True
    report = (out if folder else os.path.splitext(out)[0]) + "_zmeny.md" if diff else None
    if report and os.path.exists(report) and "--prepsat" not in argv:
        sys.exit(f"Prehľad zmien {report} už existuje. Prepísať ho (aj s exportom) ide voľbou --prepsat.")
    ged = ex.build()
    os.makedirs(out if folder else os.path.dirname(out), exist_ok=True)
    if folder:
        media = os.path.join(out, "media")
        if os.path.isdir(media):
            shutil.rmtree(media)
        # Jako export MyHeritage: UTF-8 s BOM a konce řádků CRLF. Bez BOM Family Tree Builder špatně přečte cestu
        # s diakritikou („Můj disk“) a obrázek nenačte („Failed to Load Image“), i když hlavička uvádí CHAR UTF-8.
        with open(os.path.join(out, "rodokmen.ged"), "w", encoding="utf-8-sig", newline="\r\n") as f:
            f.write(ged)
        for path, src in sorted(ex.media.items()):
            dst = os.path.join(out, *path.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    elif ex.with_images:
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("rodokmen.ged", ged.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            for path, src in sorted(ex.media.items()):
                z.write(src, path, compress_type=zipfile.ZIP_STORED)
    else:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(ged)
    if report:
        with open(report, "w", encoding="utf-8", newline="\n") as f:
            f.write(ex.diff_report(os.path.join(out, "rodokmen.ged") if folder else out))
    st = ex.stats
    n_rec = sum(1 for line in ged.splitlines() if re.match(r"\d+ SOUR @S", line))
    print(f"GEDCOM: {out}")
    if ex.root is not None:
        print(f"  len osoba č. {ex.root} ({ex.P[ex.root]['n']}) a jej predkovia")
    if diff:
        dd = ex.diff
        print(f"  ROZDIEL oproti {os.path.basename(diff)}: nové osoby {len(dd['new'])}, kotvy na spojenie "
              f"{sum(1 for k in dd['anchors'] if k in ex.persons)}, osoby v strome s novými údajmi {len(dd['changed'])} "
              + ("(v súbore)" if ex.with_changed else "(len v prehľade; do súboru --se-zmenenymi)"))
        print(f"  Prehľad zmien a postup: {report}")
        if ex.tree_age_days > 7:
            print(f"  POZOR: strom {os.path.basename(diff)} je z {ex.tree_date:%d. %m. %Y} "
                  f"({pocet(ex.tree_age_days, 'deň', 'dni', 'dní')}) – medzitým "
                  "mohli v strome pribudnúť osoby (Smart Match, ručné úpravy) a vznikli by duplicity. Stiahnite čerstvý GEDCOM "
                  "(FTB: synchronizovaný projekt → Sync → Soubor → Export GEDCOM), --ged-id --zapsat a export zopakujte.")
        if dd["similar"]:
            print(f"  POZOR: nové osoby, ktoré možno už v strome sú inde (rovnaké meno a rok): {len(dd['similar'])} – "
                  f"{', '.join(map(str, sorted(dd['similar'])))} – overte v prehľade zmien.")
        if dd["occupied"]:
            print(f"  POZOR: nové osoby na mieste, kde strom už niekoho má (iný predok, alebo nespárovaná tá istá "
                  f"osoba): {len(dd['occupied'])} – {', '.join(map(str, sorted(dd['occupied'])))} – prejdite s používateľom "
                  "v prehľade zmien, skôr než súbor naimportuje.")
    if ex.side:
        print(f"  boční príbuzní zaradení do rodín: {len(ex.side)} (SIDE a RODINY)")
    print(f"  {pocet(len(ex.persons), 'osoba', 'osoby', 'osôb')}, {pocet(len(ex.fams), 'rodina', 'rodiny', 'rodín')}, "
          f"{pocet(len(ex.sources), 'prameň', 'pramene', 'prameňov')} "
          f"({'prameň = zápis' if ex.source_per_record else 'prameň = zväzok'}), "
          f"{pocet(n_rec, 'citácia zápisu', 'citácie zápisov', 'citácií zápisov')}, "
          f"{pocet(len(ex.media), 'obrázok', 'obrázky', 'obrázkov')}")
    if folder:
        print(f"  Ako ďalej: vo Family Tree Builderi importujte {os.path.join(out, 'rodokmen.ged')}, program reštartujte "
              "(fotky sú vidieť až po reštarte) a potom Sync "
              "(web MyHeritage berie len .ged a obrázky z neho nenačíta). Gramps: importujte ten istý .ged. Cesty k obrázkom "
              "sú absolútne (Family Tree Builder relatívne nenačíta) – priečinok pred importom nepresúvajte ani "
              "nepremenúvajte; po presune export zopakujte.")
    elif ex.with_images:
        print("  Ako ďalej: ZIP rozbaľte (rodokmen.ged a media/ vedľa seba), alebo exportujte rovno so --slozka. Web "
              "MyHeritage berie len .ged a obrázky z neho nenačíta – s obrázkami importujte rodokmen.ged vo Family Tree "
              "Builderi a potom Sync. Gramps: importujte .ged.")
    if ex.living:
        print("  POZOR: vrátane žijúcich a nedávno zomrelých (--zijici) – ich údaje dostane každá služba, kam súbor "
              "nahráte; na web nepatrí.")
        cloud = next((c for c in CLOUD if c.lower() in out.lower()), None)
        print("  Súbor leží " + (f"v priečinku synchronizovanom do cloudu ({cloud}) – " if cloud else
                                 "v priečinku projektu; ak ho synchronizuje cloud (Google Disk, OneDrive, Dropbox…), ")
              + "dostane ho aj cloud. Po nahratí ho môžete zmazať.")
    else:
        print(f"  chránení (žijúci / zomrelí do {PROTECT_DEATH_YEARS} rokov): "
              f"{pocet(st['protected'], 'osoba', 'osoby', 'osôb')} len ako „Žijúca / Chránená osoba“; "
              f"vynechané poznámky {st['notes_skipped']}, príčiny úmrtia {st['causes_skipped']}, "
              f"boční príbuzní {st['side_skipped']}, dokumenty s chránenou osobou {st['docs_skipped']}")
        if st["unknown"]:
            print("  Chránené len preto, že nepoznáme rok narodenia ani úmrtie (môžu žiť) – doplň rok a exportuj znova:")
            for u in st["unknown"]:
                print("    -", u)
        shared = sorted(r for r in st["rec_protected"]
                        if any(r in ex.records_of(k) for k in ex.persons if not ex.info[k]["protected"]))
        if shared:
            print("  Zápisy, v ktorých je aj chránená osoba (exportované bez obrázka a prepisu) – skontrolujte:")
            for r in shared:
                print("    -", r)
    for w in dict.fromkeys(ex.warn):
        print("  POZOR:", w)
    if ex.missing:
        miss = sorted(ex.missing)
        print(f"  Chýbajúce obrázky: {len(miss)} (zápis či dokument je v exporte bez obrázka), napr.: "
              + ", ".join(miss[:5]) + (" …" if len(miss) > 5 else ""))
    if ex.unparsed:
        print("  Dátumy, ktoré nešlo previesť (sú v GEDCOM ako text v zátvorkách):")
        for u in ex.unparsed:
            print("    -", u)


if __name__ == "__main__":
    main()
