#!/usr/bin/env python3
"""Pridá alebo nahradí jednu položku v dátach projektu – formát súboru ostane rovnaký (odsadenie 1, znaky s diakritikou,
konce riadkov LF), takže zmena v histórii je len tá jedna položka.

Použitie (z koreňa projektu):
  zapis.py <súbor> <kľúč> <vstup.json> [--sloucit | --prepsat]
    súbor      zaznamy | svazky | prepisy | zvyrazneni | mista | dokumenty   (= data/<súbor>.json)
    kľúč       zaznamy: „klic“ zápisu; dokumenty: „img“; ostatné: kľúč v slovníku (id zväzku, kľúč zápisu, obec)
    vstup.json súbor s jedným objektom JSON (napíš ho nástrojom Write do pracovni/), „-“ = zo vstupu
    --sloucit  len zmení / doplní uvedené polia, ostatné polia položky nechá
    --prepsat  nahradí položku celú, aj keď nový vstup niektoré doterajšie polia nemá (tie sa stratia)
Nový kľúč sa pridá na koniec. Keď kľúč už existuje a vstup by zmenil hodnotu niektorého poľa alebo by mu pole chýbalo,
nástroj nič nezmení a vypíše rozdiely (staré → nové): iný zápis (dvaja menovci v jednom roku) potrebuje iný kľúč, oprava
toho istého --sloucit alebo --prepsat. Nový prepis a rámček (prepisy, zvyrazneni) prijme len pre kľúč, ktorý je
v zaznamy.json alebo dokumenty.json (preklep by nechal skutočný zápis bez prepisu). Python skripty ani `sed -i` na dáta nepoužívaj.

  zapis.py odkaz <osoba> <kľúč zápisu> [<kľúč> …]
    Pridá kľúč(e) do zoznamu `r` v data/osoby.py: osoba = Kekulého číslo (P), alebo časť mena bočného príbuzného
    (SIDE, musí sedieť na jediného; bez diakritiky, presná zhoda mena má prednosť; menovcov zacieliš tvarom
    „<k>:<meno>“ – k = číslo osoby, pri ktorej je – alebo „id:<id>“). Zvyšok súboru ostane doslova, kľúč musí byť v zaznamy.json.

  zapis.py ged <číslo osoby> <@I…@> [<uid>]
    Väzba osoby na pôvodný strom (GEDCOM z MyHeritage…): nastaví v data/osoby.py pole ged (a uid = _UID).
    Hromadne pre celý strom: ged_import.py <strom.ged> "Východisková osoba" --ged-id --zapsat.

Doplnky ck-pedigree:
  zapis.py <súbor> --davka <vstup.json> [--sloucit | --prepsat]
    Viac položiek naraz: pri zoznamoch (zaznamy, dokumenty, farnosti) zoznam objektov [ {…}, {…} ], pri slovníkoch
    (svazky, prepisy, zvyrazneni, mista) objekt { "kľúč": {…}, … }. Keď je chybná jediná položka, nezapíše nič.
  zapis.py farnosti <obec> <vstup.json>
    data/farnosti.json (zoznam): položka sa spozná podľa obce a obdobia (polia „obec“ a „obdobie“ vo vstupe) – rovnaká
    obec s iným obdobím je nová položka.
  zapis.py smaz <súbor> <kľúč> [--i-s-odkazy]
    Zmaže jednu položku (zvyšok súboru ostane doslova). Odmietne, keď na ňu ešte niečo odkazuje: zápis citovaný
    v osoby.py (r, HYPOTEZY) alebo v prípade (data/pripady/), zväzok použitý v zaznamy.json, v prípade alebo
    v evidencii čítaní (rozsahy.jsonl); --i-s-odkazy zmaže aj tak. Pri farnostiach kľúč „obec|obdobie“.
  zapis.py smaz zapis <kľúč zápisu> [--i-s-odkazy]
    Omylom založený zápis: zmaže ho naraz zo zaznamy, prepisy a zvyrazneni (výrezy vyrezy/ a zdroje/ zmaž ručne).
  zapis.py dennik-oprava <číslo riadku denníka> <starý text> <nový text>
    Oprava v jednom riadku data/research_log.md (riadok „| <číslo> | …“): starý text musí byť v riadku práve raz,
    nový nesmie obsahovať „|“ (rozbil by tabuľku). Zvyšok súboru ostane doslova.
"""
import ast, json, os, re, sys, unicodedata
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdin, "reconfigure"):   # vstup „-“ (roura, heredoc) je UTF-8; na Windows by se jinak četl v cp1250
    sys.stdin.reconfigure(encoding="utf-8-sig")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEZNAMY = {"zaznamy": "klic", "dokumenty": "img", "farnosti": "obec"}   # soubory se seznamem: pole, podle kterého se položka pozná
SEZNAM_DALSI = {"farnosti": "obdobie"}   # druhé pole klíče (stejná obec v jiném období je jiná položka)
SLOVNIKY = {"svazky", "prepisy", "zvyrazneni", "mista"}
WS = re.compile(r"\s*")


def polozky(text):
    """Položky najvyššej úrovne: [(kľúč alebo None, začiatok hodnoty, koniec hodnoty)] – pozície v pôvodnom texte."""
    dec, i = json.JSONDecoder(), WS.match(text).end()
    otevreni, i, out = text[i], i + 1, []
    while True:
        i = WS.match(text, i).end()
        if text[i] in "]}":
            return out
        klic = None
        if otevreni == "{":
            klic, i = dec.raw_decode(text, i)
            i = WS.match(text, WS.match(text, i).end() + 1).end()   # za dvojtečku
        _, j = dec.raw_decode(text, i)
        out.append((klic, i, j))
        i = WS.match(text, j).end()
        if text[i] == ",":
            i += 1


def jako(text, s, e, v):
    """Hodnota v JSON v rovnakom štýle ako text[s:e] (na jednom riadku, alebo odsadená po jednej medzere)."""
    if "\n" not in text[s:e]:
        return json.dumps(v, ensure_ascii=False)
    odsazeni = text[text.rfind("\n", 0, s) + 1:s]
    odsazeni = odsazeni[:len(odsazeni) - len(odsazeni.lstrip())]
    return json.dumps(v, ensure_ascii=False, indent=1).replace("\n", "\n" + odsazeni)


def bajty_pozice(src):
    """(riadok, stĺpec v bajtoch UTF-8) z ast → pozícia v bajtoch celého súboru."""
    starts, n = [0], 0
    for radek in src.split(b"\n"):
        n += len(radek) + 1
        starts.append(n)
    return lambda line, col: starts[line - 1] + col


def nacti_osoby(src):
    ns = {}
    exec(compile(src, "data/osoby.py", "exec"), ns)
    return ns


def odkaz(osoba, klice):
    path = os.path.join(ROOT, "data", "osoby.py")
    src = open(path, "rb").read()
    try:
        strom = ast.parse(src)
        pred = nacti_osoby(src)
    except Exception as e:
        sys.exit(f"data/osoby.py sa nedá načítať ({e}) – najprv ho oprav (git diff ukáže poslednú zmenu).")
    try:
        zaznamy = {z.get("klic") for z in json.load(open(os.path.join(ROOT, "data", "zaznamy.json"), encoding="utf-8-sig"))}
    except (OSError, ValueError) as e:
        sys.exit(f"data/zaznamy.json sa nedá prečítať ({e}).")
    chybi = [k for k in klice if k not in zaznamy]
    if chybi:
        sys.exit(f"Zápis {', '.join(chybi)} v data/zaznamy.json nie je – najprv ho zapíš (zapis.py zaznamy …).")

    def hodnota(jmeno):   # P = {…} / SIDE = […] na nejvyšší úrovni
        for uzel in strom.body:
            if isinstance(uzel, ast.Assign) and any(isinstance(t, ast.Name) and t.id == jmeno for t in uzel.targets):
                return uzel.value
        return None

    if re.fullmatch(r"\d+", osoba):
        P, k = hodnota("P"), int(osoba)
        volani = None
        if isinstance(P, ast.Dict):
            volani = next((v for kl, v in zip(P.keys, P.values) if isinstance(kl, ast.Constant) and kl.value == k), None)
        if volani is None:
            sys.exit(f"Osoba {k} v P (data/osoby.py) nie je.")
        popis, stare = f"osoba {k} ({pred['P'][k].get('n')})", pred["P"][k]
    else:
        side = hodnota("SIDE")
        # tvar „id:s_marta“ (pole id) alebo „12:Václav Novák“ (k = číslo osoby, pri ktorej je bočný príbuzný)
        m = re.fullmatch(r"\s*(?:id\s*:\s*(\S+)|(\d+)\s*:\s*(.+?))\s*", osoba)
        hl_id, hl_k, hladane = (m.group(1), m.group(2), m.group(3) or "") if m else (None, None, osoba)
        def bez_diak(s):
            return "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c)).lower().strip()
        def kw(v, nazov):
            return next((x.value.value for x in getattr(v, "keywords", []) if x.arg == nazov and isinstance(x.value, ast.Constant)), None)
        kandidati = []
        for i, v in enumerate(side.elts if isinstance(side, ast.List) else []):
            n = kw(v, "n") or ""
            if hl_id is not None:
                if kw(v, "id") == hl_id:
                    kandidati.append((i, v, n))
            elif (hl_k is None or str(kw(v, "k")) == hl_k) and bez_diak(hladane) in bez_diak(n):
                kandidati.append((i, v, n))
        if len(kandidati) > 1 and hl_id is None:   # presná zhoda (aj bez zátvorky s rokmi) má prednosť
            presne = [c for c in kandidati if bez_diak(c[2]) == bez_diak(hladane)]
            if len(presne) == 1:
                kandidati = presne
        if len(kandidati) != 1:
            def popis_k(v, n):
                return f"{n} [k={kw(v, 'k')}" + (f", id={kw(v, 'id')}" if kw(v, "id") else "") + "]"
            sys.exit(f"Bočný príbuzný „{osoba}“ " + ("v SIDE nie je." if not kandidati else
                     "je viackrát: " + "; ".join(popis_k(v, n) for _, v, n in kandidati)
                     + " – napíš dlhšiu časť mena, alebo zacieľ tvarom „<k>:<meno>“ či „id:<id>“."))
        i, volani, n = kandidati[0]
        popis, stare = f"bočný príbuzný {n}", pred["SIDE"][i]
    jako_dict = isinstance(volani, ast.Call) and getattr(volani.func, "id", "") == "dict" and not volani.args
    if not (jako_dict or isinstance(volani, ast.Dict)):
        sys.exit(f"{popis}: čakal som dict(…) alebo {{…}} – uprav ručne.")

    nove = [k for k in klice if k not in (stare.get("r") or [])]
    if not nove:
        print(f"{popis}: zápis už má, nič nemením.")
        return
    pos = bajty_pozice(src)
    if jako_dict:
        r = next((kw.value for kw in volani.keywords if kw.arg == "r"), None)
    else:
        r = next((v for kl, v in zip(volani.keys, volani.values) if isinstance(kl, ast.Constant) and kl.value == "r"), None)
    # styl uvozovek podle souboru: první řetězec v položce (v ukázce a z importu bývají apostrofy)
    prvni = next((n for n in ast.walk(volani) if isinstance(n, ast.Constant) and isinstance(n.value, str)), None)
    apostrof = prvni is not None and src[pos(prvni.lineno, prvni.col_offset):][:1] == b"'"
    retez = lambda k: (repr(k) if apostrof else json.dumps(k, ensure_ascii=False))
    vlozit = ", ".join(retez(k) for k in nove).encode("utf-8")
    if r is not None:
        if not isinstance(r, ast.List):
            sys.exit(f"{popis}: r nie je zoznam [ … ] – uprav ručne.")
        konec = pos(r.end_lineno, r.end_col_offset) - 1          # pozice „]“
        pred_z = src[:konec].rstrip()
        oddel = b"" if not r.elts else (b" " if pred_z.endswith(b",") else b", ")
    else:
        konec = pos(volani.end_lineno, volani.end_col_offset) - 1   # pozice „)“ nebo „}“
        pred_z = src[:konec].rstrip()
        klic_r = b"r=[" if jako_dict else (retez("r") + ": [").encode()
        oddel = (b" " if pred_z.endswith(b",") else b", ") + klic_r
        vlozit += b"]"
    if r is not None and not r.elts:   # r=[] → r=["klíč"]
        novy = src[:konec] + vlozit + src[konec:]
    else:   # za poslední prvek / argument; mezery a konec řádku před „]“ či „)“ zůstanou
        novy = pred_z + oddel + vlozit + src[len(pred_z):]

    # pojistka: soubor jde načíst, u osoby přibyly jen ty klíče a nic jiného se nezměnilo
    try:
        po = nacti_osoby(novy)
    except Exception as e:
        sys.exit(f"Úprava by rozbila data/osoby.py ({e}) – nič som nezapísal, uprav ručne.")
    ocekavane = dict(pred)
    if popis.startswith("osoba"):
        ocekavane["P"] = {**pred["P"], k: {**stare, "r": (stare.get("r") or []) + nove}}
    else:
        ocekavane["SIDE"] = [*pred["SIDE"][:i], {**stare, "r": (stare.get("r") or []) + nove}, *pred["SIDE"][i + 1:]]
    for jmeno in ("P", "SIDE", "LINES", "ISSUES", "HYPOTEZY", "SAME"):
        if po.get(jmeno) != ocekavane.get(jmeno):
            sys.exit(f"Úprava by zmenila aj {jmeno} – nič som nezapísal, uprav ručne.")

    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(novy)
    os.replace(tmp, path)
    print(f"data/osoby.py: {popis} – pridaný zápis {', '.join(nove)}")


def nastav(k, pole):
    """Nastaví pri osobe k v P (data/osoby.py) textové polia (napr. ged, uid): existujúcu hodnotu nahradí, chýbajúce
    pole pridá na koniec dict(…). Zvyšok súboru ostane doslova; poistka ako pri odkaz()."""
    path = os.path.join(ROOT, "data", "osoby.py")
    src = open(path, "rb").read()
    try:
        pred = nacti_osoby(src)
    except Exception as e:
        sys.exit(f"data/osoby.py sa nedá načítať ({e}) – najprv ho oprav (git diff ukáže poslednú zmenu).")
    if k not in pred.get("P", {}):
        sys.exit(f"Osoba {k} v P (data/osoby.py) nie je.")
    stare = pred["P"][k]
    zmeny = {kl: v for kl, v in pole.items() if stare.get(kl) != v}
    if not zmeny:
        print(f"data/osoby.py: osoba {k} ({stare.get('n')}) – už má {', '.join(f'{a}={b}' for a, b in pole.items())}")
        return
    novy = src
    for kl, v in zmeny.items():
        strom = ast.parse(novy)
        P = next((u.value for u in strom.body if isinstance(u, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "P" for t in u.targets)), None)
        volani = next((v2 for kk, v2 in zip(P.keys, P.values) if isinstance(kk, ast.Constant) and kk.value == k), None) \
            if isinstance(P, ast.Dict) else None
        jako_dict = isinstance(volani, ast.Call) and getattr(volani.func, "id", "") == "dict" and not volani.args
        if not (jako_dict or isinstance(volani, ast.Dict)):
            sys.exit(f"osoba {k}: čakal som dict(…) alebo {{…}} – uprav ručne.")
        pos = bajty_pozice(novy)
        prvni = next((n for n in ast.walk(volani) if isinstance(n, ast.Constant) and isinstance(n.value, str)), None)
        apostrof = prvni is not None and novy[pos(prvni.lineno, prvni.col_offset):][:1] == b"'"
        retez = lambda s: (repr(s) if apostrof else json.dumps(s, ensure_ascii=False)).encode("utf-8")
        if jako_dict:
            uzel = next((kw.value for kw in volani.keywords if kw.arg == kl), None)
        else:
            uzel = next((v2 for kk, v2 in zip(volani.keys, volani.values)
                         if isinstance(kk, ast.Constant) and kk.value == kl), None)
        if uzel is not None:   # nahradit hodnotu
            a, b = pos(uzel.lineno, uzel.col_offset), pos(uzel.end_lineno, uzel.end_col_offset)
            novy = novy[:a] + retez(v) + novy[b:]
        else:                  # přidat za poslední argument / položku
            konec = pos(volani.end_lineno, volani.end_col_offset) - 1   # „)“ nebo „}“
            pred_z = novy[:konec].rstrip()
            oddel = b" " if pred_z.endswith(b",") else b", "
            klic = (kl + "=").encode() if jako_dict else retez(kl) + b": "
            novy = pred_z + oddel + klic + retez(v) + novy[len(pred_z):]
    try:
        po = nacti_osoby(novy)
    except Exception as e:
        sys.exit(f"Úprava by rozbila data/osoby.py ({e}) – nič som nezapísal, uprav ručne.")
    ocekavane = dict(pred)
    ocekavane["P"] = {**pred["P"], k: {**stare, **zmeny}}
    for jmeno in ("P", "SIDE", "LINES", "ISSUES", "HYPOTEZY", "SAME"):
        if po.get(jmeno) != ocekavane.get(jmeno):
            sys.exit(f"Úprava by zmenila aj {jmeno} – nič som nezapísal, uprav ručne.")
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(novy)
    os.replace(tmp, path)
    print(f"data/osoby.py: osoba {k} ({stare.get('n')}) – " + ", ".join(f"{a}={b}" for a, b in zmeny.items()))


def zacatky(text):
    """Začiatky položiek najvyššej úrovne (pri slovníku začiatok kľúča) – na mazanie bez preformátovania súboru."""
    dec, i = json.JSONDecoder(), WS.match(text).end()
    otevreni, i, out = text[i], i + 1, []
    while True:
        i = WS.match(text, i).end()
        if text[i] in "]}":
            return out
        out.append(i)
        if otevreni == "{":
            _, i = dec.raw_decode(text, i)
            i = WS.match(text, WS.match(text, i).end() + 1).end()
        _, j = dec.raw_decode(text, i)
        i = WS.match(text, j).end()
        if text[i] == ",":
            i += 1


def nacti(nazev):
    path = os.path.join(ROOT, "data", nazev + ".json")
    seznam = nazev in SEZNAMY
    text = open(path, encoding="utf-8-sig").read() if os.path.exists(path) else ""
    try:
        data = json.loads(text) if text.strip() else ([] if seznam else {})
        if not isinstance(data, list if seznam else dict):
            raise ValueError("čakal som " + ("zoznam [ … ]" if seznam else "slovník { … }"))
    except ValueError as e:
        raise ValueError(f"data/{nazev}.json sa nedá prečítať ({e}) – najprv ho oprav (git diff ukáže poslednú zmenu).")
    return path, text


def uloz(path, text):
    json.loads(text)   # pojistka: výsledek musí být platný JSON
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)   # celý soubor naráz – při chybě nezůstane rozepsaný


def najdi(nazev, data, poz, klic, obj=None):
    """Poradie položky s kľúčom (pri farnostiach obec + obdobie zo vstupu alebo z kľúča „obec|obdobie“), inak None."""
    if nazev in SEZNAMY:
        pole, dalsi = SEZNAMY[nazev], SEZNAM_DALSI.get(nazev)
        hodnota2 = None
        if dalsi:
            if obj is not None:
                hodnota2 = obj.get(dalsi)
            elif "|" in klic:
                klic, hodnota2 = klic.split("|", 1)
        zhody = [n for n, x in enumerate(data)
                 if isinstance(x, dict) and x.get(pole) == klic and (not dalsi or hodnota2 is None or x.get(dalsi) == hodnota2)]
        if len(zhody) > 1 and dalsi and hodnota2 is None:   # dve obdobia jednej obce – bez obdobia nevieme, ktoré
            raise ValueError(f"„{klic}“ je v data/{nazev}.json viackrát ({dalsi}: "
                             + ", ".join(f"„{data[n].get(dalsi)}“" for n in zhody)
                             + f") – zadaj aj {dalsi}: vo vstupe pole „{dalsi}“, pri mazaní kľúč „{klic}|<{dalsi}>“.")
        return zhody[0] if zhody else None
    return next((n for n, (k, _, _) in enumerate(poz) if k == klic), None)


def ukazka(v, n=70):
    """Hodnota poľa skrátená do hlásenia."""
    t = json.dumps(v, ensure_ascii=False)
    return t if len(t) <= n else t[:n] + "…"


def zapis_text(nazev, text, klic, obj, sloucit, prepsat):
    """Nový text súboru s jednou pridanou / nahradenou položkou → (text, „pridané“ | „zmenené“ | „bez zmeny“). Chyba = ValueError."""
    if not isinstance(obj, dict):
        raise ValueError("Vstup musí byť jeden objekt JSON ({…}).")
    seznam = nazev in SEZNAMY
    if seznam and obj.setdefault(SEZNAMY[nazev], klic) != klic:
        raise ValueError(f"Kľúč „{klic}“ nesedí s „{SEZNAMY[nazev]}“ vo vstupe („{obj[SEZNAMY[nazev]]}“).")
    data = json.loads(text) if text.strip() else ([] if seznam else {})
    poz = polozky(text) if data else []
    idx = najdi(nazev, data, poz, klic, obj)
    stare = None if idx is None else (data[idx] if seznam else data[klic])
    nove = {**stare, **obj} if sloucit and isinstance(stare, dict) else obj
    if idx is not None and nove == stare:
        return text, "bez zmeny"
    if idx is not None and not sloucit and not prepsat:   # ten istý kľúč, iný obsah: oprava, alebo iný zápis?
        if isinstance(stare, dict):
            rozdiely = [f"{p}: {ukazka(stare[p])} → {ukazka(nove[p])}" for p in stare if p in nove and nove[p] != stare[p]]
        else:
            rozdiely = [f"{ukazka(stare)} → {ukazka(nove)}"]
        chyba = [p for p in stare if p not in nove] if isinstance(stare, dict) else []
        if rozdiely:
            raise ValueError(f"data/{nazev}.json: „{klic}“ už existuje s iným obsahom – nič som nezmenil.\n  "
                             + "\n  ".join(rozdiely)
                             + (f"\n  v náhrade chýba: {', '.join(chyba)}" if chyba else "")
                             + "\nJe to iný zápis (menovec, iná udalosť)? Daj mu iný kľúč. Oprava toho istého: --sloucit "
                             "(len uvedené polia), alebo --prepsat (celá položka).")
    ztracena = sorted(set(stare) - set(nove)) if isinstance(stare, dict) and not prepsat else []
    if ztracena:   # tiché přepsání by smazalo pole (např. podrobný seznam obcí svazku)
        raise ValueError(f"data/{nazev}.json: „{klic}“ už existuje a náhrada nemá pole {', '.join(ztracena)} – nič som "
                         "nezmenil. Doplniť / zmeniť len uvedené polia: --sloucit; nahradiť celé (polia sa stratia): --prepsat.")
    if not poz:   # prázdný nebo nový soubor
        text = json.dumps([nove] if seznam else {klic: nove}, ensure_ascii=False, indent=1) + "\n"
    elif idx is not None:   # nahradit jen text té jedné položky, zbytek souboru zůstane doslova
        _, s, e = poz[idx]
        text = text[:s] + jako(text, s, e, nove) + text[e:]
    else:   # přidat za poslední položku ve stejném stylu
        _, s, e = poz[-1]
        radek = text[text.rfind("\n", 0, s) + 1:s]
        odsazeni = radek[:len(radek) - len(radek.lstrip())]
        text = (text[:e] + ",\n" + odsazeni + ("" if seznam else json.dumps(klic, ensure_ascii=False) + ": ")
                + jako(text, s, e, nove) + text[e:])
    json.loads(text)
    return text, ("pridané" if idx is None else "zmenené")


def smaz_text(nazev, text, klic):
    """Text súboru bez jednej položky; None, keď tam nie je."""
    data = json.loads(text) if text.strip() else []
    if not data:
        return None
    poz, zac = polozky(text), zacatky(text)
    idx = najdi(nazev, data, poz, klic)
    if idx is None:
        return None
    if len(poz) == 1:   # jediná položka → prázdný seznam / slovník
        return text[:zac[0]].rstrip() + text[poz[0][2]:].lstrip()
    if idx < len(poz) - 1:   # od začátku položky po začátek další (s čárkou a odsazením)
        return text[:zac[idx]] + text[zac[idx + 1]:]
    return text[:poz[idx - 1][2]] + text[poz[idx][2]:]   # poslední: od konce předchozí (i s čárkou)


def v_objekte(o, pole, klic):
    """Je niekde v objekte (v ľubovoľnej hĺbke) pole s touto hodnotou?"""
    if isinstance(o, dict):
        return o.get(pole) == klic or any(v_objekte(v, pole, klic) for v in o.values())
    return isinstance(o, list) and any(v_objekte(v, pole, klic) for v in o)


def odkazy_z_pripadov(pole, klic):
    adr, out = os.path.join(ROOT, "data", "pripady"), []
    for f in sorted(os.listdir(adr)) if os.path.isdir(adr) else []:
        if f.endswith(".json"):
            try:
                with open(os.path.join(adr, f), encoding="utf-8-sig") as h:
                    je = v_objekte(json.load(h), pole, klic)
            except (OSError, ValueError):
                out.append(f"prípad {f[:-5]} (súbor sa nedá prečítať, neviem overiť)")
                continue
            if je:
                out.append(f"prípad {f[:-5]}")
    return out


def odkazy_z_evidencie(svazek):
    p = os.path.join(ROOT, "data", "rozsahy.jsonl")
    n = 0
    for r in open(p, encoding="utf-8-sig") if os.path.exists(p) else []:
        try:
            z = json.loads(r) if r.strip() else {}
        except ValueError:
            continue   # chybný riadok hlási rozsah.py
        n += isinstance(z, dict) and z.get("svazok") == svazek
    return [f"evidencia čítaní rozsahy.jsonl ({n}×)"] if n else []


def odkazy_na(nazev, klic):
    """Kto ešte odkazuje na položku (aby zmazanie nerozbilo dáta)."""
    out = []
    if nazev in ("zaznamy", "prepisy", "zvyrazneni"):
        src = open(os.path.join(ROOT, "data", "osoby.py"), encoding="utf-8-sig").read() \
            if os.path.exists(os.path.join(ROOT, "data", "osoby.py")) else ""
        if src:
            ns = nacti_osoby(src)
            for k, p in ns.get("P", {}).items():
                if klic in (p.get("r") or []):
                    out.append(f"osoba {k}")
            for s in ns.get("SIDE", []):
                if klic in (s.get("r") or []):
                    out.append(f"bočný príbuzný {s.get('n', '?')}")
            for h in ns.get("HYPOTEZY", []):
                if isinstance(h, dict) and klic in (h.get("zaznamy") or []):
                    out.append(f"hypotéza {h.get('nadpis', '?')}")
        out += odkazy_z_pripadov("zapis", klic)
    if nazev == "svazky":
        zp = os.path.join(ROOT, "data", "zaznamy.json")
        if os.path.exists(zp):
            out += [f"zápis {z.get('klic')}" for z in json.load(open(zp, encoding="utf-8-sig")) if z.get("svazek") == klic]
        out += odkazy_z_pripadov("svazek", klic) + odkazy_z_evidencie(klic)
    return out


def smaz(nazev, klic, i_s_odkazy):
    soubory = ["zaznamy", "prepisy", "zvyrazneni"] if nazev == "zapis" else [nazev]
    if not set(soubory) <= {*SEZNAMY, *SLOVNIKY}:
        sys.exit(__doc__)
    odk = [] if i_s_odkazy else odkazy_na(soubory[0], klic)
    if odk:
        sys.exit(f"„{klic}“ ešte používa: {', '.join(odk[:8])}{' …' if len(odk) > 8 else ''} – nič som nezmazal. "
                 "Najprv oprav odkazy (alebo --i-s-odkazy, keď je to zámer).")
    hotovo = []
    for nz in soubory:
        try:
            path, text = nacti(nz)
        except ValueError as e:
            sys.exit(str(e))
        novy = smaz_text(nz, text, klic)
        if novy is not None:
            uloz(path, novy)
            hotovo.append(nz)
    if not hotovo:
        sys.exit(f"„{klic}“ som v data/{', data/'.join(s + '.json' for s in soubory)} nenašiel – nič som nezmazal.")
    print(f"zmazané „{klic}“ z: {', '.join('data/' + s + '.json' for s in hotovo)}")
    if nazev == "zapis":
        obrazky = [d + "/" + klic + ".jpg" for d in ("vyrezy", "zdroje") if os.path.exists(os.path.join(ROOT, d, klic + ".jpg"))]
        if obrazky:
            print("obrázky ostali (zmaž ich ručne, ak sú zbytočné):", ", ".join(obrazky))


def over_kluc_zapisu(nazev, text, klic):
    """Nový prepis alebo rámček len pre existujúci zápis (alebo obrázok z dokumenty.json); inak ValueError."""
    if nazev not in ("prepisy", "zvyrazneni") or klic in (json.loads(text) if text.strip() else {}):
        return
    for subor, pole in (("zaznamy", "klic"), ("dokumenty", "img")):
        _, t = nacti(subor)
        if any(isinstance(z, dict) and z.get(pole) == klic for z in (json.loads(t) if t.strip() else [])):
            return
    raise ValueError(f"data/{nazev}.json: kľúč „{klic}“ nie je v data/zaznamy.json ani v dokumenty.json – preklep? "
                     "Najprv založ zápis (zapis.py zaznamy …). Nič som nezmenil.")


def dennik_oprava(cislo, stary, novy):
    path = os.path.join(ROOT, "data", "research_log.md")
    if "|" in novy.replace("\\|", ""):
        sys.exit("Nový text obsahuje „|“ – rozbil by tabuľku denníka (píš „/“ alebo „\\|“). Nič som nezmenil.")
    radky = open(path, encoding="utf-8").read().split("\n")
    kde = [n for n, r in enumerate(radky) if re.match(r"^\|\s*" + re.escape(cislo) + r"\s*\|", r)]
    if len(kde) != 1:
        sys.exit(f"Riadok denníka „| {cislo} |“ som našiel {len(kde)}× – nič som nezmenil.")
    r = radky[kde[0]]
    if r.count(stary) != 1:
        sys.exit(f"Starý text je v riadku {cislo} {r.count(stary)}× (musí práve raz) – nič som nezmenil.")
    radky[kde[0]] = r.replace(stary, novy)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(radky))
    os.replace(tmp, path)
    print(f"data/research_log.md: riadok {cislo} opravený")


def main():
    if sys.argv[1:2] == ["ged"]:
        if len(sys.argv) not in (4, 5) or not re.fullmatch(r"\d+", sys.argv[2]) \
                or not re.fullmatch(r"@[^@\s]+@", sys.argv[3]):
            sys.exit("Použitie: zapis.py ged <číslo osoby> <@I…@> [<uid>]  (ID osoby z pôvodného GEDCOM, napr. @I500001@)")
        return nastav(int(sys.argv[2]), {"ged": sys.argv[3], **({"uid": sys.argv[4]} if len(sys.argv) == 5 else {})})
    if sys.argv[1:2] == ["odkaz"]:
        if len(sys.argv) < 4:
            sys.exit(__doc__)
        return odkaz(sys.argv[2], sys.argv[3:])
    if sys.argv[1:2] == ["smaz"]:
        args = [a for a in sys.argv[2:] if a != "--i-s-odkazy"]
        if len(args) != 2:
            sys.exit(__doc__)
        return smaz(args[0], args[1], "--i-s-odkazy" in sys.argv)
    if sys.argv[1:2] == ["dennik-oprava"]:
        if len(sys.argv) != 5:
            sys.exit(__doc__)
        return dennik_oprava(sys.argv[2], sys.argv[3], sys.argv[4])
    args = [a for a in sys.argv[1:] if a not in ("--sloucit", "--prepsat")]
    sloucit, prepsat = "--sloucit" in sys.argv, "--prepsat" in sys.argv
    if sloucit and prepsat:
        sys.exit("--sloucit a --prepsat sa nedajú spolu – vyber jedno.")
    davka = len(args) == 3 and args[1] == "--davka"
    if len(args) != 3 or args[0] not in {*SEZNAMY, *SLOVNIKY}:
        sys.exit(__doc__)
    nazev, klic, vstup = args[0], (None if davka else args[1]), args[2]
    try:
        obj = json.load(sys.stdin if vstup == "-" else open(vstup, encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        sys.exit(f"Vstup {vstup} nie je platný JSON: {e}")
    try:
        path, text = nacti(nazev)
        if not davka:
            over_kluc_zapisu(nazev, text, klic)
            text, akce = zapis_text(nazev, text, klic, obj, sloucit, prepsat)
            hlasky = [f"data/{nazev}.json: {akce} „{klic}“"]
        else:   # celá dávka v paměti; zapíše se, jen když projdou všechny položky
            if nazev in SEZNAMY:
                if not isinstance(obj, list):
                    raise ValueError(f"Dávka pre {nazev} musí byť zoznam objektov [ {{…}}, … ].")
                polozky_davky = [(o.get(SEZNAMY[nazev]) if isinstance(o, dict) else None, o) for o in obj]
            else:
                if not isinstance(obj, dict):
                    raise ValueError(f"Dávka pre {nazev} musí byť objekt {{ \"kľúč\": {{…}}, … }}.")
                polozky_davky = list(obj.items())
            hlasky = []
            for n, (k, o) in enumerate(polozky_davky, 1):
                if not k:
                    raise ValueError(f"Položka {n} dávky nemá kľúč („{SEZNAMY.get(nazev, 'kľúč')}“).")
                try:
                    over_kluc_zapisu(nazev, text, k)
                    text, akce = zapis_text(nazev, text, k, o, sloucit, prepsat)
                except ValueError as e:
                    raise ValueError(f"Položka {n} („{k}“): {e} Nič som nezapísal.")
                hlasky.append(f"data/{nazev}.json: {akce} „{k}“")
    except ValueError as e:
        sys.exit(str(e))
    uloz(path, text)
    print("\n".join(hlasky))


if __name__ == "__main__":
    main()
