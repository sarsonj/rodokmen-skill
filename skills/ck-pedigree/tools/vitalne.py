#!/usr/bin/env python3
"""Horná časť stránky osoby: z faktov (pole f v data/osoby.py) vyberie narodenie/krst, sobáše a úmrtie/pohreb
a skráti ich na značku + dátum + miesto. Ostatné fakty (a plné znenie skrátených riadkov) idú do časti „Podrobnosti“.

Značky a slová dátumu z českých faktov sa v hornej časti ukážu po slovensky („pokřtěn před 1750“ → „pokrstený pred 1750“).
Ručná oprava pre jednu osobu: v osoby.py pole `hore=[...]` (presné riadky hornej časti) – má prednosť pred odhadom.
Kontrola výstupu: `python3 -I tools/vitalne.py` vypíše hornú časť všetkých osôb.
"""
import re

MES = r"(?:I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII)"
DATUM = (r"(?:(?:asi|kolem|okolo|před|pred|po|mezi|medzi|cca|nejpozději|najneskôr|nejdříve|najskôr|ca\.?|≈)\s+)*"
         r"(?:\d{1,2}\.(?:/\d{1,2}\.)?\s*(?:\[\d{1,2}\.\]|\d{1,2}\.)\s*\d{3,4}|\d{1,2}\.\s*" + MES + r"\.?\s*\d{4}|" + MES + r"/\d{4}|\d{4}(?:\s*/\s*\d{2,4})?(?:\s*[–-]\s*\d{2,4})?)"
         r"(?:\s*\(\?\))?"
         r"(?:\s+(?:a|nebo|alebo|či|–|-)\s+\d{1,2}\.\s*\d{1,2}\.\s*\d{3,4})?")
ZNACKY = [
    ("N", r"^\*\s*"),
    ("N", r"^(?:pokřtěn[aý]?|pokrsten[áý]?|narozen[aý]?|naroden[áý]|narodil[a]?\s+sa|nar\.)\s+"),
    ("Z", r"^†\s*"),
    ("Z", r"^(?:zemřel[a]?|zomrel[a]?|pohřben[aý]?|pochovan[áý]?)\s+"),
    ("O", r"^(?:×|∞|⚭)\s*"),
    ("O", r"^(?:sňatek|sobáš|oddán[aý]?|oddaní|zosobášen[ýáí])\s+"),
]
# kde končí miesto: zátvorka s poznámkou, čiarka, pomlčka, dvojbodka, úvodzovky, „ve věku“ …
KONIEC = re.compile(r"\s*(?:\((?![^)]*\b(?:dnes|dnešní|dnešn[ýéá]|=)\b)|,|;|:|\s[–—-]\s|„|\"|\bjako\b|\bako\b|\bve věku\b|\bvo veku\b|\bv \d|\bstár\w*\s|\bpohřben|\bpochovan|\bmanžel|\bvdov|\bsyn\b|\bdcer|\bdcér|\bčteno|\bčítané|\bindex|\bpodle|\bpodľa|\bsvědci|\bsvedkovia|\bzáznam|\bzápis)", re.I)
PRISL = re.compile(r"^(?:v|ve|vo|na|u|z|ze|zo)\s+", re.I)


NEISTE = re.compile(r"^(?:PRAVDĚPODOBNĚ|pravděpodobně|PRAVDEPODOBNE|pravdepodobne|snad|azda|asi)\s+(?=[*†×∞])")


def _znacka(line):
    for druh, rx in ZNACKY:
        m = re.match(rx, line, re.I)
        if m:
            return druh, line[:m.end()].strip(), line[m.end():]
    return None, None, None


KRSTNE = set("""Adam Adamus Adalbert Adalbertus Agnes Alojz Alžběta Alžbeta Andreas Andrej Anna Anežka Antonín Antonius Anton
Apolena Apollonia Barbara Barbora Bartholomaeus Bernard Bernardus Božena Catharina Cathar Clara Corona Dorota Dorothea Elisabetha
Elisabeth Elisab Emericus Eva Florian Franciscus Franz František Georg Georgius Gottfried Gregorius Helena Ignatz Ignaz Imre István
Jakob Jacobus Jakub Jan Ján Joannes Johann Johanna Josef Josefa Josephus Joseph József Jozef Judita Juditha Justina Katalin Kateřina
Katarína Katharina Kašpar Klara Klára Lajos Laurentius Lorenz Lucia Ludmilla Magdalena Margaretha Maria Mária Marie Mariana Marianna
Marina Maryna Martin Martinus Matěj Mathias Matthias Matthäus Matouš Michael Michal Mikuláš Miklós Nicolaus Pál Paulina Paulus Pavel
Petrus Petr Róbert Robert Rosalia Rozálie Rosina Stephanus Štefan Susanna Tomáš Thomas Theresia Ursula Valentin Valentín Václav
Vavřinec Veronica Veronika Vojtěch Wenzel Wentzl Zsófia Zsuzsanna
Juraj Pavol Peter Imrich Ondrej Matej Vojtech Ladislav Šimon Zuzana Terézia Rozália Magdaléna Juliana Apolónia""".split())


def _mena_partnera(k, P):
    """Mená manžela/manželky (osoba k^1) – aby sa pri sobáši neodrezali ako miesto."""
    if not k or k < 2 or (k ^ 1) not in P:
        return []
    q = P[k ^ 1]
    out = [q.get("n", ""), q.get("cz", "")] + list(q.get("varianty", []))
    return [x for x in out if x]


def skrat(line, k=None, P=None):
    """Vráti (druh, krátky riadok) alebo (None, None)."""
    line = line.strip()
    neiste = bool(NEISTE.match(line))
    line = NEISTE.sub("", line)
    druh, zn, rest = _znacka(line)
    if not druh:
        return None, None
    rest = re.sub(r"^\s*(?:I{1,3}|IV)\.\s+(?=\d)", " ", rest)   # „× I. 17. 2. 1890“ = prvý sobáš
    m = re.match(r"\s*(" + DATUM + r")", rest)
    if not m:
        return None, None
    datum = re.sub(r"\s+", " ", m.group(1)).strip()
    zvysok = rest[m.end():]
    # miesto: po prvý oddeľovač
    e = KONIEC.search(zvysok)
    miesto = (zvysok[:e.start()] if e else zvysok).strip()
    # pri sobáši odrež meno partnera (číslo osoby v zátvorke alebo známe meno)
    if druh == "O" and miesto:
        for meno in sorted(_mena_partnera(k, P or {}), key=len, reverse=True):
            i = miesto.find(meno)
            if i == -1:
                i = miesto.find(meno.split()[0]) if meno.split() and len(meno.split()[0]) > 2 else -1
            if i > 0:
                miesto = miesto[:i]
                break
        # „Římov Kateřina Heřmanová“ – dve slová s veľkým písmenom za miestom bez predložky = meno
        mm = re.match(r"^(.*?)\s+(?:s\s+)?[A-ZÁČĎÉĚÍĹĽŇÓÔŘŠŤÚŮÝŽ][a-záčďéěíĺľňóôřšťúůýž]+\s+[A-ZÁČĎÉĚÍĹĽŇÓÔŘŠŤÚŮÝŽ][a-záčďéěíĺľňóôřšťúůýž]+(?:ov[áa]|á)?\s*$", miesto)
        if mm and mm.group(1):
            pass
    if miesto.count("(") > miesto.count(")"):
        i = miesto.rfind("(")
        vnutri = miesto[i + 1:].strip()
        miesto = (miesto[:i].strip() + f" ({vnutri})") if vnutri.startswith(("dnes", "dnešní", "dnešn")) else miesto[:i]
    if druh == "O" and miesto:
        slova = miesto.split()
        for i, w in enumerate(slova):
            if w.strip("(),.") in KRSTNE:
                miesto = " ".join(slova[:i])
                break
    miesto = PRISL.sub("", miesto).strip(" .,;–-")
    if len(miesto) > 70:   # príliš dlhé = nie je to miesto
        miesto = ""
    znak = {"N": "*", "Z": "†", "O": "×"}[druh]
    if zn.lower().startswith(("pokřt", "pokrst")):
        znak = zn.split()[0]
    elif zn.lower().startswith(("pohřb", "pochov")):
        znak = zn.split()[0]
    kratky = f"{znak} {datum}" + (f" {miesto}" if miesto else "") + (" (?)" if neiste else "")
    return druh, kratky.strip()


def _presne(datum_riadok):
    return bool(re.search(r"\d{1,2}\.\s*\d{1,2}\.\s*\d{3,4}", datum_riadok)) and not re.search(r"\b(asi|kolem|okolo|před|pred|po|mezi|medzi)\b", datum_riadok)


SK_ZNAK = (("pokřt", "pokrstená", "pokrstený"), ("pohřb", "pochovaná", "pochovaný"))
SK_DATUM = {"před": "pred", "kolem": "okolo", "mezi": "medzi", "nejpozději": "najneskôr", "nejdříve": "najskôr", "nebo": "alebo"}


def po_slovensky(kratky):
    """Krátky riadok hornej časti po slovensky: české „pokřtěn/pohřbena“ → „pokrstený/pochovaná“, slová dátumu
    („před“, „kolem“, „mezi“, „nebo“ …) → „pred“, „okolo“, „medzi“, „alebo“. Miesto (za dátumom) zostane, ako je."""
    znak, _, zvysok = kratky.partition(" ")
    for cz, zena, muz in SK_ZNAK:
        if znak.lower().startswith(cz):
            sk = zena if znak.lower().endswith("a") else muz
            znak = sk[0].upper() + sk[1:] if znak[:1].isupper() else sk
    m = re.match(r"\s*(" + DATUM + r")", zvysok)
    if m:
        datum = re.sub(r"\b(" + "|".join(SK_DATUM) + r")\b", lambda x: SK_DATUM[x.group(1)], m.group(1))
        zvysok = zvysok[:m.start(1)] + datum + zvysok[m.end(1):]
    return (znak + " " + zvysok).strip()


def vitalne(p, k=None, P=None):
    """Vráti (hore, podrobnosti): hore = krátke riadky (narodenie, sobáše, úmrtie) po slovensky, podrobnosti = ostatné
    fakty (porovnávajú sa s pôvodnými krátkymi riadkami, ručné hore=[…] sa nemení)."""
    fakty = list(p.get("f", []))
    if p.get("hore") is not None:
        hore = list(p["hore"])
        return hore, [x for x in fakty if x.strip() not in hore]
    najdene = {"N": [], "O": [], "Z": []}
    for line in fakty:
        druh, kratky = skrat(line, k, P)
        if druh:
            najdene[druh].append((kratky, line))
    vyber = []
    for druh in ("N", "O", "Z"):
        kand = najdene[druh]
        if not kand:
            continue
        if druh == "O":   # všetky sobáše, bez duplicít podľa roku
            roky, seen = [], set()
            for kr, ln in kand:
                rok = (re.findall(r"\d{4}", kr) or [kr])[0]
                if rok not in seen:
                    seen.add(rok)
                    roky.append((kr, ln))
            vyber += roky
        else:             # jedno narodenie a jedno úmrtie: presný dátum má prednosť pred odhadom
            presne = [x for x in kand if _presne(x[0])]
            vyber.append((presne or kand)[0])
    # zoradiť: narodenie, sobáše (podľa roku), úmrtie
    def rok(x):
        r = re.findall(r"\d{4}", x[0])
        return int(r[0]) if r else 9999
    n = [x for x in vyber if x in najdene["N"]]
    o = sorted([x for x in vyber if x in najdene["O"]], key=rok)
    z = [x for x in vyber if x in najdene["Z"]]
    vyber = n + o + z
    hore = [kr for kr, _ in vyber]
    podrobnosti = [x for x in fakty if x.strip() not in hore]
    return [po_slovensky(kr) for kr in hore], podrobnosti


if __name__ == "__main__":
    import sys
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:   # nápoveda namiesto behu (alebo pádu)
        sys.exit(__doc__.strip())
    import sys as _sys_utf8
    for _s in (_sys_utf8.stdout, _sys_utf8.stderr):   # UTF-8 výstup aj na Windows (konzola cp1252, -I ignoruje PYTHONUTF8)
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    import os, sys, runpy
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ns = runpy.run_path(os.path.join(root, "data", "osoby.py"))
    P = ns["PEOPLE"] if "PEOPLE" in ns else ns.get("P")
    for k in sorted(P):
        h, _ = vitalne(P[k], k, P)
        print(f"{k:5} {P[k].get('n','')[:28]:28} | " + " | ".join(h))
