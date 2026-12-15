#!/usr/bin/env python3
"""Čistenie textov pre web (ck-pedigree): z poznámok, súhrnov, faktov a textov bočných príbuzných odstráni stopy
práce – „Zapsáno na pokyn uživatele …“, „OPRAVA 18. 11. 2026 (…):“, „čteno mnou“, „deník #123“, „(#1312)“, „noční
běh“, „pomocník“, čísla osôb v zátvorkách, VEĽKÉ PÍSMENÁ zvýraznení (vlastné mená z dát zostanú s veľkým začiatočným)
a žargón (prob → pravdepodobne, doc → doložené). Rozumie českým aj slovenským značkám („čítané mnou“, „denník #123“,
„Zapísané na pokyn používateľa“, „DOPLNENÉ …:“ …). Dáta v data/ sa nemenia – čistí sa len výstup webu
(tools/export_web.py ho volá pri `npm run data`).

Dátum udalosti z rokov 2020–2039 ostáva: dátum hneď za značkou alebo slovom udalosti („† 12. 3. 2021“, „zomrela
3. 1. 2024“, „narodený v Nitre 5. 5. 2020“) sa nemaže; za dátum práce sa berie len dátum bez takého slova alebo
s pracovným slovom medzi („úmrtie zapísané 5. 12. 2026“). Čísla pri jednotkách („vo veku (72) rokov“) ostávajú.
Známe obmedzenie: titul „doc. Novák“ sa prepíše na „doložené. Novák“ (v poznámkach sa „doc.“ na konci vety používa
ako stav) – titul píš celý („docent“).

Kontrola: `python3 -I tools/cisty_text.py [číslo osoby …]` vypíše pôvodný a vyčistený text poznámky.
"""
import re

D26 = (r"(?:(?:\d{1,2}\.\s?(?:→|[–/-])\s?)?\d{1,2}\.\s?\d{1,2}\.\s?20[2-3]\d"   # dátum práce (2026 …), aj 21.→22. 11. 2026
       r"|\b\d{1,2}\.\s?20[2-3]\d)")
# dátum udalosti (nie práce): značka alebo slovo udalosti a za ním najviac 4 slová bez pracovného slova
_UDALOST = (r"(?:[*×†∞⚭]|\b(?:nar\.|narodil\w*|naroden\w*|narozen\w*|pokrsten\w*|pokřtěn\w*|zomrel\w*|zemřel\w*|"
            r"umrel\w*|umřel\w*|skonal\w*|pochovan\w*|pohřben\w*|zosobášen\w*|zosobášil\w*|oddan[ýáíé]\w*|oddán\w*|"
            r"vydala\w*|oženil\w*|rozviedl\w*|rozvedl\w*|rozveden\w*|ovdovel\w*|ovdověl\w*))")
# podstatné mená (krst, úmrtie, sobáš) sem nepatria: „úmrtie doložené 5. 12. 2026“ je dátum práce
_PRACOVNE = (r"(?:čítan|čten|zapís|zaps|overen|ověřen|doplnen|doplněn|oprav|nájden|nalezen|nájd|našiel|našl|mnou|pomocn|"
             r"denník|deník|fable|beh|běh|pokyn|rozhodnut|kart|stiahnut|stažen|hľadan|hledán|prehľad|prohled|import|"
             r"export|uložen|aktualiz|stav|kontrol|dolož|rozbor|zoznam|seznam|(?:z|ze|zo|do|od|k|ke|ku)(?=\s))")
DATUM_UDALOSTI = re.compile(_UDALOST + r"(?:\s+(?!" + _PRACOVNE + r")[^\s.;:()#\x00]+){0,4}\s*$", re.I)


def _chran_datumy(text):
    """Dátumy udalostí z rokov 2020–2039 nahradí značkami, aby ich čistenie „dátumov práce“ nezmazalo."""
    chranene = []

    def nahrad(m):
        if DATUM_UDALOSTI.search(text[max(0, m.start() - 80):m.start()]):
            chranene.append(m.group(0))
            return f"\x01{len(chranene) - 1}\x01"
        return m.group(0)
    return re.sub(D26, nahrad, text), chranene


def _vrat_datumy(text, chranene):
    return re.sub(r"\x01(\d+)\x01", lambda m: chranene[int(m.group(1))], text)


BEZ_OSOBY_PRED = re.compile(r"(?:\b(?:veku?|vek|věku?|čp|č|pag|fol|sn|str|s|roku?|r)\.?)\s*$", re.I)
BEZ_OSOBY_ZA = re.compile(r"\s*(?:rok|let\b|r\.|ročn|zl\b|zlat|kr\b|gr\b|ha\b|km\b|jutár|jiter|kusov|kusů|%)", re.I)


def _osoba_v_zatvorke(m, je_osoba):
    """„(72)“ sa zmaže, len keď je to číslo osoby – nie vek, číslo domu či suma („vo veku (72) rokov“)."""
    if BEZ_OSOBY_PRED.search(m.string[:m.start()]) or BEZ_OSOBY_ZA.match(m.string[m.end():]):
        return m.group(0)
    return "" if je_osoba(m) else m.group(0)


SK_FRAZA = r"(?:(?!\.\s+[„“\"A-ZÁÄČĎÉÍĹĽŇÓÔŔŠŤÚÝŽ])[^,;:()„“\"]){0,40}"
PROC = re.compile("|".join([
    r"[Zz]aps[aá]n[ayo]?\s+(?:na\s+pokyn|po\s+schválení)\s+(?:uživatele|používateľa)(?:\s+" + D26 + r")?",
    r"[Zz]apísan[éáýí]?\s+(?:na\s+pokyn|po\s+schválení)\s+(?:používateľa|používateľom|uživatele)(?:\s+" + D26 + r")?",
    r"pokyn\s+(?:uživatele|používateľa):[^);]*",
    r"(?:na\s+pokyn|na\s+podnet|po\s+schválení)\s+(?:uživatele|používateľa|používateľom)",
    r"schválen[oayéá]?\s+(?:uživatelem|používateľom)", r"od\s+(?:uživatele|používateľa)(?:\s+" + D26 + r")?",
    r"\bčteno\s+(?:mnou|pomocníkem)(?:\s+(?:a|nebo)\s+(?:Fable|pomocníkem|mnou))?(?:\s+(?:při|ve|v|na|na\s+zoomu)\s+[^,;:()]{0,40})?(?:\s+" + D26 + r")?",
    r"\bčítan[éáý]\s+(?:mnou|pomocníkom)(?:\s+(?:a|alebo)\s+(?:Fable|pomocníkom|mnou))?(?:\s+(?:pri|vo|v|na|na\s+zoome)\s+" + SK_FRAZA + r")?(?:\s+" + D26 + r")?",
    r"čítané\s+mnou(?:\s+" + D26 + r")?", r"\bmnou\s+čteno\b", r"\bmnou\s+čítané\b",
    r"\b(?:z|ze|zo|do|od|k|ke|ku)\s+" + D26,
    r"\b(?:čítan[ýáé]|čítaním)\s+mnou(?:\s+(?:pri|vo|v|na)\s+" + SK_FRAZA + r")?",
    r"\b(?:čítan[ýáé]|čten[aoyý]?|čtením|čteno)\s+mnou(?:\s+(?:při|ve|v|na)\s+[^,;:()]{0,40})?",
    r"\(?\s*(?:(?:jen|len)\s+kandidát,\s*)?karta\s+K\d+(?:\s+v\s+kandidati\.md)?(?:\s+znov[ua]\s+rozhodnutá)?\s*\)?",
    r"(?:noční\s+běh|nočný\s+beh)(?:\s+[A-Z]?\d+[.→]*)?(?:\s+\d+\.\s*→)?", r"\bpomocník(?:em|om)?\s+(?:[a-z]+\d+|[A-Z]{1,3})\b",
    r"snímky\s+čteny\s+pomocníkem", r"snímky\s+čítané\s+pomocníkom", r"\(pomocník\)",
    r"[Čč]ten[oa]?\s+pomocník(?:em|y)(?:\s+na\s+snímcích\s+FamilySearch)?",
    r"[Čč]ítan[éáý]\s+pomocník(?:om|mi)(?:\s+na\s+snímkach\s+FamilySearch)?",
    r"\(?(?:čtení|čítanie)\s+pomocníka(?:\s+[A-Z0-9]+)?\)?", r"pomocník\s+\w*\d\w*\s+to\s+(?:objevil|objavil)",
    r"(?:podle|podľa)\s+pomocníka",
    r"na\s+pokyn\s+uživatele(?:\s+po\s+nočním\s+běhu\s+\d+)?", r"na\s+pokyn\s+používateľa(?:\s+po\s+nočnom\s+behu\s+\d+)?",
    r"\((?:uživatel|používateľ)\)",
    r"(?:v\s+)?(?:nočním\s+běhu|nočný\s+beh|nočnom\s+behu)(?:\s+\d+)?",
    r"(?:(?:čtení|čítanie)\s+)?Fable(?:\s+" + D26 + r")?(?:\s*#\d+)?",
    r"(?:deník|denník)\s*#\d+(?:\s*[–-]\s*#?\d+)?(?:\s*,\s*#\d+)*",
    r"#\d+(?:\s*[–-]\s*#?\d+)?",
    r"(?:zapsáno|zapísané)\s+(?:" + D26 + r")", r"(?:zapsáno|zapísané)\s+do\s+stromu",
    r"(?:" + D26 + r")(?:\s+(?:večer|ráno|odpoledne|popoludní|poobede|v\s+noci))?",
]))
ZNACKY = re.compile(r"\b(?:OPRAVA|DOPLNĚNO|DOPLNĚNÍ|DOPLNENÉ|DOPLNENIE|NOVĚ|NOVÉ|NOVO|OVĚŘENO(?:\s+MNOU)?|"
                    r"OVERENÉ(?:\s+MNOU)?|ROZHODNUTO|ROZHODNUTÉ|"
                    r"KARTA\s+K\d+[^:]*?|ZNOVU\s+ČTENO|ZNOV[UA]\s+ČÍTANÉ|ONLINE\s+HLEDÁNÍ|ONLINE\s+HĽADANIE|UPOZORNĚNÍ|"
                    r"UPOZORNENIE|POZOR|INDEX\s+FS)"
                    r"(?:\s+" + D26 + r"(?:\s+(?:večer|ráno))?)?(?:\s*\([^)]*\))?(?:\s+" + D26 + r")?\s*:\s*")
VETA_POKYN = re.compile(r"(?:(?<=^)|(?<=[.;]\s))[^.;]{0,80}?\b[Zz]aps[aá]n[iyao]?\s+(?:na\s+pokyn|po\s+schválení)\s+(?:uživatele|používateľa)(?:\s+" + D26 + r")?(?:\s*\([^)]*\))?\s*[.;]?\s*")
VETA_POKYN_SK = re.compile(r"(?:(?<=^)|(?<=[.;]\s))[^.;(]{0,80}?\b[Zz]apísan[éáýí]?\s+(?:na\s+pokyn|po\s+schválení)\s+(?:používateľa|používateľom|uživatele)(?:\s+" + D26 + r")?(?:\s*\([^)]*\))?\s*[.;]?\s*")
OSOBA = re.compile(r"\s*\((\d{1,4})\)")
VELKE = re.compile(r"\b[A-ZÁČĎÉĚÍĹĽŇÓÔŘŠŤÚŮÝŽ]{4,}(?:\s+[A-ZÁČĎÉĚÍĹĽŇÓÔŘŠŤÚŮÝŽ]{1,}(?![a-záčďéěíĺľňóôřšťúůýž]))*\b")
OSOBY = set()     # čísla osôb (Kekulé) – len tie sa z „(127)“ odstránia
VLASTNE = set()   # vlastné mená z dát (naplní nacitaj_mena) – VEĽKÉ slovo, ktoré je menom, sa píše s veľkým začiatočným
NECHAJ = {"ARON", "MZA", "SOA", "SOKA", "MÚ", "FS", "RK", "ŠA", "SOkA", "DGS", "AHMP", "OCR", "MEK"}
PREVOD = {"MYHERITAGE": "MyHeritage", "FAMILYSEARCH": "FamilySearch"}
ZARGON = [(re.compile(r"\bStav\s+prob\b"), "Stotožnenie je pravdepodobné"), (re.compile(r"\bStav\s+doc\b"), "Doložené"),
          (re.compile(r"\s*\((?:dříve jen pomocník|predtým len pomocník|zoom pomocníka)\)"), ""),
          (re.compile(r"\s*\(beh\s+\w+[^)]*\)"), ""),
          (re.compile(r"\bstav\s+prob\b(?:\s+(?:jako|ako)\s+u\s+\d+)?"), "stotožnenie pravdepodobné"),
          (re.compile(r"\boznačen[oa]?\s+prob\b"), "označené ako pravdepodobné"),
          (re.compile(r"\boznačen([éáý])\s+(?:ako\s+)?prob\b"), r"označen\1 ako pravdepodobn\1"),
          (re.compile(r"\b(?:(?:jen|len)\s+)?prob\b"), "pravdepodobne"), (re.compile(r"\bdoc\b"), "doložené"),
          (re.compile(r",?\s*proto\s+v\s+„y“\s+otazník"), ""), (re.compile(r",?\s*preto\s+v\s+„y“\s+otáznik"), ""),
          (re.compile(r"\bmnou\s+neověřen[oa]"), "neoverené"), (re.compile(r"\bneověřen([oa])\s+mnou\b"), r"neověřen\1"),
          (re.compile(r"\b(\w+(?:en|an)[aoyéáýí]?)\s+mnou\b"), r"\1"), (re.compile(r"\bmnou\s+(ne\w+)"), r"\1"),
          (re.compile(r"\b(ověřen[oa]?)\s+pomocníkem\b"), r"\1"), (re.compile(r"\b(overen[éáý]?)\s+pomocníkom\b"), r"\1"),
          (re.compile(r"\s*\(mnou\)"), ""),
          (re.compile(r"\s*\(porovnáno\s+mnou\s+s\s+výřezy\)"), ""), (re.compile(r"\s*\(porovnané\s+mnou\s+s\s+výrezmi\)"), ""),
          (re.compile(r"\bčtu\s+mnou\b"), "čteno"), (re.compile(r"\bčteném\s+mnou\b"), "čteném"),
          (re.compile(r"(?:(?<=^)|(?<=[.;]\s))(?:Nová\s+osoba|Zapsáno,\s+doplněno|Zapsáno\s+na\s+upozornění\s+uživatele[^.]*"
                      r"|Zapísané,\s+doplnené|Zapísané\s+na\s+upozornenie\s+používateľa[^.]*)\.\s*"), ""),
          (re.compile(r"\buživatel\s+upřesnil"), "upresnené"), (re.compile(r"\bpoužívateľ\s+upresnil"), "upresnené"),
          (re.compile(r"překlep\s+uživatele"), "preklep"), (re.compile(r"preklep\s+používateľa"), "preklep"),
          (re.compile(r"čeká\s+rozhodnutí\s+uživatele"), "nerozhodnuté"),
          (re.compile(r"čaká\s+na\s+rozhodnutie\s+používateľa"), "nerozhodnuté"),
          (re.compile(r"\bside\s+u\b"), "boční príbuzní u")]
UZIVATEL = [(re.compile(r"k\s+rozhodnutí\s+uživatele"), "nerozhodnuté"),
            (re.compile(r"(?:k|na)\s+rozhodnuti[eu]\s+používateľa"), "nerozhodnuté")]


def nacitaj_mena(P, SIDE=(), mista=()):
    """Vlastné mená (priezviská, obce) – aby sa z „Anna BEŇA“ stalo „Anna Beňa“, nie „Anna beňa“."""
    OSOBY.update(int(k) for k in P)
    for p in list(P.values()) + list(SIDE):
        for t in [p.get("n", ""), p.get("cz", "")] + list(p.get("varianty", [])):
            for w in re.findall(r"[A-ZÁČĎÉĚÍĹĽŇÓÔŘŠŤÚŮÝŽ][a-záčďéěíĺľňóôřšťúůýžäöüß]+", t or ""):
                VLASTNE.add(w)
    for m in mista:
        for w in re.findall(r"[A-ZÁČĎÉĚÍĹĽŇÓÔŘŠŤÚŮÝŽ][a-záčďéěíĺľňóôřšťúůýžäöüß]+", m):
            VLASTNE.add(w)


def _zatvorka(m):
    medzera, obsah = m.group(1), m.group(2)
    if obsah.strip() in ("?", "!", "sic", "sic!"):
        return m.group(0)
    casti = []
    for c in obsah.split(";"):
        c2 = PROC.sub("", c)
        c2 = re.sub(r"^[\s,–-]+|[\s,–-]+$", "", c2)
        c2 = re.sub(r"\s{2,}", " ", c2)
        if c2 and re.search(r"[0-9A-Za-zÀ-ž]", c2):
            casti.append(c2)
    return f"{medzera}({'; '.join(casti)})" if casti else ""


def _velke(m):
    w = m.group(0)
    if w in NECHAJ or re.fullmatch(r"[IVXLC]+", w):
        return w
    if w.upper() in PREVOD:
        return PREVOD[w.upper()]
    def meno(x):
        if x.capitalize() in VLASTNE:
            return True
        n = max(4, len(x) - 2)
        return len(x) >= 4 and any(len(v) >= 4 and v.lower()[:n] == x.lower()[:n] for v in VLASTNE)
    out = " ".join(x.capitalize() if meno(x) else x.lower() for x in w.split())
    if re.search(r"(?:^|[.!?])\s*$", m.string[:m.start()]):
        out = out[:1].upper() + out[1:]
    return out


def cisti(text):
    if not isinstance(text, str) or not text:
        return text
    t, chranene = _chran_datumy(text)
    t = VETA_POKYN_SK.sub("", VETA_POKYN.sub("", t))
    t = ZNACKY.sub("\x00", t)
    # zátvorky (bez vnorenia) – po častiach oddelených „;“
    for _ in range(2):
        t = re.sub(r"(\s*)\(([^()]*)\)", _zatvorka, t)
    t = PROC.sub("", t)
    t = OSOBA.sub(lambda m: _osoba_v_zatvorke(m, lambda m: (int(m.group(1)) in OSOBY or not OSOBY) and not (1500 <= int(m.group(1)) <= 2030)), t)
    t = re.sub(r"\s*\((\d{1,4}(?:\s*,\s*\d{1,4})+)\)", lambda m: _osoba_v_zatvorke(m, lambda m: all((int(x) in OSOBY or not OSOBY) and not (1500 <= int(x) <= 2030) for x in re.findall(r"\d+", m.group(1)))), t)
    t = VELKE.sub(_velke, t)
    for rx, nove in ZARGON + UZIVATEL:
        t = rx.sub(nove, t)
    # upratovanie interpunkcie
    t = re.sub(r"\(\s*[,;:–-]?\s*\)", "", t)
    t = re.sub(r"\(\s*[,;]\s*", "(", t)
    t = re.sub(r"\s*[,;]\s*\)", ")", t)
    t = re.sub(r"\s+([,;:.)])", r"\1", t)
    t = re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", t)
    t = re.sub(r"\.\s+[,;:]\s*", ". ", t)
    t = re.sub(r"\s*–\s*([,;.)])", r"\1", t)
    t = re.sub(r"\s+[–-]\s+\(", " (", t)
    t = re.sub(r"\.\s*\.", ".", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"^[\s,;:.–-]+", "", t)
    t = re.sub(r"\x00\s*(.)", lambda m: m.group(1).upper() if re.search(r"(?:^|[.!?])\s*$", t[:m.start()]) else m.group(1), t)
    t = t.replace("\x00", "")
    t = re.sub(r"^\s*([a-záäčďéěíĺľňóôřŕšťúůýž])", lambda m: m.group(1).upper(), t)
    return _vrat_datumy(t, chranene).strip()


PREPIS_CTENO = re.compile(r"\s*[–-]?\s*(?:(?:[Zz]novu\s+)?[Čč]ten[oa]?\s+(?:(?:v|ve|při|na)\s+[^;)\]]*?)?"
                          r"|(?:[Zz]nov[ua]\s+)?[Čč]ítan[éáý]\s+(?:(?:v|vo|pri|na)\s+[^;)\]]*?)?)" + D26 + r"[^;)\]]*\)?")


def cisti_prepis(text):
    """Ľahšie čistenie prepisov (orig/cs): nemení latinský text ani čísla v zátvorkách, len pracovné poznámky."""
    if not isinstance(text, str) or not text:
        return text
    text, chranene = _chran_datumy(text)
    t = re.sub(r"\s*,?\s*jak\s+jsem\s+se\s+domníval\s+v\s+deníku\s*#\d+", "", text)
    t = re.sub(r"\s*,?\s*ako\s+som\s+sa\s+domnieval\s+v\s+denníku\s*#\d+", "", t)
    t = re.sub(r"[;,]?\s*viz\s+deník\s+č\.\s*\d+", "", t)
    t = re.sub(r"[;,]?\s*(?:pozri|viď)\s+denník\s+č\.\s*\d+", "", t)
    t = re.sub(r"\b(?:OPRAVA|DOPLNĚNO|DOPLNENÉ|NOVĚ|OVĚŘENO|OVERENÉ)[^:\]]{0,80}:\s*", "", t)
    t = PREPIS_CTENO.sub("", t)
    t = ZNACKY.sub("", t)
    t = PROC.sub("", t)
    for rx, nove in UZIVATEL:
        t = rx.sub(nove, t)
    t = re.sub(r"\[\s*[,;:–-]?\s*\]", "", t)
    t = re.sub(r"\(\s*[,;:–-]?\s*\)", "", t)
    t = re.sub(r"\[\s*[,;]\s*", "[", t)
    t = re.sub(r"\s*[,;]\s*([\])])", r"\1", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\s+([,;.\])])", r"\1", t)
    t = re.sub(r"([,;])\s*[,;]", r"\1", t)
    t = re.sub(r"\.\s*;\s*", ". ", t)
    t = re.sub(r"\(\s*[;,]\s*", "(", t)
    return _vrat_datumy(t, chranene).strip()


if __name__ == "__main__":
    import sys
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:   # nápoveda namiesto behu (alebo pádu)
        sys.exit(__doc__.strip())
    import sys as _sys_utf8
    for _s in (_sys_utf8.stdout, _sys_utf8.stderr):   # UTF-8 výstup aj na Windows (konzola cp1252, -I ignoruje PYTHONUTF8)
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    import os, sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ns = {}
    exec(open(os.path.join(root, "data", "osoby.py"), encoding="utf-8").read(), ns)
    P = ns["P"]
    nacitaj_mena(P, ns.get("SIDE", []))
    ks = [int(x) for x in sys.argv[1:]] or sorted(P)
    for k in ks:
        n = P[k].get("note", "")
        if isinstance(n, (list, tuple)):
            n = " ".join(f"{h}: {x}" for h, x in n)
        print(f"===== {k} {P[k].get('n')}\n--- pôvodne:\n{n}\n--- web:\n{cisti(n)}\n")
