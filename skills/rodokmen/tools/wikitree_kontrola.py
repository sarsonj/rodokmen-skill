#!/usr/bin/env python3
"""Porovnání předků na WikiTree s data/osoby.py – jen čtení (volitelné, jen na přání uživatele).

Použití (z kořene projektu):
  wikitree_kontrola.py --wikitree-id Novak-1234 [--generace 3] [--jen-vypis] [--bez-bio]
  wikitree_kontrola.py --osoba "Jan Novák" [--narozeni "14. 2. 1890"] [--misto "Hostivice"] [--generace 3] […]
        -> předci z WikiTree (getPeople, --generace výchozí 3) porovnaní podle jména a roku narození s data/osoby.py:
           shoda, rozdíl v datu či místě, osoba jen na WikiTree. Pak u každého předka biografie (getBio) a jména
           z data/osoby.py, která v ní stojí jen jako text bez [[odkazu]] (s kontextem kolem).
  --osoba            hledá na WikiTree (searchPerson). Víc kandidátů vypíše a skončí (kód 2) – nikdy nehádá;
                     vyberte a spusťte znovu s --wikitree-id.
  --jen-vypis        jen vypíše předky z WikiTree, bez porovnání a biografií
  --bez-bio          přeskočí biografie (méně dotazů)

Jen veřejné WikiTree API (GET https://api.wikitree.com/api.php), bez přihlášení; dotazy jdou přes brzdu tools/slusne.py.
Nic na WikiTree ani v data/ nemění. Opravy navrhuje tools/wikitree_navrh.py. Postup: reference/wikitree.md.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování (společný limit dotazů, tools/slusne.py)

import difflib, json, os, re, sys, unicodedata, urllib.parse, urllib.request
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
from wikitree_z_gedcomu import normalize_date, rok, bez_diakritiky, je_wikitree_id, nacti_mapovani, nacti_py, odkaz  # noqa: E402

API = "https://api.wikitree.com/api.php"
POLE = "Id,Name,FirstName,RealName,LastNameAtBirth,LastNameCurrent,BirthDate,DeathDate,BirthLocation,DeathLocation,Father,Mother,IsLiving"
KONTEXT = 40   # znaků před a za jménem, celkem kolem 80


def api(action, **params):
    """GET na veřejné WikiTree API (bez přihlášení). Vrátí rozparsovaný JSON."""
    q = urllib.parse.urlencode(dict(action=action, appId="rodokmen", **params))
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "Mozilla/5.0 (rodokmen)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def _prvni(odpoved):
    return odpoved[0] if isinstance(odpoved, list) and odpoved else odpoved if isinstance(odpoved, dict) else {}


def get_ancestors(wid, generace):
    """Osoba a její předci do `generace` generací, po generacích (getPeople s ancestors=N; getAncestors
    vrací přes GET chybovou stránku)."""
    data = _prvni(api("getPeople", keys=wid, ancestors=generace, fields=POLE))
    lide = data.get("people") or {}
    lide = {str(k): v for k, v in (lide.items() if isinstance(lide, dict) else enumerate(lide)) if isinstance(v, dict)}
    koren = next((v for v in lide.values() if v.get("Name") == wid), None)
    poradi, fronta, videno = [], [koren] if koren else [], set()
    while fronta:   # po generacích: osoba, rodiče, prarodiče…
        p = fronta.pop(0)
        if str(p.get("Id")) in videno:
            continue
        videno.add(str(p.get("Id")))
        poradi.append(p)
        fronta += [lide[str(r)] for r in (p.get("Father"), p.get("Mother")) if r and str(r) in lide]
    return poradi + [v for v in lide.values() if str(v.get("Id")) not in videno]


LIMIT = 20   # kolik kandidátů si říct WikiTree


def search_person(jmeno, prijmeni, narozeni="", misto=""):
    params = dict(FirstName=jmeno, LastName=prijmeni, fields=POLE, limit=LIMIT)
    if narozeni:
        params.update(BirthDate=narozeni, dateSpread=2)
    if misto:
        params["BirthLocation"] = misto
    return _prvni(api("searchPerson", **params)).get("matches") or []


def get_bio(wid, fetch=None):
    """Biografie profilu ve wiki tvaru (getBio); chyba nebo prázdná -> ""."""
    data = _prvni((fetch or api)("getBio", key=wid, bioFormat="wiki"))
    bio = data.get("bio") or (data.get("profile") or {}).get("bio") or ""
    return bio if isinstance(bio, str) else ""


def _skladej(s):
    """Jako bez_diakritiky, ale se stejnou délkou (pozice v textu sedí s originálem)."""
    return "".join((unicodedata.normalize("NFD", c)[:1] or c).lower()[:1] or c for c in s)


def extract_local_names(zdroj="data/osoby.py"):
    """Jména osob z data/osoby.py (P a SIDE) – cesta k souboru, jmenný prostor (dict s P) nebo samotné P.

    Bez zástupných jmen („otec neuveden“) a bez let v závorce; jen jména aspoň ze dvou slov."""
    if isinstance(zdroj, str):
        ns = nacti_py(zdroj)
    else:
        ns = zdroj if "P" in zdroj else {"P": zdroj}
    jmena = [o.get("n", "") for o in (ns.get("P") or {}).values() if isinstance(o, dict)]
    jmena += [o.get("n", "") for o in (ns.get("SIDE") or []) if isinstance(o, dict)]
    vysledek = set()
    for j in jmena:
        j = re.sub(r"\s*\(.*?\)", "", j or "").strip()
        slova = j.split()
        if len(slova) >= 2 and slova[0][:1].isupper() and slova[-1][:1].isupper() and "?" not in j:
            vysledek.add(j)
    return sorted(vysledek, key=bez_diakritiky)


def _totez_jmeno(a, b):
    """Stejné jméno, nebo jen jiný pravopis křestního („Englbert“ / „Engelbert“); Josef a Josefa ne."""
    if a == b:
        return True
    a, b = a.split(), b.split()
    if len(a) < 2 or len(b) < 2 or a[-1] != b[-1]:
        return False
    a, b = " ".join(a[:-1]), " ".join(b[:-1])
    return (min(len(a), len(b)) >= 5 and a[0] == b[0] and a[-1] == b[-1]
            and difflib.SequenceMatcher(None, a, b).ratio() >= 0.85)


def find_unlinked_names(bio, local_names, own_name=""):
    """Jména z local_names, která jsou v biografii jen jako text, bez [[odkazu]].

    Nepočítá vlastní jméno profilu, text uvnitř [[…]] a <ref>…</ref> ani sekci Sources. Jméno, které je někde
    v biografii jako odkaz, nehlásí. -> [dict(jmeno, pozice, kontext)] po prvním výskytu každého jména."""
    if not bio or not bio.strip():
        return []
    m = re.search(r"^==+\s*(Sources|Zdroje|Prameny)\s*==+", bio, re.M | re.I)
    text = bio[:m.start()] if m else bio
    slozeny = _skladej(text)
    maska, odkazy = list(slozeny), []
    for m in re.finditer(r"\[\[.*?\]\]|<ref[^>]*/>|<ref[^>]*>.*?</ref>", slozeny, re.S):
        if m.group().startswith("[["):
            odkazy.append(m.group())
        maska[m.start():m.end()] = " " * (m.end() - m.start())
    maska = "".join(maska)
    vlastni = " ".join(_skladej(own_name).split())
    nalezy, videno = [], set()
    for jmeno in local_names:
        s = " ".join(_skladej(jmeno).split())
        if not s or _totez_jmeno(s, vlastni) or s in videno:
            continue
        videno.add(s)
        vzor = r"(?<!\w)" + r"\s+".join(map(re.escape, s.split())) + r"(?!\w)"
        if any(re.search(vzor, o) for o in odkazy):
            continue
        m = re.search(vzor, maska)
        if m:
            a, b = max(0, m.start() - KONTEXT), min(len(text), m.end() + KONTEXT)
            kontext = ("…" if a else "") + " ".join(text[a:b].split()) + ("…" if b < len(text) else "")
            nalezy.append(dict(jmeno=jmeno, pozice=m.start(), kontext=kontext))
    return nalezy


# --- porovnání s data/osoby.py ---

def _fakt(fakta, znak):
    """(datum, místo) z faktu „* 14. 2. 1890 Holice čp. 112, …“."""
    for f in fakta or []:
        if isinstance(f, str) and f.startswith(znak):
            zbytek = f[1:].split(",")[0].strip()
            zbytek = re.sub(r"\(.*?\)", "", zbytek)
            m = re.match(r"((?:asi|kolem|před|po)?\s*(?:\d{1,2}\.\s*\d{1,2}\.\s*)?\d{4})\s*(.*)$", zbytek)
            if m:
                misto = re.split(r"\s+čp\.|\s+č\.\s*p\.", m.group(2))[0].strip()
                return normalize_date(m.group(1)), misto
            return "", zbytek.strip()
    return "", ""


def mistni_osoby(path="data/osoby.py"):
    ns = nacti_py(path)
    osoby = []
    for cislo, o in (ns.get("P") or {}).items():
        if not isinstance(o, dict) or not o.get("n"):
            continue
        nar, nmisto = _fakt(o.get("f"), "*")
        um, umisto = _fakt(o.get("f"), "†")
        if not nar:
            m = re.search(r"\d{4}", o.get("y", ""))
            nar = m.group() if m else ""
        osoby.append(dict(cislo=cislo, n=o["n"], narozeni=nar, misto_narozeni=nmisto, umrti=um, misto_umrti=umisto))
    return osoby


def _wt_jmeno(p):
    jmeno = p.get("FirstName") or p.get("RealName") or ""
    return f"{jmeno} {p.get('LastNameAtBirth') or p.get('LastNameCurrent') or ''}".strip()


def _data_lisi(a, b):
    """Liší se data na společnou přesnost (1890 vs 1890-02-14 se neliší)?"""
    n = min(len(a), len(b))
    return bool(a and b) and a[:n] != b[:n]


def _mista_lisi(mistni, wt):
    return bool(mistni and wt) and bez_diakritiky(mistni) not in bez_diakritiky(wt)


def porovnej(predci, mistni, mapovani):
    podle_id = {wid: k for k, wid in mapovani.items()}
    for p in predci:
        wid, jmeno = p.get("Name", "?"), _wt_jmeno(p)
        if str(p.get("IsLiving")) == "1":
            print(f"  {odkaz(wid)} {jmeno} – žijící, přeskočeno")
            continue
        nar, um = normalize_date(p.get("BirthDate")), normalize_date(p.get("DeathDate"))
        klic = podle_id.get(wid)
        hledane = " ".join(bez_diakritiky(f"{klic[0]} {klic[1]}").split()) if klic else " ".join(bez_diakritiky(jmeno).split())
        stejne = [o for o in mistni if " ".join(bez_diakritiky(o["n"]).split()) == hledane]
        shoda = [o for o in stejne if rok(o["narozeni"]) == rok(nar) or not (o["narozeni"] and nar)]
        hlava = f"  {odkaz(wid)} {jmeno}{', * ' + nar if nar else ''}{', † ' + um if um else ''}"
        if not shoda:
            jinak = "; stejné jméno s jiným rokem: " + ", ".join(f"{o['cislo']} (* {o['narozeni'] or '?'})" for o in stejne) if stejne else ""
            print(f"{hlava} – mezi předky (P) v data/osoby.py není{jinak}")
            continue
        if len(shoda) > 1:
            print(f"{hlava} – víc shod v data/osoby.py ({', '.join(str(o['cislo']) for o in shoda)}), rozhodněte ručně")
            continue
        o = shoda[0]
        rozdily = []
        for nazev, mist, wt, lisi in (("narození", o["narozeni"], nar, _data_lisi), ("úmrtí", o["umrti"], um, _data_lisi),
                                      ("místo narození", o["misto_narozeni"], p.get("BirthLocation") or "", _mista_lisi),
                                      ("místo úmrtí", o["misto_umrti"], p.get("DeathLocation") or "", _mista_lisi)):
            if lisi(mist, wt):
                rozdily.append(f"ROZDÍL {nazev}: u nás {mist}, WikiTree {wt}")
            elif wt and not mist:
                rozdily.append(f"JEN WIKITREE {nazev}: {wt}")
        print(f"{hlava} = {o['cislo']}" + ("".join(f"\n      {r}" for r in rozdily) if rozdily else " – shoda"))


def _arg(argv, nazev):
    if nazev in argv:
        i = argv.index(nazev)
        if i + 1 < len(argv):
            return argv[i + 1]
        sys.exit(f"CHYBA: {nazev} potřebuje hodnotu")
    return ""


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 1
    wid, osoba = _arg(argv, "--wikitree-id"), _arg(argv, "--osoba")
    generace = _arg(argv, "--generace") or "3"
    if not generace.isdigit() or not 1 <= int(generace) <= 10:
        print("CHYBA: --generace 1 až 10", file=sys.stderr)
        return 1
    if wid and not je_wikitree_id(wid):
        print(f"CHYBA: {wid!r} není WikiTree ID (tvar Prijmeni-1234)", file=sys.stderr)
        return 1
    if not wid:
        if not osoba or len(osoba.split()) < 2:
            print("CHYBA: zadejte --wikitree-id, nebo --osoba \"Jméno Příjmení\"", file=sys.stderr)
            return 1
        jm = osoba.split()
        kandidati = search_person(" ".join(jm[:-1]), jm[-1], normalize_date(_arg(argv, "--narozeni")), _arg(argv, "--misto"))
        if not kandidati:
            print(f"Na WikiTree jsem {osoba} nenašel (zkuste bez data či místa, nebo jiný tvar jména).")
            return 1
        if len(kandidati) > 1:
            pocet = f"prvních {LIMIT}, může jich být víc – upřesněte datum nebo místo" if len(kandidati) >= LIMIT else len(kandidati)
            print(f"Víc kandidátů ({pocet}) – nehádám, vyberte a spusťte znovu s --wikitree-id:")
            for p in kandidati:
                print(f"  {odkaz(p.get('Name', '?'))} {_wt_jmeno(p)}, * {normalize_date(p.get('BirthDate')) or '?'} {p.get('BirthLocation') or ''}")
            return 2
        wid = kandidati[0].get("Name", "")
        print(f"Jediný kandidát: {odkaz(wid)} {_wt_jmeno(kandidati[0])} – ověřte, že je to on.")
    predci = get_ancestors(wid, int(generace))
    print(f"WikiTree {odkaz(wid)}: {len(predci)} osob do {generace}. generace")
    if "--jen-vypis" in argv:
        for p in predci:
            print(f"  {odkaz(p.get('Name', '?'))} {_wt_jmeno(p)}, * {normalize_date(p.get('BirthDate')) or '?'}, "
                  f"† {normalize_date(p.get('DeathDate')) or '?'}")
        return 0
    if not os.path.exists(os.path.join("data", "osoby.py")):
        print("CHYBA: spusťte z kořene projektu (chybí data/osoby.py)", file=sys.stderr)
        return 1
    porovnej(predci, mistni_osoby(), nacti_mapovani())
    if "--bez-bio" in argv:
        return 0
    jmena = extract_local_names()
    print("\nJména z data/osoby.py v biografiích bez [[odkazu]]:")
    nic = True
    for p in predci:
        if str(p.get("IsLiving")) == "1" or not p.get("Name"):
            continue
        for n in find_unlinked_names(get_bio(p["Name"]), jmena, _wt_jmeno(p)):
            nic = False
            print(f"  {odkaz(p['Name'])}: {n['jmeno']} – „{n['kontext']}“")
    if nic:
        print("  nic")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
