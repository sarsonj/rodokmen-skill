#!/usr/bin/env python3
"""Hroby na portálech pohrebiska.sk (sk) a pohrebiskasr.sk (sr) bez prohlížeče – dva různí provozovatelé, asi 300 slovenských hřbitovů.

Použití (z kořene projektu):
  pohrebiska.py hledat [--prijmeni P] [--rodne R] (--okres CA[,KM…] | --obec O | --hrbitov ID[,ID…])
        -> jméno | rozená | hřbitov (okres) | hrob ID. Portály hledají jen v jednom hřbitově, nástroj projde všechny vybrané
           na obou (dotaz za 2 s, okres i několik minut). Hledá od začátku příjmení. --rodne je rodné příjmení ženy.
           Piš s diakritikou: pohrebiska.sk ji rozlišuje (nástroj tam zkusí i tvar bez ní, opačně to nejde).
           Hřbitovy, které jsou v nabídce, ale portál z nich nevydá nikoho, vypíše zvlášť: tam výsledek nic neříká.
  pohrebiska.py hrob <ID> [--foto pracovni/hrob.jpg]
        -> všichni uložení v hrobě s daty narození, úmrtí a pohřbu, rodným příjmením a místy. --foto uloží fotku hrobu.
  pohrebiska.py hrbitovy [obec nebo zkratka okresu]
        -> hřbitovy s ID a okresem (pro --hrbitov a --okres); bez argumentu všechny.
Doplňuje cintoriny.py (většinou jiné obce). Evidence správy hřbitova není matrika, data ověř v matrice.
Zdroj cituj: „pohrebiska.sk, <hřbitov>, <místo>“ (nebo pohrebiskasr.sk) s odkazem z výpisu hrobu.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)

import html, re, sys, time, unicodedata, urllib.parse, urllib.request
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

PORTALY = {"sk": ("https://www.pohrebiska.sk/", "cp1250"), "sr": ("https://pohrebiskasr.sk/", "utf-8")}
KRAJE = ("ZA", "KE", "PO", "BB", "TN", "TT", "NR", "BA")
NEMA = "Hrob s tímto ID portál nemá."


def zmena(portal):
    sys.exit(f"Portál vrátil neočekávanou odpověď (změnil se?). Hledej v prohlížeči: {PORTALY[portal][0]}")


def get(portal, path, data=None, binary=False, nejvys=None):
    """nejvys = kolik bajtů přečíst (výpis celého hřbitova má i půl MB)."""
    base, kod = PORTALY[portal]
    if data is not None:
        data = urllib.parse.urlencode(data, encoding=kod, errors="replace").encode()
    err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(base + path, data=data, headers={"User-Agent": "Mozilla/5.0 (rodokmen)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read(nejvys) if nejvys else r.read()
                return b if binary else b.decode(kod, "replace")
        except OSError as e:
            err = e
            if getattr(e, "code", 0) in (403, 404):
                break
            time.sleep(2 * (attempt + 1))
    raise err


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")).strip()


def bez_diakritiky(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


def klic(s):
    return bez_diakritiky(s).lower().strip()


def radky(h):
    """Řádky tabulek jako (HTML řádku, [buňky])."""
    return [(tr, [text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]) for tr in re.findall(r"<tr\b.*?</tr>", h, re.S)]


def seznam(portaly=("sk", "sr")):
    """[(id, název, okres)] z obou portálů, id s předponou portálu; zkušební záznamy („Test“) vynechá."""
    r = []
    for portal in portaly:
        if portal == "sr":
            polozky = re.findall(r'<option[^>]*value="(\d+)"[^>]*>([^<]*)', get("sr", "hladanie_formular.php"))
        else:
            polozky = [p for kraj in KRAJE for p in
                       re.findall(r'<a[^>]*\?plocha=(\d+)"[^>]*>(.*?</a>.*?)</td>', get("sk", f"vyhladanie_sk_kraj_ma.jsp?kraj={kraj}"), re.S)]
        if not polozky:
            zmena(portal)
        for cid, nazev in polozky:
            m = re.fullmatch(r"(.*?)\s*\(\s*(\w+)\s*\)", text(nazev))
            nazev, okres = m.groups() if m else (text(nazev), "")
            if not re.search(r"(^|- )Test$", nazev):
                r.append((f"{portal}:{cid}", nazev, okres))
    return r


def vyber(okres=None, obec=None, hrbitov=None):
    if hrbitov:
        chci = {x.strip() for x in hrbitov.split(",")}
        if not all(re.fullmatch(r"(sk|sr):\d+", x) for x in chci):
            sys.exit("ID hřbitova má tvar sk:53 nebo sr:81 (pohrebiska.py hrbitovy).")
        r = [h for h in seznam(sorted({x[:2] for x in chci})) if h[0] in chci]
    elif okres:
        chci = {klic(x) for x in okres.split(",")}
        r = [h for h in seznam() if klic(h[2]) in chci]
    else:
        r = [h for h in seznam() if klic(h[1]).startswith(klic(obec))]
    if not r:
        sys.exit("Portály takový hřbitov nemají. Seznam obcí a okresů: pohrebiska.py hrbitovy")
    return r


def vypis(cid, prijmeni="", rodne="", nejvys=None):
    portal, c = cid.split(":")
    if portal == "sr":
        return get("sr", "hladanie_vysledky.php", {"id_obce": c, "priezvisko": prijmeni, "rodne_meno": rodne, "submit": "Vyhľadať"},
                   nejvys=nejvys)
    return get("sk", "vyhladanie_ma.jsp", {"plocha": c, "fil1": prijmeni, "fil2": rodne}, nejvys=nejvys)


def lide(cid, h):
    """Řádky výpisu: (ID hrobu, jméno s titulem, rodné příjmení, místo nebo „“)."""
    r = []
    for tr, b in radky(h):
        if cid.startswith("sr:"):
            m = re.search(r"ukaz_okno\('detaily',\s*'?(\d+)", tr)
            if m and len(b) >= 7:
                hm, rad, chodnik, titul, jmeno, prijmeni, rodne = b[:7]
                misto = ", ".join(x for x in (hm, rad and f"řada {rad}", chodnik and f"chodník {chodnik}") if x)
                r.append((f"sr:{m.group(1)}", " ".join(x for x in (titul, jmeno, prijmeni) if x), rodne, misto))
        else:
            m = re.search(r"detail\('(\d+)',\s*'(\d+)'\)", tr)
            if m and len(b) >= 4:
                jmeno, prijmeni, titul, rodne = b[:4]
                r.append((f"sk:{m.group(2)}:{m.group(1)}", " ".join(x for x in (titul, jmeno, prijmeni) if x), rodne, ""))
    return r


def prazdny(cid):
    """Portál z hřbitova nevydá nikoho. Bez nálezu vypadá odpověď stejně; pohrebiska.sk chce aspoň jedno písmeno."""
    return not any(lide(cid, vypis(cid, p, nejvys=8000)) for p in ([""] if cid.startswith("sr:") else ["K", "M", "S"]))


def hledat(hrbitovy, prijmeni="", rodne=""):
    n, prazdne = 0, []
    for cid, nazev, okres in hrbitovy:
        tvary = [(prijmeni, rodne)]
        if cid.startswith("sk:"):      # rozlišuje diakritiku a evidence ji někdy nemá
            tvary = dict.fromkeys(tvary + [(bez_diakritiky(prijmeni), bez_diakritiky(rodne))])
        nalez = [x for t in tvary for x in lide(cid, vypis(cid, *t))]
        for hid, jmeno, roz, misto in nalez:
            print(" | ".join(x for x in (jmeno, roz and f"rozená {roz}", f"{nazev} ({okres})", misto, f"hrob {hid}") if x), flush=True)
        n += len(nalez)
        if not nalez and prazdny(cid):
            prazdne.append(f"{nazev} ({okres}, {cid})")
    print(f"Nalezeno {n}, prohledané hřbitovy: {len(hrbitovy) - len(prazdne)}.", file=sys.stderr)
    if prazdne:
        print("Portál z nich nevydá nikoho, výsledek tu nic neříká: " + ", ".join(prazdne), file=sys.stderr)


def karta_sr(h):
    """(místo, [slovník osoby])"""
    if "Detaily nie sú" in h:
        sys.exit(NEMA)
    if not any(b[:1] == ["Meno"] for _, b in radky(h)):
        zmena("sr")
    m = re.search(r"miesto\s*<br[^>]*>\s*<b>(.*?)</b>", h, re.S)
    pole = ("Meno", "Priezvisko", "Rodné", "nar.", "úmrtia", "pohrebu", "Miesto-nar.", "Miesto-úmrt.")
    return text(m.group(1)) if m else "", [dict(zip(pole, ("" if x == "-" else x for x in b)))
                                          for _, b in radky(h) if len(b) >= 8 and b[0] != "Meno"]


def karta_sk(h):
    misto, osoby = "", []
    for _, b in radky(h):
        if b[:1] == ["HM:"] and len(b) > 1:
            misto = re.sub(r"\(\s*0\s*,\s*0\s*\)\s*", "", b[1])     # řada a číslo 0 = nevyplněno
            continue
        if b[:1] == ["Meno:"]:
            osoby.append({})
        if osoby and len(b) % 2 == 0:
            for k, v in zip(b[::2], b[1::2]):
                osoby[-1][k.rstrip(":").replace("Dát-", "")] = v.lstrip(".")     # „.1906“ = znají jen rok
    return misto, osoby


def hrob(hid, foto=None):
    c = hid.split(":")
    portal = c[0]
    cesta = f"zosnuly_detaily.php?id={c[1]}" if portal == "sr" else f"info.jsp?detail=m&ide={c[2]}&plocha={c[1]}"
    h = get(portal, cesta)
    misto, osoby = karta_sr(h) if portal == "sr" else karta_sk(h)
    if not osoby:
        sys.exit(NEMA)
    print(f"Hrob {hid} – {misto or '-'}\nUložení v hrobě ({len(osoby)}):")
    for o in osoby:
        navic = [f"{t} {o[k]}" for t, k in (("rozená", "Rodné"), ("pohřeb", "pohrebu"), ("místo narození", "Miesto-nar."),
                                            ("místo úmrtí", "Miesto-úmrt.")) if o.get(k)]
        print(f"- {o.get('Meno', '')} {o.get('Priezvisko', '')} | * {o.get('nar.') or '?'} | † {o.get('úmrtia') or '?'}"
              + (" | " + ", ".join(navic) if navic else ""))
    if re.search(r"(?<!\d)0?1\.0?1\.\d{4}", h):
        print("Pozor: datum 1. 1. bývá zástupné (správa znala jen rok).")
    print(f"Odkaz: {PORTALY[portal][0]}{cesta}")
    if foto:
        m = re.search(r'<img src="((?:foto|photo)/[^"]+)"', h)
        b = get(portal, urllib.parse.quote(html.unescape(m.group(1))), binary=True) if m else b""
        if not b.startswith(b"\xff\xd8"):
            print("Hrob nemá fotku.", file=sys.stderr)
            return
        _os.makedirs(_os.path.dirname(_os.path.abspath(foto)), exist_ok=True)
        with open(foto, "wb") as f:
            f.write(b)
        print(f"Fotka hrobu: {foto}")


def main(a):
    if a[:1] == ["hledat"] and len(a) % 2 == 1:
        p = dict(zip(a[1::2], (x.strip() for x in a[2::2])))
        kde = [k for k in ("--okres", "--obec", "--hrbitov") if p.get(k)]
        if set(p) - {"--prijmeni", "--rodne", "--okres", "--obec", "--hrbitov"} or len(kde) != 1:
            sys.exit(__doc__)
        if not (p.get("--prijmeni") or p.get("--rodne")):
            sys.exit("Zadej --prijmeni nebo --rodne.")
        hledat(vyber(**{kde[0][2:]: p[kde[0]]}), p.get("--prijmeni", ""), p.get("--rodne", ""))
    elif a[:1] == ["hrob"] and len(a) in (2, 4) and (len(a) == 2 or a[2] == "--foto"):
        if not re.fullmatch(r"sr:\d+|sk:\d+:\d+", a[1]):
            sys.exit("ID hrobu opiš z výpisu `hledat` (sk:53:153 nebo sr:143868).")
        hrob(a[1], a[3] if len(a) == 4 else None)
    elif a[:1] == ["hrbitovy"] and len(a) <= 2:
        k = klic(a[1]) if len(a) == 2 else ""
        r = [h for h in seznam() if klic(h[1]).startswith(k) or klic(h[2]) == k]
        for h in r:
            print(" | ".join(h))
        if not r:
            print("Žádný hřbitov nenalezen (portály mají jen část obcí; zkus cintoriny.py).", file=sys.stderr)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
