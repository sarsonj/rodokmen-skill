"""Testy tools/ged_export.py (export rodokmenu do GEDCOM 5.5.1).

Z kořene repozitáře:
  python3 -I tests/gedcom/test_ged_export.py
  (Windows: python -I -X utf8 tests/gedcom/test_ged_export.py)
Založí dočasné projekty přes novy_projekt.py (ukázka a malý umělý strom), spustí v nich export a výsledek načte
zpět přes ged_import.read(). Nic nestahuje.
"""
import importlib.util, json, os, re, shutil, subprocess, sys, tempfile, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.join(REPO, "skills", "rodokmen", "tools")


def module(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


gi = module("ged_import")
ge = module("ged_export")
vysledky = []


def ok(nazev, podminka, detail=""):
    vysledky.append(bool(podminka))
    print(("OK   " if podminka else "CHYBA"), nazev, "" if podminka else detail)


def projekt(ukazka):
    d = os.path.join(tempfile.mkdtemp(prefix="gedcom_"), "projekt")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "novy_projekt.py"), d]
                       + (["--ukazka"] if ukazka else []), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return d


def spust(d, *args):
    return subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "ged_export.py"), *args],
                          capture_output=True, text=True, encoding="utf-8", cwd=d)


def export(d, *args):
    r = spust(d, *args)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_vystup():
    """Kam se export zapíše: výchozí název podle kořene, nepřepisuje, ne do web/, přípona, upozornění na cloud."""
    d = projekt(True)
    prac = os.path.join(d, "pracovni")
    export(d)
    zip1 = os.path.join(prac, "rodokmen.zip")
    cas = os.path.getmtime(zip1)
    r = spust(d)
    ok("existující soubor se bez --prepsat nepřepíše", r.returncode != 0 and "--prepsat" in r.stderr
       and os.path.getmtime(zip1) == cas, r.stderr)
    ok("--prepsat přepíše", spust(d, "--prepsat").returncode == 0)
    export(d, "--koren", "3")
    ok("--koren: výchozí název s číslem kořene", os.path.isfile(os.path.join(prac, "rodokmen_koren3.zip")))
    r = spust(d, "--vystup", os.path.join(d, "web", "public", "strom.zip"))
    ok("výstup do web/ odmítnut", r.returncode != 0 and "web/" in r.stderr
       and not os.path.exists(os.path.join(d, "web", "public", "strom.zip")), r.stderr)
    r = spust(d, "--vystup", os.path.join(prac, "x.ged"))
    ok("ZIP do .ged odmítnut", r.returncode != 0 and ".zip" in r.stderr, r.stderr)
    r = spust(d, "--bez-obrazku", "--vystup", os.path.join(prac, "x.zip"))
    ok(".ged do .zip odmítnut", r.returncode != 0 and ".ged" in r.stderr, r.stderr)
    # --slozka: rozbalený export (rodokmen.ged + media/) pro Family Tree Builder a Gramps
    out = export(d, "--slozka")
    sl = os.path.join(prac, "rodokmen")
    surovy = open(os.path.join(sl, "rodokmen.ged"), "rb").read()
    # FTB bez BOM špatně přečte cestu s diakritikou – ve složce UTF-8 s BOM a CRLF (jako export MyHeritage)
    ok("--slozka: UTF-8 s BOM a konci řádků CRLF",
       surovy.startswith(b"\xef\xbb\xbf0 HEAD\r\n") and b"\n" not in surovy.replace(b"\r\n", b""))
    ged = surovy.decode("utf-8-sig").replace("\r\n", "\n")
    soubory = re.findall(r"^\d+ FILE (.+)$", ged, re.M)
    ok("--slozka: rodokmen.ged a media/ vedle sebe", soubory and all(os.path.isfile(os.path.join(sl, f)) for f in soubory))
    # Family Tree Builder relativní cesty nenačte („Failed to Load Image“) – ve složce absolutní cesty do media/
    ok("--slozka: FILE je absolutní cesta do media/ této složky",
       all(os.path.isabs(f) and os.path.normcase(f).startswith(os.path.normcase(os.path.join(sl, "media") + os.sep))
           for f in soubory), soubory[:3])
    # FTB obrázky z citací zahodí – ve složce jsou výřezy zápisů i přímo u osoby (1 OBJE), každý u osoby jednou
    klice = {z["klic"] for z in json.load(open(os.path.join(d, "data", "zaznamy.json"), encoding="utf-8"))}

    def vyrezy_u_osob(text):
        u_osob = {}
        for blok in re.split(r"(?m)^(?=0 )", text):
            m = re.match(r"0 (@I\d+@) INDI", blok)
            if m:
                fs = [os.path.splitext(os.path.basename(f.replace("\\", "/")))[0]
                      for f in re.findall(r"(?m)^1 OBJE\n2 FILE (.+)$", blok)]
                u_osob[m[1]] = [f for f in fs if f in klice]
        return u_osob
    slozka_vyrezy = vyrezy_u_osob(ged)
    ok("--slozka: výřezy zápisů i přímo u osob", sum(map(len, slozka_vyrezy.values())) > 0)
    ok("--slozka: výřez u osoby nejvýš jednou", all(len(v) == len(set(v)) for v in slozka_vyrezy.values()),
       {k: v for k, v in slozka_vyrezy.items() if len(v) != len(set(v))})
    zip_ged = zipfile.ZipFile(os.path.join(prac, "rodokmen.zip")).read("rodokmen.ged").decode("utf-8")
    ok("ZIP: výřezy zápisů jen v citacích, ne u osob", sum(map(len, vyrezy_u_osob(zip_ged).values())) == 0)

    # FTB dá obrázek ke zdroji (ne k citaci) – ve složce je zdroj = jeden zápis s jeho výřezem
    def zdroje(text):
        return [b for b in re.split(r"(?m)^(?=0 )", text) if re.match(r"0 @S\d+@ SOUR", b)]
    zs = zdroje(ged)
    obr = [re.findall(r"(?m)^1 OBJE\n2 FILE (.+)$", b) for b in zs]
    ok("--slozka: zdroj = zápis, nejvýš jeden výřez", zs and all(len(o) <= 1 for o in obr) and any(obr))
    ok("--slozka: zdroj-zápis má archiv svazku (REPO)", any("\n1 REPO @R" in b for b in zs))
    ok("--slozka: výřez zdroje je výřez téhož zápisu",
       all(os.path.splitext(os.path.basename(o[0].replace("\\", "/")))[0] in klice for o in obr if o))
    ok("ZIP: zdroj = svazek, bez obrázků", all("\n1 OBJE" not in b for b in zdroje(zip_ged))
       and len(zdroje(zip_ged)) < len(zs))

    # Ve složce obrázek v plném rozlišení ze zdroje/ (jako detail na webu), jinak z vyrezy/; ZIP bere vyrezy/
    vyrez = next(k for k in sorted(klice) if os.path.isfile(os.path.join(d, "vyrezy", k + ".jpg")))
    plne = b"\xff\xd8PLNE-ROZLISENI\xff\xd9"
    os.makedirs(os.path.join(d, "zdroje"), exist_ok=True)
    open(os.path.join(d, "zdroje", vyrez + ".jpg"), "wb").write(plne)
    plna = os.path.join(prac, "plne")
    export(d, "--slozka", "--plne-rozliseni", "--vystup", plna)
    ok("--slozka: obrázek v plném rozlišení ze zdroje/",
       open(os.path.join(plna, "media", vyrez + ".jpg"), "rb").read() == plne)
    ok("--slozka --plne-rozliseni: bez druhé kopie (media/plne/)", not os.path.exists(os.path.join(plna, "media", "plne")))
    def puvod(f):
        z = os.path.join(d, "zdroje", f)
        return open(z if os.path.isfile(z) else os.path.join(d, "vyrezy", f), "rb").read()
    ok("--slozka: každý obrázek ze zdroje/, není-li, z vyrezy/", all(
        open(os.path.join(plna, "media", f), "rb").read() == puvod(f)
        for f in os.listdir(os.path.join(plna, "media")) if f.endswith(".jpg")))
    os.remove(os.path.join(d, "zdroje", vyrez + ".jpg"))
    ok("--slozka: návod na import složky", "Family Tree Builderu importujte" in out, out)
    r = spust(d, "--slozka")
    ok("--slozka: existující export bez --prepsat odmítnut", r.returncode != 0 and "--prepsat" in r.stderr, r.stderr)
    stary = os.path.join(sl, "media", "stary.jpg")
    open(stary, "wb").write(b"x")
    ok("--slozka --prepsat: nahradí media/ (staré obrázky pryč)",
       spust(d, "--slozka", "--prepsat").returncode == 0 and not os.path.exists(stary))
    open(os.path.join(sl, "moje_poznamky.txt"), "w").write("x")
    r = spust(d, "--slozka", "--prepsat")
    ok("--slozka: složku s cizími soubory nepřepíše ani s --prepsat",
       r.returncode != 0 and os.path.exists(os.path.join(sl, "moje_poznamky.txt")), r.stderr)
    export(d, "--slozka", "--koren", "3")
    ok("--slozka --koren 3: pracovni/rodokmen_koren3/", os.path.isfile(os.path.join(prac, "rodokmen_koren3", "rodokmen.ged")))
    ok("--slozka s --bez-obrazku odmítnuto", spust(d, "--slozka", "--bez-obrazku").returncode != 0)
    ok("--slozka s výstupem .zip odmítnuto", spust(d, "--slozka", "--vystup", os.path.join(prac, "a.zip")).returncode != 0)
    r = spust(d, "--slozka", "--vystup", os.path.join(d, "web"))
    ok("--slozka: samotná složka web/ odmítnuta", r.returncode != 0 and "web/" in r.stderr, r.stderr)

    out = export(d, "--zijici", "--vystup", os.path.join(prac, "OneDrive", "vse.zip"))
    ok("--zijici v cloudové složce: upozornění", "synchronizované do cloudu (OneDrive)" in out, out)
    out = export(d, "--zijici", "--vystup", os.path.join(prac, "vse.zip"))
    ok("--zijici jinde: obecné upozornění na cloud", "synchronizuje-li ji cloud" in out, out)
    shutil.rmtree(os.path.dirname(d), ignore_errors=True)


def nacti_zip(path):
    z = zipfile.ZipFile(path)
    ged = z.read("rodokmen.ged").decode("utf-8")
    tmp = os.path.join(tempfile.mkdtemp(prefix="gedcom_cteni_"), "r.ged")
    open(tmp, "w", encoding="utf-8", newline="\n").write(ged)
    return ged, gi.read(tmp), set(z.namelist())


def tags(node):
    return [n["tag"] for n in node["_sub"]]


def sub(node, tag):
    return [n for n in node["_sub"] if n["tag"] == tag]


def first(node, tag):
    s = sub(node, tag)
    return s[0] if s else None


def cites(node):
    return [n["val"].strip() for n in sub(node, "SOUR")]


def page(recs, node):
    return [gi.first(c, "PAGE") for c in sub(node, "SOUR")]


def fam_of(recs, h, w):
    for r in recs.values():
        if r["_type"] == "FAM" and gi.first(r, "HUSB") == h and gi.first(r, "WIFE") == w:
            return r
    return None


def spolecne(ged, recs, files):
    """Kontroly pro každý výstup: délka řádků, obrázky v ZIP, chránění bez údajů."""
    ok("řádky nejvýš 255 znaků", all(len(line) <= 255 for line in ged.splitlines()))
    soubory = re.findall(r"^\d+ FILE (.+)$", ged, re.M)
    ok("každý FILE je v ZIP", all(f in files for f in soubory), [f for f in soubory if f not in files])
    chranene = [r for r in recs.values() if r["_type"] == "INDI" and gi.first(r, "NAME") in ("Žijící osoba", "Chráněná osoba")]
    ok("chránění mají jen NAME/SEX/RESN/FAMC/FAMS",
       all(set(tags(r)) <= {"NAME", "SEX", "RESN", "FAMC", "FAMS"} for r in chranene),
       [(r["_id"], tags(r)) for r in chranene])
    return chranene


def test_ukazka():
    d = projekt(True)
    out = export(d)
    ged, recs, files = nacti_zip(os.path.join(d, "pracovni", "rodokmen.zip"))
    chranene = spolecne(ged, recs, files)

    ns = {}
    exec(open(os.path.join(d, "data", "osoby.py"), encoding="utf-8").read(), ns)
    P, SAME = ns["P"], ns.get("SAME", {})
    cekane = [k for k in P if k not in SAME and not ge.placeholder(P[k])]
    indi = [r for r in recs.values() if r["_type"] == "INDI"]
    ok("round-trip: počet osob", len(indi) == len(cekane), (len(indi), len(cekane)))
    ok("výchozí osoba a rodiče žijící", {"@I1@", "@I2@", "@I3@"} <= {r["_id"] for r in chranene})
    ok("zemřelý 1990 není chráněný (36 let)", gi.first(recs["@I4@"], "NAME") not in ("Žijící osoba", "Chráněná osoba"))
    ok("žijící = „Žijící osoba“, zemřelá 2011 = „Chráněná osoba“",
       gi.first(recs["@I2@"], "NAME") == "Žijící osoba" and gi.first(recs["@I5@"], "NAME") == "Chráněná osoba",
       (gi.first(recs["@I2@"], "NAME"), gi.first(recs["@I5@"], "NAME")))

    jan = recs["@I8@"]
    birt = first(jan, "BIRT")
    ok("datum 14. 2. 1890 → 14 FEB 1890", gi.first(birt, "DATE") == "14 FEB 1890")
    ok("místo z mista.json s hierarchií", gi.first(birt, "PLAC").startswith("Holice, okres Pardubice"))
    ok("souřadnice z mista.json", first(first(birt, "PLAC"), "MAP") is not None)
    ok("čp. v ADDR", gi.first(birt, "ADDR") == "čp. 112")
    ok("vlastní křest citován u narození", any("Křest Jana" in p for p in page(recs, birt)))
    ok("citace má obrázek výřezu", first(sub(birt, "SOUR")[0], "OBJE") is not None)

    vaclav = recs["@I16@"]
    ok("křest syna NENÍ citován u narození otce", not sub(first(vaclav, "BIRT"), "SOUR"))
    ok("křest syna citován u osoby otce s poznámkou",
       any("Křest Jana" in p for p in page(recs, vaclav))
       and any("jiné události" in gi.first(c, "NOTE") for c in sub(vaclav, "SOUR")))

    f = fam_of(recs, "@I16@", "@I17@")
    marr = first(f, "MARR") if f else None
    ok("rodina Václav + Barbora s dítětem Jan", f is not None and "@I8@" in [n["val"] for n in sub(f, "CHIL")])
    ok("sňatek citován pod MARR v rodině", marr is not None and any("Sňatek" in p for p in page(recs, marr)))
    ok("sňatek dcery NENÍ u MARR rodičů (Pokorný 18 + 19)",
       not any("Jana Nováka a Josefy" in p for p in page(recs, first(fam_of(recs, "@I18@", "@I19@"), "MARR"))))
    ok("příčina úmrtí před 100 lety v CAUS („příčina: cholera“)", gi.first(first(recs["@I64@"], "DEAT"), "CAUS") == "cholera")
    ok("zástupný otec 58 se nevyváží", "@I58@" not in recs)
    f29 = next(r for r in recs.values() if r["_type"] == "FAM" and "@I29@" in [n["val"] for n in sub(r, "CHIL")])
    ok("rodina se zástupným otcem má jen matku", not sub(f29, "HUSB") and gi.first(f29, "WIFE") == "@I59@")
    ok("svazek jako SOUR s REPO", any(r["_type"] == "SOUR" and sub(r, "REPO") for r in recs.values()))
    ok("souhrn hlásí chybějící obrázky jednou větou", out.count("Chybí ") == 1, out)

    gp = os.path.join(d, "pracovni", "rodokmen.ged")
    export(d, "--bez-obrazku")
    text = open(gp, encoding="utf-8").read()
    ok("--bez-obrazku: .ged bez OBJE", os.path.isfile(gp) and " OBJE" not in text)

    export(d, "--zijici", "--vystup", os.path.join(d, "pracovni", "vse.zip"))
    _, recs2, _ = nacti_zip(os.path.join(d, "pracovni", "vse.zip"))
    ok("--zijici: výchozí osoba se jménem", gi.first(recs2["@I1@"], "NAME") == "Petr /Novák/")

    export(d, "--cp-v-miste", "--vystup", os.path.join(d, "pracovni", "cp.zip"))
    _, recs_cp, _ = nacti_zip(os.path.join(d, "pracovni", "cp.zip"))
    birt_cp = first(recs_cp["@I8@"], "BIRT")
    ok("--cp-v-miste: čp. v místě za obcí", gi.first(birt_cp, "PLAC").startswith("Holice čp. 112, okres Pardubice"),
       gi.first(birt_cp, "PLAC"))
    ok("--cp-v-miste: ADDR zůstane", gi.first(birt_cp, "ADDR") == "čp. 112")
    ok("--cp-v-miste: událost bez čp. beze změny", gi.first(first(recs_cp["@I8@"], "DEAT"), "PLAC").startswith("Holice, okres"))
    ok("bez --cp-v-miste: místo bez čp.", "čp." not in gi.first(birt, "PLAC"))

    out = export(d, "--koren", "3", "--vystup", os.path.join(d, "pracovni", "matka.zip"))
    ged3, recs3, files3 = nacti_zip(os.path.join(d, "pracovni", "matka.zip"))
    spolecne(ged3, recs3, files3)
    pod3 = {k for k in cekane if (lambda dd: dd >= 0 and k >> dd == 3)(k.bit_length() - 2)}
    ids3 = {r["_id"] for r in recs3.values() if r["_type"] == "INDI"}
    ok("--koren 3: jen matka a její předci", ids3 == {f"@I{k}@" for k in pod3}, sorted(ids3 ^ {f"@I{k}@" for k in pod3}))
    ok("--koren 3: bez otcovy strany a výchozí osoby", not ({"@I1@", "@I2@", "@I8@"} & ids3))
    ok("--koren 3: matka bez rodiny s dětmi", not sub(recs3["@I3@"], "FAMS") and sub(recs3["@I3@"], "FAMC"))
    ok("--koren 3: obrázky jen z větve (Novákovi ne)", files3 == {"rodokmen.ged"}, files3)
    ok("--koren 3: souhrn jmenuje kořen", "jen osoba č. 3" in out, out)
    shutil.rmtree(os.path.dirname(d), ignore_errors=True)


UMELE_OSOBY = '''
P = {
 1: dict(n="Anna Malá", y="* 1990", st="fam", f=["* 1990 Holice"], note="Žijící – údaje jen základní.", sex="F"),
 2: dict(n="Jan Malý", y="1890–1950", st="doc", f=["* asi 1890 Holice čp. 5", "× 1919 Holice Marie Nová",
         "† 1950 Holice, na tuberkulózu"], r=["holice_krest_jan_maly_1890"], note="Poznámka z nedávné doby"),
 3: dict(n="Marie Nová", y="1895–1980", st="fam", f=["* 1895 Lhota u Nikde", "provd. Malá", "× 1919 Holice Jan Malý",
         "† 1980 Holice"]),
 4: dict(n="otec neuveden", y="", st="unk", f=[]),
 5: dict(n="Kateřina Malá", y="1860–1920", st="prob", f=["* před 1860 Holice", "† 3/1920 Holice"],
         r=["holice_krest_jan_maly_1890"], note="Stará poznámka"),
 6: dict(n="Josef Nový", y="1850–1900", st="doc", f=["* mezi 1850 a 1852 Holice", "× 1880 Holice Anna Stará",
         "† 31. 13. 1900 Holice"], r=["holice_snatek_josef_novy_anna_stara_1880"]),
 7: dict(n="Anna Stará", y="1855–1900", st="doc", f=["* ≈1855 Holice", "× 1880 Holice Josef Nový", "† 1900 Holice"],
         r=["holice_snatek_josef_novy_anna_stara_1880"]),
 10: dict(n="Josef Nový", y="1850–1900", st="doc", f=["TÁŽ OSOBA jako 6"]),
 11: dict(n="Anna Stará", y="1855–1900", st="doc", f=["TÁŽ OSOBA jako 7"]),
}
SIDE = [dict(k=2, n="Petr Malý (1925–2001)", t="bratr"), dict(k=6, n="Karel Nový (1855–1900)", t="bratr Josefa")]
SAME = {10: 6, 11: 7}
'''


def test_umely():
    d = projekt(False)
    data = os.path.join(d, "data")
    open(os.path.join(data, "osoby.py"), "w", encoding="utf-8").write(UMELE_OSOBY)
    zaznamy = [dict(klic="holice_krest_jan_maly_1890", svazek="s1", snimek=12, druh="N", datum="2. 5. 1890",
                    nazev="Křest Jana Malého", shrnuti="Jan, syn Kateřiny Malé.", odkaz="https://example.org/1"),
               dict(klic="holice_snatek_josef_novy_anna_stara_1880", svazek="s2", snimek=7, druh="O", datum="1880",
                    nazev="Sňatek Josefa Nového a Anny Staré", shrnuti="Ženich Josef Nový, nevěsta Anna Stará.")]
    svazky = {"s1": dict(archiv="SOA Zámrsk", portal="ARON", svazek="N Holice 1880–1900, sign. 1234", url="https://example.org"),
              "s2": dict(archiv="SOA Zámrsk", portal="ARON", svazek="O Holice 1870–1890")}
    mista = {"Holice": dict(re="Holic", dotaz="Holice, Česko", lat=50.0663, lon=15.9859)}
    docs = [dict(img="katerina_mala_portret", popis="Kateřina Malá", osoby=[5]),
            dict(img="svatba_1919", popis="Svatba Jana a Marie", osoby=[2, 3]),
            dict(img="rodina_1995", popis="Babička s vnučkou", osoby=[3, 1])]
    for name, obj in (("zaznamy.json", zaznamy), ("svazky.json", svazky), ("mista.json", mista), ("dokumenty.json", docs)):
        json.dump(obj, open(os.path.join(data, name), "w", encoding="utf-8"), ensure_ascii=False)
    for key in ("holice_krest_jan_maly_1890", "katerina_mala_portret", "svatba_1919", "rodina_1995"):
        open(os.path.join(d, "vyrezy", key + ".jpg"), "wb").write(b"\xff\xd8\xff\xd9")
    open(os.path.join(d, "zdroje", "holice_krest_jan_maly_1890.jpg"), "wb").write(b"\xff\xd8\xff\xd9")

    out = export(d, "--plne-rozliseni")
    ged, recs, files = nacti_zip(os.path.join(d, "pracovni", "rodokmen.zip"))
    spolecne(ged, recs, files)

    ok("alias SAME se nevyváží", "@I10@" not in recs and "@I11@" not in recs)
    f67 = fam_of(recs, "@I6@", "@I7@")
    ok("pár přes SAME = jedna rodina se dvěma dětmi",
       f67 is not None and sorted(n["val"] for n in sub(f67, "CHIL")) == ["@I3@", "@I5@"])
    ok("sňatek 1880 citován v rodině", f67 is not None and any("Sňatek Josefa" in p for p in page(recs, first(f67, "MARR"))))
    f2 = next(r for r in recs.values() if r["_type"] == "FAM" and gi.first(r, "CHIL") == "@I2@")
    ok("rodina se zástupným otcem", not sub(f2, "HUSB") and gi.first(f2, "WIFE") == "@I5@")

    jan = recs["@I2@"]
    ok("asi 1890 → ABT 1890", gi.first(first(jan, "BIRT"), "DATE") == "ABT 1890")
    ok("křest citován u narození (rok sedí)", any("Křest Jana" in p for p in page(recs, first(jan, "BIRT"))))
    ok("citace s plným rozlišením (2 OBJE)", len(sub(sub(first(jan, "BIRT"), "SOUR")[0], "OBJE")) == 2)
    ok("úmrtí 1950: příčina vynechána", gi.first(first(jan, "DEAT"), "CAUS") == "")
    ok("úmrtí 1950: poznámka vynechána", not any("nedávné" in n["val"] for n in sub(jan, "NOTE")))
    ok("úmrtí 1950: doplněk „na tuberkulózu“ ani jako poznámka u úmrtí",
       not any("tuberkul" in n["val"] for n in sub(first(jan, "DEAT"), "NOTE")))
    ok("boční příbuzný z poslední doby vynechán", not any("Petr Malý" in n["val"] for n in sub(jan, "NOTE")))
    ok("boční příbuzný starší exportován", any("Karel Nový" in n["val"] for n in sub(recs["@I6@"], "NOTE")))
    ok("svatební fotka u obou manželů", "OBJE" in tags(jan) and "OBJE" in tags(recs["@I3@"]))
    ok("fotka s žijící osobou vynechána", "media/rodina_1995.jpg" not in files)

    marie = recs["@I3@"]
    ok("provd. → druhé NAME married", any(gi.first(n, "TYPE") == "married" and "/Malá/" in n["val"] for n in sub(marie, "NAME")))
    ok("neznámá obec zůstane jako text", gi.first(first(marie, "BIRT"), "PLAC") == "Lhota u Nikde")
    ok("Původ údajů u fam", any("od rodiny" in n["val"] for n in sub(marie, "NOTE")))

    kat = recs["@I5@"]
    ok("před 1860 → BEF 1860", gi.first(first(kat, "BIRT"), "DATE") == "BEF 1860")
    ok("3/1920 → MAR 1920", gi.first(first(kat, "DEAT"), "DATE") == "MAR 1920")
    ok("křest syna u matky jen u osoby", not sub(first(kat, "BIRT"), "SOUR") and any("Křest Jana" in p for p in page(recs, kat)))
    ok("portrét s _PRIM Y", any(gi.first(o, "_PRIM") == "Y" for o in sub(kat, "OBJE")))
    ok("stará poznámka exportována", any("Stará poznámka" in n["val"] for n in sub(kat, "NOTE")))

    josef = recs["@I6@"]
    ok("mezi 1850 a 1852 → BET … AND …", gi.first(first(josef, "BIRT"), "DATE") == "BET 1850 AND 1852")
    ok("≈1855 → ABT 1855", gi.first(first(recs["@I7@"], "BIRT"), "DATE") == "ABT 1855")
    ok("nepřevedené datum jako fráze", gi.first(first(josef, "DEAT"), "DATE") == "(31. 13. 1900)")
    ok("nepřevedené datum v souhrnu", "31. 13. 1900" in out, out)
    ok("chráněná výchozí osoba", gi.first(recs["@I1@"], "NAME") == "Žijící osoba")
    sv = [r for r in recs.values() if r["_type"] == "SOUR"]
    ok("signatura v CALN", any(gi.first(first(r, "REPO"), "CALN") == "1234" for r in sv if first(r, "REPO")))

    # --koren 5: rodiče Kateřiny (10, 11) jsou aliasy osob 6 a 7 z jiné větve – vezmou se i ty
    export(d, "--koren", "5", "--vystup", os.path.join(d, "pracovni", "k5.zip"))
    _, recs5, files5 = nacti_zip(os.path.join(d, "pracovni", "k5.zip"))
    ids5 = {r["_id"] for r in recs5.values() if r["_type"] == "INDI"}
    ok("--koren 5: osoba a předci přes SAME", ids5 == {"@I5@", "@I6@", "@I7@"}, ids5)
    f5 = fam_of(recs5, "@I6@", "@I7@")
    ok("--koren 5: rodina rodičů jen s dítětem z větve", f5 is not None and [n["val"] for n in sub(f5, "CHIL")] == ["@I5@"])
    ok("--koren 5: portrét a křest syna zůstanou", "media/katerina_mala_portret.jpg" in files5
       and any("Křest Jana" in p for p in page(recs5, recs5["@I5@"])))
    ok("--koren 5: svatební fotka Jana a Marie ne", "media/svatba_1919.jpg" not in files5)
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "ged_export.py"), "--koren", "99"],
                       capture_output=True, text=True, encoding="utf-8", cwd=d)
    ok("--koren s neexistujícím číslem skončí chybou", r.returncode != 0 and "99" in r.stderr, r.stderr)

    # Osobní fotka FTB (okénko osoby ve stromu): portrét jako dvojice jako v exportu FTB; ověřeno zkouškami ve FTB –
    # nutné RIN osob a čísla fotek od 500001 (malá kolidují s čísly ostatních obrázků)
    sl = os.path.join(d, "pracovni", "slozka")
    export(d, "--slozka", "--vystup", sl)
    text = open(os.path.join(sl, "rodokmen.ged"), encoding="utf-8-sig").read()
    bloky = {re.match(r"0 (@I\d+@)", b)[1]: b for b in re.split(r"(?m)^(?=0 )", text) if re.match(r"0 @I\d+@ INDI", b)}
    ok("--slozka: RIN u každé osoby", all(re.search(rf"(?m)^1 RIN MH:I{k[2:-1]}$", b) for k, b in bloky.items()))
    kat_s = bloky["@I5@"]
    rodic = re.search(r"(?m)^1 OBJE\n2 FILE (.+katerina_mala_portret\.jpg)\n(?:[2-9] .*\n)*?2 _PRIM_CUTOUT Y\n"
                      r"2 _PHOTO_RIN MH:P(\d+)\n", kat_s)
    osobni = re.search(r"(?m)^1 OBJE\n2 FILE (.+katerina_mala_portret_osobni\.jpg)\n(?:[2-9] .*\n)*?2 _CUTOUT Y\n"
                       r"2 _PHOTO_RIN MH:P(\d+)\n2 _FILESIZE \d+\n2 _PARENTRIN @P(\d+)@", kat_s)
    ok("--slozka: portrét = fotka (_PRIM_CUTOUT) + osobní fotka (_CUTOUT, _PARENTRIN)",
       rodic and osobni and osobni[3] == rodic[2] and int(rodic[2]) > 500000
       and os.path.isfile(rodic[1]) and os.path.isfile(osobni[1]), kat_s)
    rins = re.findall(r"(?m)^\d+ _PHOTO_RIN MH:P(\d+)$", text)
    ok("--slozka: každý obrázek má vlastní _PHOTO_RIN a _FILESIZE (jako export FTB)",
       len(rins) == text.count(" OBJE\n") == len(re.findall(r"(?m)^\d+ _FILESIZE \d+$", text))
       and len(set(rins)) == len(rins) and min(map(int, rins)) > 500000, (len(rins), text.count(" OBJE\n")))
    ok("ZIP: bez osobní fotky FTB", not any(gi.first(o, "_CUTOUT") or gi.first(o, "_PRIM_CUTOUT") for o in sub(kat, "OBJE")))
    shutil.rmtree(os.path.dirname(d), ignore_errors=True)


OCHRANA_OSOBY = '''
P = {
 1: dict(n="Petr Mladý", y="", st="doc", f=[]),
 2: dict(n="Karel Mladý", y="", st="doc", f=[]),
 4: dict(n="Josef Mladý", y="* 1950", st="doc", f=["* 1950 Holice"]),
 8: dict(n="Jan Mladý", y="", st="doc", f=["kovář"]),
 9: dict(n="Marie Černá", y="", st="doc", f=["† ? Holice"]),
 16: dict(n="Matěj Mladý", y="", st="doc", f=["× 17. 10. 1734 Týniště Dorota"]),
 17: dict(n="Dorota Nováková", y="", st="doc", f=[]),
}
'''


def test_ochrana_bez_roku():
    """Osoby bez jakéhokoli roku: odhad z potomků (20 let na generaci), výchozí osoba a nejbližší předci chránění."""
    d = projekt(False)
    open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8").write(OCHRANA_OSOBY)
    export(d)
    ged, recs, files = nacti_zip(os.path.join(d, "pracovni", "rodokmen.zip"))
    jmeno = {k: gi.first(recs[f"@I{k}@"], "NAME") for k in (1, 2, 8, 9, 16)}
    ok("bez roků: výchozí osoba a otec chránění", jmeno[1] == jmeno[2] == "Žijící osoba", jmeno)
    ok("bez roků: děd syna nar. 1950 (odhad 1930) chráněn", jmeno[8] == "Žijící osoba", jmeno)
    ok("„† ?“ s odhadem narození 1930 chráněna", jmeno[9] == "Chráněná osoba", jmeno)
    ok("bez roků, odhad 1910: exportován", jmeno[16].startswith("Matěj"), jmeno)
    f = fam_of(recs, "@I16@", "@I17@")
    marr = first(f, "MARR") if f else None
    ok("sňatek jen s křestním jménem partnerky patří rodině",
       marr is not None and gi.first(marr, "PLAC") == "Týniště" and gi.first(marr, "DATE") == "17 OCT 1734",
       marr)
    shutil.rmtree(os.path.dirname(d), ignore_errors=True)


def _osoby(radky):
    return "P = {\n" + "".join(f' {k}: dict(n="{n}", y="{y}", st="{st}", f={f!r}, r={r!r}),\n' for k, n, y, st, f, r in radky) + "}\n"


BEZ_ROKU_OSOBY = _osoby([
    (1, "Petr Vzor", "", "doc", [], []), (7, "Hana Tichá", "* 1850", "doc", [], []), (8, "Matěj Vzor", "", "doc", [], []),
    (9, "Dorota Stará", "", "doc", ["× 1850 Holice"], ["kronika_2001"]),
    (10, "Josef Malý", "", "doc", ["× 1850 Holice, Rozina Krátká"], []), (11, "Rozina Krátká", "", "doc", [], []),
    (12, "Karel Dolní", "", "doc", [], ["krest_1861"]), (13, "Ota Dubínek", "", "doc", [], ["vzor_jiny_1840"]),
    (17, "Tibor Dýmka", "", "doc", [], []), (25, "Anna Dolní", "", "doc", [], []), (16, "Marek Vzor", "", "doc", [], []),
    (32, "Jakub Vzor", "", "doc", ["× Holice, Nela Brázdová"], []), (33, "Jana Pozdní", "", "doc", ["× 1960 Holice"], []),
    (64, "Vít Vzor", "", "fam", [], []),
    (128, "Pavel Vzor", "", "doc", [], [])]) + """SAME = {14: 17}
SIDE = [dict(k=8, n="Zafirina Vzorová", t="sestra", r=[]), dict(k=9, n="Barbora Stará", t="sestra", r=[]),
        dict(k=32, n="Zorina Vlnová", t="sestra", r=["krest_1861"]), dict(k=9, n="Luneta Dýmová (2001)", t="", r=["kronika_2001"])]
"""
BEZ_ROKU_ZAPISY = [
    dict(klic="krest_1861", svazek="s1", snimek=1, druh="N", datum="2. 5. 1861", nazev="Křest dcery", shrnuti="Anna."),
    dict(klic="vzor_jiny_1840", svazek="s1", snimek=2, druh="J", datum="", nazev="Dopis", shrnuti="Dopis z roku 1960."),
    dict(klic="kronika_2001", svazek="s1", snimek=3, druh="J", datum="2001", nazev="Kronika Lunety", shrnuti="Žije Luneta Dýmová",
         odkaz="https://example.org/luneta"),
    dict(klic="krest_1945", svazek="s1", snimek=4, druh="N", datum="1945", nazev="Křest", shrnuti="Matce je 15 let.")]


def test_linie_bez_roku():
    """V linii není žádné narození ani úmrtí: předek může žít, dokud stáří nedoloží generace, sňatek nebo zápis."""
    def vyvez(osoby):
        open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8").write(osoby)
        export(d, "--prepsat")
        ged, recs, _ = nacti_zip(os.path.join(d, "pracovni", "rodokmen.zip"))
        return str(ged), recs, {int(k[2:-1]) for k, z in recs.items() if k.startswith("@I") and gi.first(z, "NAME") == "Žijící osoba"}
    d = projekt(False)
    json.dump(BEZ_ROKU_ZAPISY, open(os.path.join(d, "data", "zaznamy.json"), "w", encoding="utf-8"), ensure_ascii=False)
    ged, recs, skryti = vyvez(BEZ_ROKU_OSOBY)
    ok("linie bez roků: skryti jen lidé do 4. generace bez dokladu stáří, předek z vyprávění a žena vdaná 1960; rok v klíči zápisu nestačí",
       skryti == {1, 8, 13, 16, 33, 64}, skryti)
    ok("sourozenec: bez dokladu vynechán, podle sňatku předka nebo vlastního zápisu zůstal",
       "Zafirina" not in ged and "Barbora" in ged and "Zorina" in ged)
    ok("nedatovaný sňatek předka neznámého stáří neprozradí partnerku", "Brázdová" not in ged)
    ok("zápis společný s chráněným příbuzným: bez názvu, textu a odkazu", "Lunet" not in ged and "luneta" not in ged)
    ged, recs, skryti = vyvez(_osoby([
        (1, "Petr Vzor", "", "doc", [], ["krest_1945"]), (2, "Ota Dubínek", "", "doc", ["× po 1905 Holice"], []),
        (3, "Vela Měsíčná", "", "doc", [], [])]) + "SAME = {}\nSIDE = []\n")
    ok("„po 1905“ není doklad stáří, matka dítěte z roku 1945 může žít",
       skryti == {1, 2, 3}, skryti)
    ged, recs, skryti = vyvez(_osoby([(1, "Petr Vzor", "* 1945", "doc", [], []), (3, "Vela Měsíčná", "", "doc", [], [])])
                              + "SAME = {}\nSIDE = []\n")
    ok("matka dítěte narozeného 1945 může žít", 3 in skryti, skryti)
    shutil.rmtree(os.path.dirname(d), ignore_errors=True)


def test_kotva_bez_jmena():
    """--rozdil: osoba, která ve stromu jméno nemá, ho u chráněného člověka nedostane z projektu."""
    ex = ge.Export()
    ex.P, ex.tree_ind = {1: dict(n="Ivo Zářil", ged="@Z1@"), 2: dict(n="Jan Dávný", ged="@Z1@")}, {"@Z1@": dict(_sub=[])}
    ex.info = {1: dict(protected=True, died=False), 2: dict(protected=False, died=True)}
    ex.famc = ex.fams_of = {}
    ok("--rozdil: chráněná kotva bez jména ve stromu má zástupné jméno", "1 NAME Žijící osoba" in ex.anchor_lines(1)
       and "1 NAME Jan Dávný" in ex.anchor_lines(2), ex.anchor_lines(1))


def test_soukromi_zijicich():
    """Rok narození jen ve faktu, rozmezí přes hranici 100 let a partner, který může žít, nesmí ven jménem."""
    letos = 2026

    def gedcom(osoby, **volby):
        puvodni = ge.load_people, ge.jload
        ge.load_people, ge.jload = lambda: dict(P=osoby, SIDE=[], SAME={}), lambda jmeno, vychozi: vychozi
        try:
            return ge.Export(with_images=False, now=letos, **volby).build()
        finally:
            ge.load_people, ge.jload = puvodni

    # 1 je dávno mrtvý; kdyby Jan žil, musí být v exportu bez jména
    for osoba, muze in ((dict(y="", f=["* 14. února 1966 Brno"]), True), (dict(y="", f=["* Brno 1966"]), True),
                        (dict(y="", f=["* Brno čp. 1720, 1966"]), True), (dict(y="", f=["* 1924 nebo 3. 4. 1928 Lhota"]), True),
                        (dict(y="", f=["* 14. února 1866 Brno (zápis opraven 1966)"]), False),
                        (dict(y="* 1924–1928"), True), (dict(y="* 1914–1918"), False), (dict(y="* 1950–1955"), True),
                        (dict(y="* 1890 – po 1950"), False), (dict(y="* 1922", note="Dcera Josefa. Žijící v Brně."), True),
                        (dict(y="* 1921", note="Žijúci – údaje len základné."), True),
                        (dict(y="1850–1920", note="Zemřel v Brně. Žijící potomci v USA."), False),
                        (dict(y="1850–1920", note="Žijící potomci v USA."), False),
                        (dict(y="* 1900", note="Bratr Karel, žijící v Praze."), False),
                        (dict(y="* 1922", note="Rodinný údaj: žijící v Brně."), True),
                        (dict(y="* 1924–1928", f=["* 1924 Brno"]), True), (dict(y="* 1914", f=["* 1924 nebo 1928 Brno"]), True),
                        (dict(y="", f=["* Brno (1966)"]), True), (dict(y="", f=["* Brno (křest 1966)"]), True), (dict(y="", f=["* Brno (zápis opraven 1966)"]), False)):
        ged = gedcom({1: dict(n="Dita Malá", y="1896–1966", st="fam"), 2: dict(n="Jan Vzorový", st="doc", **osoba)})
        ok(f"může žít: {osoba}", ("Vzorov" in ged) is not muze, ged[-300:])

    osoby = {1: dict(n="Dita Vzorová", y="* 1976", st="fam"),
             2: dict(n="Josef Vzor", y="1930–1986", st="fam", f=["× 1961 Lhota, Anna Veselá"]),
             3: dict(n="Anna Veselá", y="* 1940", st="fam", note="Žijící – údaje jen základní.")}
    vetev = gedcom(osoby, root=2)
    ok("--koren: žijící partnerka jen datem sňatku", "Vesel" not in vetev and "Sňatek: 1961" in vetev, vetev[-300:])
    ok("--koren --zijici: jméno partnerky zůstane", "Vesel" in gedcom(osoby, root=2, living=True))
    osoby[3] = dict(n="Anna Veselá", y="1931–1991", st="fam")
    ok("--koren: mrtvá partnerka jménem", "Anna Veselá" in gedcom(osoby, root=2))
    osoby[3] = dict(n="Anna", y="1931–1991", st="fam")
    ok("--koren: mrtvá partnerka známá jen křestním jménem", "Anna Veselá" in gedcom(osoby, root=2))
    osoby[3] = dict(n="Anna Dymová", y="1931–1991", st="fam")
    ok("--koren: stejné křestní jméno, jiné příjmení: jen datum", "Vesel" not in gedcom(osoby, root=2))
    osoby[3] = dict(n="Anna Veselá", st="doc")
    ok("--koren: partnerka bez dat, která může žít: jen datum", "Vesel" not in gedcom(osoby, root=2))
    osoby[3] = dict(n="Anna Veselá", y="1931–1991", st="fam")
    for eva, root in (("Nová", 1), ("Nová", 2), ("Veselá", 2)):   # druhá žena, strom ji nezná
        osoby[2]["f"] = [f"× 1985 Lhota, Eva {eva}"]
        ged = gedcom(osoby, root=root)
        ok(f"druhá žena Eva {eva}, kořen {root}: jen datum", "Eva" not in ged and "Sňatek: 1985" in ged, ged[-300:])


def test_same_bez_radku():
    d = projekt(False)
    try:
        data = os.path.join(d, "data")
        with open(os.path.join(data, "osoby.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write('''
P = {
    1: dict(n="Anna Malá", y="1850–1920", st="doc", f=[]),
    2: dict(n="Jan Malý", y="1820–1890", st="doc", f=[], r=["spolecny"]),
    6: dict(n="Jan Malý", y="1820–1890", st="doc", f=[], r=["spolecny", "z_aliasu"]),
}
SAME = {6: 2, 7: 2}
''')
        with open(os.path.join(data, "zaznamy.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump([dict(klic="spolecny", nazev="Společný zápis"),
                       dict(klic="z_aliasu", nazev="Zápis z aliasu")], f, ensure_ascii=False)

        export(d)
        _, recs, _ = nacti_zip(os.path.join(d, "pracovni", "rodokmen.zip"))
        ids = {r["_id"] for r in recs.values() if r["_type"] == "INDI"}
        ok("SAME bez řádku: exportuje jen hlavní osoby", ids == {"@I1@", "@I2@"}, ids)
        rodina = fam_of(recs, "@I2@", "")
        ok("SAME bez řádku: rodina má otce 2 a dítě 1",
           rodina is not None and [n["val"] for n in sub(rodina, "CHIL")] == ["@I1@"])
        citace = page(recs, recs["@I2@"])
        ok("SAME: spojí citace hlavní osoby a aliasu bez duplicit",
           sorted(citace) == ["Společný zápis", "Zápis z aliasu"], citace)

        export(d, "--koren", "7")
        _, recs4, _ = nacti_zip(os.path.join(d, "pracovni", "rodokmen_koren7.zip"))
        ids4 = {r["_id"] for r in recs4.values() if r["_type"] == "INDI"}
        ok("--koren 7: SAME bez řádku vybere osobu 2", ids4 == {"@I2@"}, ids4)
    finally:
        shutil.rmtree(os.path.dirname(d), ignore_errors=True)


def test_same_predek_bez_radku():
    """Bratranec a sestřenice mají společného dědečka: jeho číslo u sestřenice je alias bez vlastního řádku v osoby.py."""
    d = projekt(False)
    try:
        data = os.path.join(d, "data")
        with open(os.path.join(data, "osoby.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write('''
P = {
    1: dict(n="Anna Malá", y="1900–1970", st="doc", f=[]),
    2: dict(n="Jan Malý", y="1870–1940", st="doc", f=[]),
    3: dict(n="Marie Veselá", y="1875–1950", st="doc", f=[]),
    4: dict(n="Karel Malý", y="1840–1910", st="doc", f=[]),
    6: dict(n="Josef Veselý", y="1845–1915", st="doc", f=[]),
    8: dict(n="Václav Malý", y="1810–1880", st="doc", f=[], r=["dedek"]),
}
SAME = {12: 8}
''')
        with open(os.path.join(data, "zaznamy.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump([dict(klic="dedek", nazev="Zápis dědečka")], f, ensure_ascii=False)

        export(d)
        _, recs, _ = nacti_zip(os.path.join(d, "pracovni", "rodokmen.zip"))
        ids = {r["_id"] for r in recs.values() if r["_type"] == "INDI"}
        ok("SAME předek bez řádku: alias není osoba", "@I12@" not in ids and "@I8@" in ids, ids)
        rodina = fam_of(recs, "@I8@", "")
        ok("SAME předek bez řádku: společný dědeček má v rodině oba syny",
           rodina is not None and sorted(n["val"] for n in sub(rodina, "CHIL")) == ["@I4@", "@I6@"],
           None if rodina is None else [n["val"] for n in sub(rodina, "CHIL")])

        export(d, "--koren", "6")
        _, recs6, _ = nacti_zip(os.path.join(d, "pracovni", "rodokmen_koren6.zip"))
        ids6 = {r["_id"] for r in recs6.values() if r["_type"] == "INDI"}
        ok("--koren 6: předek přes alias bez řádku je v podstromu", ids6 == {"@I6@", "@I8@"}, ids6)
    finally:
        shutil.rmtree(os.path.dirname(d), ignore_errors=True)


def test_data():
    for vstup, cil in (("14. 2. 1890", "14 FEB 1890"), ("1797", "1797"), ("3/1867", "MAR 1867"), ("asi 1720", "ABT 1720"),
                       ("po 1921", "AFT 1921"), ("mezi 1720 a 1725", "BET 1720 AND 1725"), ("", ""),
                       ("14. února 1890", "14 FEB 1890"), ("únor 1890", "FEB 1890"), ("1720?", "ABT 1720"),
                       ("14. 2. 1890?", "ABT 14 FEB 1890"), ("1890–1895", "BET 1890 AND 1895"),
                       ("31. 9. 1890", "(31. 9. 1890)"), ("29. 2. 1704", "29 FEB 1704")):
        ok(f"datum „{vstup}“", ge.ged_date(vstup)[0] == cil, ge.ged_date(vstup))
    ok("nesmysl jako fráze", ge.ged_date("podzim 1951") == ("(podzim 1951)", False))


def test_misto_snatku():
    """Jméno partnera nepatří do PLAC ani u obce, která není v mista.json (hlášení: „Týniště Dorota, Česko“)."""
    bez, s = ge.Places({}), ge.Places({"Týniště": {"osm": "Týniště, okres Rychnov nad Kněžnou, Česko"}})
    for fakt, partner, cil in [
        ("× 17. 10. 1734 Týniště Dorota", "Dorota Nováková", "Týniště"),
        ("× 17. 10. 1734 Týniště Dorothea Novakova", "Dorota Nováková (?)", "Týniště"),
        ("× 17. 10. 1734 Týniště Dorota Marie Nováková", "Dorota Nováková", "Týniště"),
        ("× 1919 Nové Město Josefa", "Josefa Pokorná", "Nové Město"),
        ("× 1919 Nové Město", "Josefa Pokorná", ""),        # bez partnera a obec neznámá: nehádat, místo prázdné
    ]:
        plac = ge.parse_fact(fakt, bez, [partner])["plac"]
        ok(f"místo sňatku „{fakt}“ (obec mimo mista.json) → {cil}", plac == cil, plac)
    for fakt, partner, cil in [
        ("× 1919 Ústí nad Orlicí Josefa Pokorná", "Josefa Pokorná", "Ústí nad Orlicí"),   # celé jméno už pryč
        ("× 1919 Kostelec s Josefou Pokornou", "Josefa Pokorná", "Kostelec"),
        ("× 1919 Hradec Králové Marie Černá", None, ""),        # partner mimo strom, bez čárky: nehádat
        ("× 1934 Jindřiška Livarová (1907–1980)", "Marie Nová", ""),
        ("× 1919 Hradec Králové, Marie Černá", None, "Hradec Králové"),
    ]:
        plac = ge.parse_fact(fakt, bez, [partner] if partner else [])["plac"]
        ok(f"místo sňatku „{fakt}“ → {cil}", plac == cil, plac)
    holice = ge.Places({"Holice": {"re": "Holic", "osm": "Holice, okres Pardubice, Česko"}})
    for fakt, partner, cil, extra in [
        ("× 1919 Ústí nad Orlicí, Marie Černá", None, "Ústí nad Orlicí", ""),          # čárka: partner mimo strom
        ("× 1919 Ústí nad Orlicí, Marie Černá, vdova", None, "Ústí nad Orlicí", "vdova"),
        ("× 1919 Holice, Josefa Pokorná, vdova", "Josefa Pokorná", "Holice, okres Pardubice, Česko", "vdova"),
        ("× 1919 Holice Josefa Pokorná, vdova", "Josefa Pokorná", "Holice, okres Pardubice, Česko", "vdova"),  # starý zápis
        ("× 1919 Lhota, Pardubice, Česko Marie Černá", None, "Lhota, Pardubice, Česko", ""),   # starý import stromu
        ("† 1944 Holice, okres Pardubice, Pardubický kraj, Česko", None, "Holice, okres Pardubice, Česko", ""),
        ("† 1944 Lhota, okres Pardubice, tuberkulóza", None, "Lhota, okres Pardubice", "tuberkulóza"),
        ("× 2. 3. 1862 Praha, kostel sv. Trojice, Josefa Raatzová", "Josefa Raatzová", "Praha", "kostel sv. Trojice"),
        ("× 18. 8. 1823 Barbora", "Barbora Tomešová", "", ""),
        ("* 1837 Nový Hradec čp. 69 – nemanželská, legitimována", None, "Nový Hradec", "nemanželská, legitimována"),
        ("† před 1785; jméno čteno nejistě", None, "", "jméno čteno nejistě"),
    ]:
        e = ge.parse_fact(fakt, holice, [partner] if partner else [])
        ok(f"„{fakt}“ → místo {cil}, doplněk „{extra}“", (e["plac"], e["extra"]) == (cil, extra), (e["plac"], e["extra"]))
    for fakt, cil, pricina, pozn in [
        ("† 3. 10. 1823 Kluky čp. 7 na souchotiny, 53 let", "Kluky", "", ["na souchotiny"]),   # příčina se nehádá
        ("† 1850 Kluky, 58 let, příčina: utonul v Labi", "Kluky", "utonul v Labi", []),
        ("† 1850 Kluky (příčina: cholera)", "Kluky", "cholera", []),
        ("† 1944 Lhota tuberkulóza", "Lhota", "", ["tuberkulóza"]),
        ("† 1944 Lhota na Moravě", "Lhota na Moravě", "", []),
        ("† 22. 8. (?) 1712 Sopotnice, 58 let", "Sopotnice", "", ["datum čteno nejistě"]),
        ("* 25. 5. 1836 Praha-Podskalí čp. 324", "Podskalí, Praha, Česko", "", []),
    ]:
        e = ge.parse_fact(fakt, ge.Places({"Praha": {"re": "Prah", "osm": "Praha, Česko"}}))
        ok(f"„{fakt}“ → {cil} / příčina „{pricina}“", (e["plac"], e["cause"], e["notes"]) == (cil, pricina, pozn),
           (e["plac"], e["cause"], e["notes"]))
    mista = ge.Places({"Horní Branná": {"re": "Branná"}, "Nový Hradec Králové": {"re": "Nový Hradec"}})
    for fakt in ("* 1894 Horní Branná čp. 231", "* 1837 Nový Hradec Králové čp. 69"):
        e = ge.parse_fact(fakt, mista)
        ok(f"„{fakt}“: výraz chytí část názvu – bez poznámky se zbytkem", e["notes"] == [], e["notes"])
    e = ge.parse_fact("× 1734 Týniště Dorota", ge.Places({}))
    ok("nejasný sňatek: místo prázdné, text v poznámce, označen k výpisu",
       (e["plac"], e["notes"], e["unclear"]) == ("", ["Týniště Dorota"], True), e)
    e = ge.parse_fact("* 1796 Arbenitz čp. 5/57", ge.Places({}))
    ok("„čp. 5/57“ celé v adrese", (e["plac"], e["addr"]) == ("Arbenitz", "čp. 5/57"), e)
    e = ge.parse_fact("* 1900 Praha-západ", ge.Places({"Praha": {"re": "Prah", "osm": "Praha, Česko"}}))
    ok("„Praha-západ“ nedá místo „západ, Praha“", e["plac"] == "Praha, Česko", e)
    e = ge.parse_fact("* 15. 8. 1899 Neděliště č. 1", ge.Places({}))
    ok("„č. 1“ = číslo domu (ADDR)", (e["plac"], e["addr"]) == ("Neděliště", "čp. 1"), e)
    e = ge.parse_fact("× 1913(?) Praha, Marie Krofová", ge.Places({}))
    ok("„1913(?)“ → 1913 s poznámkou", (e["date"], e["plac"], e["notes"]) == ("1913", "Praha", ["datum čteno nejistě"]), e)
    e = ge.parse_fact("† 11. 10. 1972, 84 let, Holice", ge.Places({}))
    ok("„† 1972, 84 let“: věk se nepřilepí k datu", (e["date"], e["notes"]) == ("11 OCT 1972", ["84 let"]), e)
    ok("„21. (?) 11. 1837“ → 21 NOV 1837", ge.parse_fact("* 21. (?) 11. 1837 Holice", holice)["date"] == "21 NOV 1837")
    e = ge.parse_fact("* 14. února 1890 v Holicích", ge.Places({"Holice": {"re": "Holic"}}))
    ok("datum se jménem měsíce a „v Holicích“ bez poznámky „v“", e["date"] == "14 FEB 1890" and e["notes"] == [], e)
    plac = ge.parse_fact("× 17. 10. 1734 Týniště Dorota", s, ["Dorota Nováková"])["plac"]
    ok("místo sňatku s obcí z mista.json bez jména", plac.startswith("Týniště, okres") and "Dorota" not in plac, plac)


def test_import_bez_argumentu():
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c",
                        f"import sys; sys.argv=['x']; sys.path.insert(0, {TOOLS!r}); import ged_import; print('ok')"],
                       capture_output=True, text=True, encoding="utf-8")
    ok("ged_import jde importovat bez argumentů", r.stdout.strip() == "ok", r.stdout + r.stderr)


if __name__ == "__main__":
    test_linie_bez_roku()
    test_kotva_bez_jmena()
    test_data()
    test_misto_snatku()
    test_ochrana_bez_roku()
    test_soukromi_zijicich()
    test_import_bez_argumentu()
    test_ukazka()
    test_umely()
    test_same_bez_radku()
    test_same_predek_bez_radku()
    test_vystup()
    print(f"\n{sum(vysledky)}/{len(vysledky)} v pořádku")
    sys.exit(0 if all(vysledky) else 1)
