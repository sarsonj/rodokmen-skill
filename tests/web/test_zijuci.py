"""Test ochrany žijúcich na webe: tools/zijuci.py, export_web.py (--ochrana=) a kontrola.py --zijuci.

Z koreňa repozitára:
  python3 -I tests/web/test_zijuci.py skills/ck-pedigree
  (Windows: python -I -X utf8 …)
Funkcie zijuci.py skúša priamo na vymyslených dátach; potom postaví projekt s ukážkovými dátami (novy_projekt.py
--ukazka), spustí len export dát (bez Astra a bez siete) v troch režimoch a s preklepom v nastavení.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(SKILL, "tools"))
import zijuci as z   # noqa: E402

PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {str(detail)[-1500:]}"))


ROK = 2026

# ---------- nastavenie ----------
ma("chýbajúce nastavenie = vypnuta", z.nastavenie({}) == ("vypnuta", None))
ma("„plná“ s dĺžňom = plna", z.nastavenie({"ochrana_zijucich": "plná"}) == ("plna", None))
for zle in ("plnaa", None, 5, ["plna"]):
    ma(f"zlé nastavenie {zle!r} = chyba", z.nastavenie({"ochrana_zijucich": zle})[0] is None)

# ---------- „po 2000“ = vtedy ešte žil (audit 008, E9) ----------
for y, cak in (("1955 – po 2000", False), ("1955–2010", True), ("1955 – pred 2000", True), ("* 1955 † po 2000", True)):
    ma(f"y „{y}“: zomrel = {cak}", z.osoba_P(1, {"y": y})[2] is cak, z.osoba_P(1, {"y": y}))
ma("„1955 – po 2000“ je pri plna chránený", ("P", 1) in z.rozbor({1: dict(n="A", y="1955 – po 2000")}, [],
                                                                {"ochrana_zijucich": "plna"}, ROK)["web"])

# ---------- hranice rokov: v roku výročia nevieme, či už bolo (audit 008, E10) ----------
for rn, cak in ((ROK - 17, True), (ROK - 18, True), (ROK - 19, False)):
    ma(f"nar. {rn}: dieťa do 18 = {cak}", (("P", 1) in z.rozbor({1: dict(n="A", y=f"* {rn}")}, [], {}, ROK)["web"]) is cak)
for rn, cak in ((ROK - 99, True), (ROK - 100, True), (ROK - 101, False)):
    ma(f"nar. {rn}: pri plna chránený = {cak}",
       (("P", 1) in z.rozbor({1: dict(n="A", y=f"* {rn}")}, [], {"ochrana_zijucich": "plna"}, ROK)["web"]) is cak)

# ---------- rok narodenia ----------
for text, cak in (("* 1985", [1985]), ("* 3. 5. 2015 Nitra", [2015]), ("* asi 1700–1715", [1715]),
                  ("svedok 1770, × 1781", []), ("(1865–1920)", [1865]), ("(1926)", [])):
    ma(f"roky narodenia „{text}“ = {cak}", z.roky_narodenia(text) == cak, z.roky_narodenia(text))


def jeden(n, t="", rezim="vypnuta", P=None):
    return z.rozbor(P or {1: dict(n="A", y="* 1968")}, [dict(k=1, n=n, t=t)], {"ochrana_zijucich": rezim}, ROK)


ma("dieťa „(* 2015)“ chránené aj pri vypnutej", ("S", 0) in jeden("Ján (* 2015)")["web"])
ma("dieťa, ktoré zomrelo, nie je chránené", not jeden("Mária (* 2012 † 2013)")["web"])
ma("„svedok 2015“ nie je rok narodenia (bez roku → výpis „môže byť dieťa“)",
   not jeden("Jozef (svedok 2015)")["web"] and jeden("Jozef (svedok 2015)")["deti_bez_roku"])
ma("skupina „X (* 1766) a Y (2010)“: rok bez znaku = nejasné", jeden("X (* 1766) a Y (2010)")["nejasne"])
ma("bočný „(* 1990)“ chránený len pri plna", ("S", 0) in jeden("Eva (* 1990)", rezim="plna")["web"]
   and not jeden("Eva (* 1990)", rezim="vyberova")["web"] and not jeden("Eva (* 1990)")["web"])
ma("značka „Žijúci…“ chránená pri vyberova, nie pri vypnuta",
   ("S", 0) in jeden("Karol (* 1950)", "Žijúci – brat.", "vyberova")["web"]
   and not jeden("Karol (* 1950)", "Žijúci – brat.")["web"])
P = {1: dict(n="A", y="* 1968"), 2: dict(n="B", y="1920-2005"), 3: dict(n="C", y="1940", f=["† ?"]),
     4: dict(n="D", y="* 1955", note="Celé údaje – súhlas D, 8. 12. 2026"), 5: dict(n="E", y="1950 † 1990")}
r = z.rozbor(P, [], {"ochrana_zijucich": "plna"}, ROK)
ma("plna: nar. 1968 chránený, „1920-2005“ zomrel, výnimka „Celé údaje“ nie, „1950 † 1990“ nie",
   r["web"] == {("P", 1)}, r["web"])
ma("„† ?“ pri nar. 1940 = nejasné", any(p.startswith("3 ") for p, _ in r["nejasne"]), r["nejasne"])
ma("vypnuta + poznámka „len základné údaje“ = upozornenie",
   z.rozbor({1: dict(n="A", y="* 1968", note="Žijúci – len základné údaje.")}, [], {}, ROK)["znacka_klame"])

# ---------- ocisti_web ----------
P = {1: dict(n="Ján Test", y="* 1980", f=["* 1. 2. 1980 Nitra"], r=["a"], note="Celé údaje – súhlas Ján, 8. 12. 2026"),
     2: dict(n="Otec Test", y="1950–2010", f=["* 1950", "† 2010"], r=["a", "b"]),
     3: dict(n="Mama Test", y="* 1955", f=["* 3. 3. 1955 Levice"], r=["c"], souhrn="Učiteľka.")}
S = [dict(k=1, n="Ema Test (* 5. 6. 2015 Nitra)", t="Dcéra, chodí do školy.", r=["d"]),
     dict(k=1, n="Karol Test (* 1990)", t="Žijúci – brat.", r=["b"])]
docs = [dict(img="f1", osoby=[3]), dict(img="f2", osoby=[2, 3])]
recs = {k: {} for k in "abcd"}
recs["b"] = dict(date="3. 5. 1890")   # starý zápis citovaný chránenou aj nechránenou osobou
P2, S2, d2, r2, sp = z.ocisti_web(P, S, docs, recs, [], {}, rok=ROK)
ma("vypnuta: dieťa „Ema Test (* 2015)“ bez textu a zápisu, ostatní celí",
   S2[0] == dict(k=1, n="Ema Test (* 2015)", t="", r=[]) and S2[1] is S[1] and P2[3] is P[3], (S2, P2[3]))
ma("vypnuta: zápis len dieťaťa vypadne", sorted(r2) == ["a", "b", "c"], sorted(r2))
P2, S2, d2, r2, sp = z.ocisti_web(P, S, docs, recs, [], {"ochrana_zijucich": "plna"}, rok=ROK)
ma("plna: Mama len meno a rok, bez zhrnutia a zápisov", P2[3] == dict(n="Mama Test", y="* 1955", f=[]), P2[3])
ma("plna: výnimka „Celé údaje – súhlas“ ostáva celá", P2[1] is P[1])
ma("plna: zápisy len chránených (c, d) vypadnú, spoločný (b) ostáva", sorted(r2) == ["a", "b"], sorted(r2))
# zápis z posledných 100 rokov (alebo bez roku) citovaný chránenou osobou spolu s inou: krst žijúceho pri rodičoch
P_sp = {1: dict(n="Ján Test", y="* 1980", r=["krst80", "stary", "bezroku"]),
        2: dict(n="Otec Test", y="1950–2010", r=["krst80", "stary", "bezroku", "otcov"])}
recs_sp = dict(krst80=dict(date="1. 2. 1980"), stary=dict(date="1850"), bezroku=dict(date=""), otcov=dict(date="1950"))
_, _, _, r_sp, sp_sp = z.ocisti_web(P_sp, [], [], recs_sp, [dict(zaznamy=["krst80"])], {"ochrana_zijucich": "plna"}, rok=ROK)
ma("plna: krst žijúceho citovaný aj pri otcovi a v hypotéze vypadne, starý spoločný a otcov vlastný ostanú",
   sorted(r_sp) == ["otcov", "stary"] and sp_sp["zapisy_spolocne"] == ["bezroku", "krst80"], (sorted(r_sp), sp_sp))
_, _, _, r_sp, _ = z.ocisti_web(P_sp, [], [], recs_sp, [], {}, rok=ROK)
ma("vypnuta: spoločné zápisy ostávajú", sorted(r_sp) == sorted(recs_sp), sorted(r_sp))

# ---------- priamy predok bez rozpoznaného roku (plna) ----------
def plna(P, S=()):
    return z.rozbor(P, list(S), {"ochrana_zijucich": "plna"}, ROK)


for popis, osoba in (("y prázdne", dict(n="M", y="")),
                     ("fakt „* Chrudim, 12. 3. 1955“", dict(n="M", y="", f=["* Chrudim, 12. 3. 1955"])),
                     ("fakt „narodená 12. marca 1955“", dict(n="M", y="", f=["narodená 12. marca 1955 v Nitre"])),
                     ("fakt „* (krst) 5. 6. 1955“", dict(n="M", y="", f=["* (krst) 5. 6. 1955"])),
                     ("y „nar. 1955“", dict(n="M", y="nar. 1955")),
                     ("y „1955 Chrudim“", dict(n="M", y="1955 Chrudim"))):
    r = plna({1: dict(n="A", y="* 1980"), 3: dict(osoba, note="Po rozvode žije sama.")})
    ma(f"plna: matka osoby nar. 1980, {popis} = chránená", ("P", 3) in r["web"], r)
r = plna({1: dict(n="A", y="* 1980"), 3: dict(n="M", y="")})
ma("plna: osoba bez roku je aj v „nejasné“", any(p.startswith("3 ") for p, _ in r["nejasne"]), r["nejasne"])
r = plna({1: dict(n="A", y="1850–1920"), 2: dict(n="O", y=""), 5: dict(n="B", y="", f=["× 12. 5. 1790 Holice"])})
ma("plna: predok bez roku, potomok nar. 1850 / vlastný sobáš 1790 = nechránený", not r["web"], r["web"])
r = plna({1: dict(n="A", y=""), 2: dict(n="O", y="")})
ma("plna: žiadny rok v celej línii = chránení obaja", r["web"] == {("P", 1), ("P", 2)}, r["web"])
r = plna({1: dict(n="A", y="* 1980"), 3: dict(n="M", y="", note="Celé údaje – súhlas M, 1. 1. 2026")})
ma("plna: bez roku s výnimkou „Celé údaje“ = nechránená", ("P", 3) not in r["web"])
r = plna({1: dict(n="A", y="* 1980"), 3: dict(n="M", y="", f=["† 2015 Nitra"])})
ma("plna: bez roku narodenia, ale s úmrtím = nechránená", ("P", 3) not in r["web"])
r = z.rozbor({1: dict(n="A", y="* 1980"), 3: dict(n="M", y="")}, [], {"ochrana_zijucich": "vyberova"}, ROK)
ma("vyberova: osoba bez roku a bez značky sa nechráni", not r["web"])
r = z.rozbor({1: dict(n="A", y="1850–1920"), 6: dict(n="X", y="")}, [], {"ochrana_zijucich": "plna"}, ROK, {6: 2})
ma("plna: alias SAME bez roku sa odhadne podľa potomka", not r["web"], r["web"])

# ---------- „†“ patrí inej osobe ----------
ma("plna: „X (* 1985) a Y (* 1950, † 2010)“ = chránené (žije X)",
   ("S", 0) in jeden("Jana Nováková (* 1985) a Eva Nováková (* 1950, † 2010)", rezim="plna")["web"])
ma("plna: „* 1956 Holice; manžel † 2019“ = chránená",
   ("S", 0) in jeden("Hana Nováková, sestra (2)", "* 1956 Holice; manžel † 2019", "plna")["web"])
ma("plna: „(* 1956)“ + text „vdova, manžel † 2019“ = chránená",
   ("S", 0) in jeden("Hana Nováková (* 1956)", "vdova, manžel † 2019", "plna")["web"])
ma("plna: „* 1956 Holice, † 2019 Praha“ = zomrela", ("S", 0) not in jeden("Hana, sestra (2)", "* 1956 Holice, † 2019 Praha", "plna")["web"])
ma("plna: „(* 1956)“ + text „† 2019 Praha“ = zomrela", ("S", 0) not in jeden("Hana (* 1956)", "† 2019 Praha", "plna")["web"])
ma("plna: „(1956–2019)“ = zomrela", ("S", 0) not in jeden("Hana (1956–2019)", rezim="plna")["web"])
ma("plna: „Hana † 2019 (* 1956)“ = zomrela", ("S", 0) not in jeden("Hana † 2019 (* 1956)", rezim="plna")["web"])
ma("plna: obe osoby záznamu zomreli = nechránené",
   ("S", 0) not in jeden("Ján (* 1950, † 2010) a Eva (1952–2015)", rezim="plna")["web"])
r = plna({1: dict(n="A", y="* 1950", f=["† manžel Karel 1999"])})
ma("plna: fakt „† manžel Karel 1999“ nie je úmrtie osoby", ("P", 1) in r["web"], r)
r = plna({1: dict(n="A", y="* 1950", f=["† 12. 3. 2021 Nitra"])})
ma("plna: fakt „† 12. 3. 2021 Nitra“ je úmrtie osoby", not r["web"], r)

ma("plna: fotka len s chránenou osobou vypadne, spoločná ostáva",
   [d["img"] for d in d2] == ["f2"] and sp["fotky"] == ["f1"], (d2, sp))
ma("pôvodné dáta sa nemenia", P[3]["souhrn"] == "Učiteľka." and S[0]["t"] and P[3]["r"] == ["c"])
try:
    z.ocisti_web(P, S, docs, recs, [], {"ochrana_zijucich": "plnaa"})
    ma("zlé nastavenie: ocisti_web zlyhá", False)
except ValueError:
    ma("zlé nastavenie: ocisti_web zlyhá", True)

# ---------- výskyty mien vo voľnom texte ----------
tmp = tempfile.mkdtemp(prefix="zijuci_")
os.makedirs(os.path.join(tmp, "data"))
open(os.path.join(tmp, "data", "research_log.md"), "w", encoding="utf-8").write("| 1 | Mama Test, * 3. 3. 1955 |\n")
v = z.vyskyty_mien(tmp, P, S, {("P", 3)}, issues=[("Kto bol otec Mama Test?", "")])
ma("výskyty mena chránenej osoby: denník a ISSUES", v and "data/research_log.md" in v[0][1] and "ISSUES" in v[0][1], v)
shutil.rmtree(tmp, ignore_errors=True)

# ---------- projekt s ukážkovými dátami ----------
tmp = tempfile.mkdtemp(prefix="zijuci_web_")
d = os.path.join(tmp, "projekt")
try:
    subprocess.run(PY + [os.path.join(SKILL, "tools", "novy_projekt.py"), d, "--ukazka"], capture_output=True, check=True)
    web_json = os.path.join(d, "data", "web.json")
    cfg = json.load(open(web_json, encoding="utf-8"))
    site_path = os.path.join(d, "web", "src", "data", "site.json")

    def export(*args):
        r = subprocess.run(PY + [os.path.join(d, "tools", "export_web.py"), *args], capture_output=True, text=True,
                           encoding="utf-8")
        return r, (json.load(open(site_path, encoding="utf-8")) if r.returncode == 0 else None)

    ma("nový projekt má v šablóne plnú ochranu", cfg.pop("ochrana_zijucich", None) == "plna")
    json.dump(cfg, open(web_json, "w", encoding="utf-8"), ensure_ascii=False)
    r, bez = export()
    ma("ukážka bez nastavenia: export prebehne", r.returncode == 0, r.stdout + r.stderr)
    json.dump(dict(cfg, ochrana_zijucich="vypnuta"), open(web_json, "w", encoding="utf-8"), ensure_ascii=False)
    r, vyp = export()
    ma("vypnuta = bez nastavenia (osoby, rodiny, zápisy rovnaké)",
       all(bez[k] == vyp[k] for k in ("people", "families", "records", "places", "docs")))
    # obrázok, ktorý už na web nepatrí (zápis alebo fotka zmazaná z dát, chránená osoba), export z web/public zmaže
    pub = os.path.join(d, "web", "public")
    platny = next(f for f in sorted(os.listdir(os.path.join(pub, "img"))) if f.endswith(".jpg"))
    for sub in ("img", "zdroje"):
        open(os.path.join(pub, sub, "stara_fotka_zijuceho.jpg"), "wb").write(b"x")
    r, _ = export()
    ma("export zmaže obrázky, ktoré už nie sú v dátach (img aj zdroje), platné nechá",
       not os.path.exists(os.path.join(pub, "img", "stara_fotka_zijuceho.jpg"))
       and not os.path.exists(os.path.join(pub, "zdroje", "stara_fotka_zijuceho.jpg"))
       and os.path.exists(os.path.join(pub, "img", platny)) and "zmazané obrázky" in r.stdout, r.stdout)
    r, _ = export("--ochrana", "plna")
    ma("„--ochrana plna“ s medzerou = chyba, nie tiché ignorovanie", r.returncode != 0 and "--ochrana=" in (r.stdout + r.stderr),
       r.stdout + r.stderr)
    jeden_ = next(p for p in vyp["people"].values() if p["k"] == 1)
    ma("vypnuta: žijúci s celými faktami", jeden_["facts"] == ["* 1980 Pardubice"], jeden_["facts"])
    r, pln = export("--ochrana=plna")
    chr_ = {p["k"]: p for p in pln["people"].values() if p["k"] in (1, 2, 3)}
    ma("--ochrana=plna: osoby 1–3 bez faktov, len rok", all(p["facts"] == [] and p["y"].startswith("* ") for p in chr_.values())
       and "ochrana žijúcich (plna)" in r.stdout, (chr_, r.stdout))
    ma("--ochrana=plna: zomrelí (4–7) celí", all(p["facts"] for p in pln["people"].values() if 4 <= p["k"] <= 7))
    ma("--ochrana=plna: sobáš rodičov osoby 1 skrytý", all(f["marriage"] == [] for f in pln["families"].values()
                                                          if f["child"] == jeden_["slug"]))
    osoby = os.path.join(d, "data", "osoby.py")
    open(osoby, "a", encoding="utf-8").write('\nSIDE.append(dict(k=1, n="Ema Nováková (* 3. 5. 2015 Pardubice)", '
                                             't="Dcéra Petra.", r=[]))\n')
    r, vyp = export()
    ema = [s for p in vyp["people"].values() for s in p["side"] if s["name"].startswith("Ema")]
    ma("vypnuta: dieťa do 18 rokov len „Meno (* rok)“", ema == [dict(name="Ema Nováková (* 2015)", text="", records=[])], ema)
    # otvorený web (audit 008, N11): nasadiť sa dá len s plnou ochranou
    otv = dict(cfg, prihlaseni=dict(otevreny=True))
    for rez, args, smie in ((None, (), False), ("vypnuta", (), False), ("vyberova", (), False), ("plna", (), True),
                            ("plna", ("--ochrana=vypnuta",), False), (None, ("--ochrana=plna",), True)):
        json.dump(dict(otv, **({"ochrana_zijucich": rez} if rez else {})), open(web_json, "w", encoding="utf-8"),
                  ensure_ascii=False)
        r, _ = export("--nasazeni", *args)
        ma(f"otvorený web, ochrana {rez} {args}: nasadenie {'prejde' if smie else 'skončí chybou'}",
           (r.returncode == 0) is smie and (smie or "otvorený komukoľvek" in r.stderr), r.stdout + r.stderr)
    json.dump(otv, open(web_json, "w", encoding="utf-8"), ensure_ascii=False)
    r, _ = export()
    ma("otvorený web bez ochrany: miestny náhľad ide", r.returncode == 0, r.stdout + r.stderr)
    r = subprocess.run(PY + [os.path.join(d, "tools", "kontrola.py")], capture_output=True, text=True, encoding="utf-8")
    ma("kontrola upozorní na otvorený web bez ochrany", "otvorený komukoľvek" in r.stdout, r.stdout[-800:])
    json.dump(cfg, open(web_json, "w", encoding="utf-8"), ensure_ascii=False)
    r, _ = export("--nasazeni")
    ma("web s rodinnou otázkou a vypnutou ochranou sa dá nasadiť", r.returncode == 0, r.stdout + r.stderr)
    json.dump(dict(cfg, ochrana_zijucich="plnaa"), open(web_json, "w", encoding="utf-8"), ensure_ascii=False)
    r, _ = export()
    ma("preklep v nastavení: export sa zastaví", r.returncode != 0 and "ochrana_zijucich" in (r.stdout + r.stderr),
       r.stdout + r.stderr)
    r = subprocess.run(PY + [os.path.join(d, "tools", "kontrola.py"), "--zijuci"], capture_output=True, text=True,
                       encoding="utf-8")
    ma("kontrola --zijuci: preklep = CHYBA", r.returncode == 1 and "ochrana_zijucich" in r.stdout, r.stdout[-800:])
    json.dump(dict(cfg, ochrana_zijucich="plna"), open(web_json, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run(PY + [os.path.join(d, "tools", "kontrola.py"), "--zijuci"], capture_output=True, text=True,
                       encoding="utf-8")
    ma("kontrola --zijuci: zoznam chránených a dieťa", "chránený: 1 Petr Novák" in r.stdout and "dieťa do 18" in r.stdout,
       r.stdout[-1500:])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)}/{len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
