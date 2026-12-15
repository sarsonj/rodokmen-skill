#!/usr/bin/env python3
"""Rozšírená kontrola dát – doplnok k tools/kontrola.py (ck-pedigree).

Spustenie z koreňa projektu:  python3 -I tools/kontrola_plus.py [--vsetko]   (Windows: python -I -X utf8 …)
Spúšťa sa po kontrola.py, po každej zmene osôb (SKILL.md, krok 7). Chyby (kód 1) treba opraviť, upozornenia preveriť.

Kontroluje:
  1. duplicitné čísla osôb v data/osoby.py (Python by druhé ticho prepísal – zistí sa zo zdrojového textu),
  2. rodiča na nesprávnom mieste vo vetve (v texte „otec X (N)“ u osoby k, ale k a N nie sú rodič a dieťa;
     „otec“ s nepárnym číslom / „matka“ s párnym),
  3. nepravdepodobné veky a časové rozpory (rodič mladší ako ~14 r. pri narodení dieťaťa, matka nad ~52 r.,
     otec nad ~75 r., rodič mŕtvy pred narodením dieťaťa, vek pri úmrtí nad 105 r., úmrtie pred narodením;
     pri približných rokoch („asi“, „?“) väčšia tolerancia),
  4. tvrdenia „sobáš nenájdený/nenalezen“, hoci osoba aj jej manžel(ka) už citujú zápis sobáša,
  5. istotu spojení: doložené (doc) osoby, ku ktorým vedie od osoby 1 aspoň jedno neisté spojenie dieťa → rodič.
     Sila spojenia = pole `istota` dieťaťa (`otec` / `matka`: doc, prob, fam, mh, unk), inak stav `st` rodiča;
     údaj rodiny (`fam`) pri rodičoch a starých rodičoch (čísla do 15) sa berie ako spoľahlivý.
Odpojené vetvy (chýbajúce dieťa k // 2) hlási už kontrola.py. Bez --vsetko vypíše pri bode 5 len súhrn.
"""
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SILA = {"doc": 4, "prob": 3, "fam": 2, "mh": 1, "unk": 0, "?": 0}
ISTOTA_KLUCE = ("narozeni", "krest", "snatek", "umrti", "otec", "matka")
ISTOTA_PREKLEPY = {"narodenie": "narozeni", "narodeni": "narozeni", "krst": "krest", "křest": "krest", "sobas": "snatek",
                   "sobáš": "snatek", "sňatek": "snatek", "umrtie": "umrti", "úmrtie": "umrti", "úmrtí": "umrti"}


def text_osoby(p):
    note = p.get("note", "")
    if not isinstance(note, str):
        note = json.dumps(note, ensure_ascii=False)
    return " ; ".join(p.get("f", [])) + " ; " + note


def rok(t):
    m = re.search(r"\b(1[4-9]\d\d|20[0-2]\d)\b", t)
    return int(m.group(1)) if m else None


def roky(p):
    """(narodenie, úmrtie, približné?) z faktov, inak z poľa y."""
    nar = umr = None
    for f in p.get("f", []):
        s = f.strip()
        if nar is None and (s.startswith("*") or s.lower().startswith(("pokřt", "pokrst"))):
            nar = rok(s)
        if umr is None and s.startswith("†"):
            umr = rok(s)
    y = (p.get("y") or "").strip()
    asi = "asi" in y or "?" in y
    m = re.match(r"^(?:asi\s*)?(\d{4})\s*[–-]\s*(?:asi\s*)?(\d{4})", y)
    if m:
        nar = nar or int(m.group(1))
        umr = umr or int(m.group(2))
    else:
        m = re.match(r"^\*\s*(?:asi\s*)?(\d{4})", y)
        if m:
            nar = nar or int(m.group(1))
        m = re.match(r"^†\s*(\d{4})", y)
        if m:
            umr = umr or int(m.group(1))
    return nar, umr, asi


def duplicitne_kluce(src):
    strom = ast.parse(src)
    for uzol in ast.walk(strom):
        if isinstance(uzol, ast.Assign) and any(getattr(t, "id", "") == "P" for t in uzol.targets) \
                and isinstance(uzol.value, ast.Dict):
            videne, dup = {}, []
            for k in uzol.value.keys:
                if isinstance(k, ast.Constant):
                    if k.value in videne:
                        dup.append((k.value, videne[k.value], k.lineno))
                    else:
                        videne[k.value] = k.lineno
            return dup
    return []


def main():
    vsetko = "--vsetko" in sys.argv
    src = open(os.path.join(DATA, "osoby.py"), encoding="utf-8-sig").read()
    err, warn, info = [], [], []
    for k, r1, r2 in duplicitne_kluce(src):
        err.append(f"osoba {k} je v data/osoby.py dvakrát (riadky {r1} a {r2}) – platí len druhá")
    ns = {}
    exec(src, ns)
    P = ns["P"]
    zp = os.path.join(DATA, "zaznamy.json")
    zaz = {z.get("klic"): z for z in (json.load(open(zp, encoding="utf-8-sig")) if os.path.exists(zp) else [])}

    # 2. rodič na nesprávnom mieste
    vzor = re.compile(r"(?:^|[.;:(]\s*|\s)(Otec|Matka|otec|matka)\s+(?!dítěte|dieťaťa|nevěsty|nevesty|ženicha|ženícha)"
                      r"([^();,.]{2,45}?)\s*\((\d+)\)")
    for k, p in sorted(P.items()):
        for m in vzor.finditer(text_osoby(p)):
            slovo, meno, c = m.group(1).lower(), m.group(2), int(m.group(3))
            if any(w in meno.lower() for w in ("nevlast", "kmotr", "podle", "z ", "rod", "podľa", "krstn")):
                continue
            if c not in P or c == k:
                continue
            if c // 2 == k:        # „otec X (c)“ = rodič osoby k
                rodic = c
            elif k // 2 == c:      # „Otec X (c)“ = osoba k je rodič osoby c
                rodic = k
            elif c == k ^ 1 or any(c >> n == k or k >> n == c for n in range(2, 30)):
                continue           # starý rodič / vnuk – v poriadku
            else:
                warn.append(f"osoba {k} ({p.get('n')}): text „{slovo} {meno.strip()} ({c})“, ale osoby {k} a {c} nie sú v strome"
                            " rodič a dieťa – je číslo správne?")
                continue
            if (slovo == "otec") != (rodic % 2 == 0):
                warn.append(f"osoba {k} ({p.get('n')}): „{slovo} … ({c})“, ale osoba {rodic} má "
                            f"{'nepárne' if rodic % 2 else 'párne'} číslo, teda je {'matka' if rodic % 2 else 'otec'}")

    # 3. veky a časové rozpory
    R = {k: roky(p) for k, p in P.items()}
    for k, (nar, umr, asi) in R.items():
        tol = 3 if asi else 1
        if nar and umr:
            if umr < nar:
                err.append(f"osoba {k} ({P[k].get('n')}): úmrtie {umr} pred narodením {nar}")
            elif umr - nar > 105:
                warn.append(f"osoba {k} ({P[k].get('n')}): vek pri úmrtí {umr - nar} r. – nepravdepodobné")
        if k < 2 or k // 2 not in P:
            continue
        dn = R[k // 2][0]
        if not (nar and dn):
            continue
        if k == 1:
            continue
        rozdiel = dn - nar
        if rozdiel < 14 - tol:
            warn.append(f"osoba {k} ({P[k].get('n')}): pri narodení dieťaťa {k // 2} ({dn}) mala len {rozdiel} r.")
        if k % 2 == 1 and rozdiel > 52 + tol:
            warn.append(f"osoba {k} ({P[k].get('n')}): matka by mala pri narodení dieťaťa {k // 2} {rozdiel} r.")
        if k % 2 == 0 and rozdiel > 75 + tol:
            warn.append(f"osoba {k} ({P[k].get('n')}): otec by mal pri narodení dieťaťa {k // 2} {rozdiel} r.")
        if umr and ((k % 2 == 0 and umr < dn - 1) or (k % 2 == 1 and umr < dn)) and umr + tol < dn:
            warn.append(f"osoba {k} ({P[k].get('n')}): zomrel(a) {umr}, ale dieťa {k // 2} sa narodilo {dn}")

    # 4. „sňatek nenalezen“, hoci zápis sobáša páru existuje (citujú ho obaja manželia, nie je to sobáš ich dieťaťa)
    # česky aj slovensky, aj s veľkým písmenom na začiatku vety („Sobáš nenájdený“, „sobáš sa nenašiel“, „nebol nájdený“)
    negacia = re.compile(r"(?:sňat|sobáš|svatb|svadb)[^.;]{0,50}?(?:NENALEZEN|nenalezen|nenájden|NENÁJDEN|nenašel|nenašiel"
                         r"|nenašl|neb[yo]l\w*\s+(?:nalezen|nájden))", re.I)
    for k, p in sorted(P.items()):
        if k < 2:
            continue
        partner = k ^ 1
        dieta = k // 2
        spolocne = [r for r in p.get("r", []) if r in zaz and zaz[r].get("druh") == "O"
                    and r in P.get(partner, {}).get("r", []) and r not in P.get(dieta, {}).get("r", [])]
        tt = text_osoby(p)
        nalez = [m for m in negacia.finditer(tt)
                 if not re.search(r"nevlast|vdov|druh[áý]|macech|otčím|1\. manžel|prvn"
                                  r"|druh(?:é|ou|ej|om)|macoch|otčim|prv(?:[ýáé]|ou|om|ej)",
                                  tt[max(0, m.start() - 120):m.end()], re.I)]
        if spolocne and nalez:
            warn.append(f"osoba {k} ({p.get('n')}): text tvrdí, že sobáš sa nenašiel, ale osoba aj manžel(ka) {partner} "
                        f"citujú zápis sobáša „{spolocne[0]}“ – je tvrdenie zastarané?")
        rod = [r for r in p.get("r", []) if r in zaz and zaz[r].get("druh") == "O"
               and r in P.get(2 * k, {}).get("r", []) and r in P.get(2 * k + 1, {}).get("r", [])]
        if rod and re.search(r"(?:sňat|sobáš|svatb|svadb)\w*\s+rodič[^.;]{0,50}?(?:NENALEZEN|nenalezen|nenájden|NENÁJDEN"
                             r"|nenašel|nenašiel|nenašl|neb[yo]l\w*\s+(?:nalezen|nájden))", text_osoby(p), re.I):
            warn.append(f"osoba {k} ({p.get('n')}): text tvrdí, že sobáš rodičov sa nenašiel, ale rodičia citujú „{rod[0]}“")

    # 5. istota spojení dieťa → rodič
    def sila_spojenia(rodic):
        dieta = P.get(rodic // 2, {})
        ist = dieta.get("istota") or {}
        hodnota = ist.get("otec" if rodic % 2 == 0 else "matka") or P[rodic].get("st", "unk")
        if hodnota == "fam" and rodic < 16:   # rodičia a starí rodičia podľa svedectva rodiny = spoľahlivé
            return "doc"
        return hodnota

    neiste = {}
    for k in sorted(P):
        if k == 1:
            continue
        cesta, slabe = k, []
        while cesta > 1 and cesta in P:
            if SILA.get(sila_spojenia(cesta), 0) < 4:
                slabe.append(cesta)
            cesta //= 2
        if P[k].get("st") == "doc" and slabe:
            neiste[k] = min(slabe)
    if neiste:
        prve = {}
        for k, s in neiste.items():
            prve.setdefault(s, []).append(k)
        n = len(neiste)
        info.append(("1 doložená (doc) osoba je od osoby 1 oddelená" if n == 1 else
                     f"{n} doložené (doc) osoby sú od osoby 1 oddelené" if n <= 4 else
                     f"{n} doložených (doc) osôb je od osoby 1 oddelených") + " aspoň jedným neistým spojením; "
                    f"najbližšie neisté spojenia: " + ", ".join(f"{s} ({P[s].get('n')}): {len(v)} os."
                                                              for s, v in sorted(prve.items(), key=lambda x: -len(x[1]))[:8]))
        if vsetko:
            for s, v in sorted(prve.items()):
                info.append(f"  za neistým spojením {s} ({P[s].get('n')}, {sila_spojenia(s)}): {sorted(v)}")
    for k, p in P.items():
        for kl, h in (p.get("istota") or {}).items():
            if kl not in ISTOTA_KLUCE:   # neznámy kľúč by uloha.py ticho ignorovala a doložený údaj hľadala znova
                rada = ISTOTA_PREKLEPY.get(str(kl).lower())
                err.append(f"osoba {k}: istota má neznámy kľúč „{kl}“" + (f" – myslíš „{rada}“?" if rada else "")
                           + f" Povolené: {', '.join(ISTOTA_KLUCE)}")
            if h not in SILA:
                err.append(f"osoba {k}: istota[{kl}] = '{h}' – povolené doc, prob, fam, mh, unk")

    for e in err:
        print("CHYBA:", e)
    for w in warn:
        print("upozornenie:", w)
    for i in info:
        print("istota:", i)
    print(f"kontrola_plus: {pocet(len(err), 'chyba', 'chyby', 'chýb')}, "
          f"{pocet(len(warn), 'upozornenie', 'upozornenia', 'upozornení')}")
    return 1 if err else 0


def pocet(n, jeden, dva, pat):
    """Číslo so slovenským tvarom podstatného mena: 1 / 2–4 / 0 a 5+ (pocet(3, "chyba", "chyby", "chýb"))."""
    return f"{n} {jeden if n == 1 else dva if 2 <= n <= 4 else pat}"


if __name__ == "__main__":
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:   # nápoveda namiesto behu (alebo pádu)
        sys.exit(__doc__.strip())
    import sys as _sys_utf8
    for _s in (_sys_utf8.stdout, _sys_utf8.stderr):   # UTF-8 výstup aj na Windows (konzola cp1252, -I ignoruje PYTHONUTF8)
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
