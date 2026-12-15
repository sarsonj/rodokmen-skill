"""Test webových doplnkov ck-pedigree: vitalne.py, cisty_text.py, viac odpovedí na rodinnú otázku a .htaccess.

Z koreňa repozitára:
  python3 -I tests/web/test_ck_web.py skills/ck-pedigree
  (Windows: python -I -X utf8 …)
Postaví projekt s ukážkovými dátami (novy_projekt.py --ukazka), spustí len export dát (tools/export_web.py,
bez Astra a bez siete) a skontroluje výstupy. Funkcie vitalne() a cisti() skúša priamo.
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(SKILL, "tools"))
from vitalne import vitalne                      # noqa: E402
from cisty_text import cisti, cisti_prepis, nacitaj_mena   # noqa: E402

PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {str(detail)[-1500:]}"))


# ---------- vitalne ----------
p = {"n": "Jan Novák", "f": ["* 12. 3. 1850 Holice č. 12, syn Josefa Nováka", "kovář v Holicích",
                             "× 4. 5. 1875 Holice Anna Pokorná", "† 1. 2. 1900 Holice (50 let)"]}
top, details = vitalne(p, 8, {8: p})
ma("vitalne: hore narodenie, sobáš a úmrtie", any(x.startswith("* 12. 3. 1850 Holice") for x in top)
   and any(x.startswith("× 4. 5. 1875") for x in top) and any(x.startswith("† 1. 2. 1900 Holice") for x in top), top)
ma("vitalne: ostatné do podrobností", any("kovář" in x for x in details), details)
p2 = dict(p, hore=["* 1850 Holice"])
ma("vitalne: ručná oprava poľom hore=[…]", vitalne(p2, 8, {8: p2})[0] == ["* 1850 Holice"], vitalne(p2, 8, {8: p2})[0])
# české aj slovenské fakty; horná časť sa ukáže po slovensky
p3 = {"n": "Ján Novák", "f": ["narodený 12. 3. 1850 Zvolen", "zosobášený 4. 5. 1875 Zvolen Anna Nová",
                              "zomrel medzi 1900 a 1902 Zvolen"]}
top = vitalne(p3, 8, {8: p3})[0]
ma("vitalne: slovenské narodený / zosobášený / medzi", top == ["* 12. 3. 1850 Zvolen", "× 4. 5. 1875 Zvolen",
                                                               "† medzi 1900 a 1902 Zvolen"], top)
p4 = {"n": "Jan Novák", "f": ["pokřtěn 12. 3. 1850 Holice", "pohřbena před 1900 Holice"]}
top = vitalne(p4, 8, {8: p4})[0]
ma("vitalne: české pokřtěn / pohřbena před → pokrstený / pochovaná pred", top == ["pokrstený 12. 3. 1850 Holice",
                                                                             "pochovaná pred 1900 Holice"], top)
p5 = {"n": "Jan Novák", "f": ["× 12. 5. 1811 nebo 13. 5. 1811 Holice", "Pokřtěna kolem 1750 Holice"]}
top = vitalne(p5, 8, {8: p5})[0]
ma("vitalne: kolem / nebo → okolo / alebo", top == ["Pokrstená okolo 1750 Holice", "× 12. 5. 1811 alebo 13. 5. 1811 Holice"], top)
for vstup, cak in ((["narodená najskôr 1850 zo Zvolena"], ["* najskôr 1850 Zvolena"]),
                   (["nar. nejdříve 1850 ze Zvolena"], ["* najskôr 1850 Zvolena"]),
                   (["azda * 1850 Zvolen"], ["* 1850 Zvolen (?)"]), (["snad * 1850 Holice"], ["* 1850 Holice (?)"]),
                   (["* 1850 Holice (dnešná Ves)"], ["* 1850 Holice (dnešná Ves)"]),
                   (["* 1850 Holice (dnešní Ves)"], ["* 1850 Holice (dnešní Ves)"])):
    px = {"n": "X", "f": vstup}
    ma(f"vitalne: {vstup[0]}", vitalne(px, 8, {8: px})[0] == cak, vitalne(px, 8, {8: px})[0])

# ---------- cisty_text ----------
nacitaj_mena({8: {"n": "Jan Novák"}}, [], ["Holice"])
t = cisti("Zapsáno na pokyn uživatele 12. 11. 2026. OPRAVA 5. 5. 2026 (deník #12): Jan NOVÁK (8) byl kovář "
          "v Holicích (čteno mnou 3. 4. 2026); stav prob.")
ma("cisti: bez pracovných stôp", all(x not in t for x in ("#12", "pokyn", "čteno mnou", "OPRAVA", "(8)", "2026")), t)
ma("cisti: VEĽKÉ vlastné meno → Novák, žargón prob → pravdepodobne", "Jan Novák byl kovář" in t and "pravdepodobn" in t, t)
t = cisti("Zapísané na pokyn používateľa 12. 11. 2026. OPRAVA 5. 5. 2026 (denník #12): Jan NOVÁK (8) bol kováč "
          "vo Zvolene (čítané mnou 3. 4. 2026); stav prob.")
ma("cisti: slovenské stopy práce", t == "Jan Novák bol kováč vo Zvolene; stotožnenie pravdepodobné.", t)
for cz, sk in (("OVĚŘENO MNOU: Jan byl kovář.", "OVERENÉ MNOU: Jan bol kováč."),
               ("DOPLNĚNO 3. 4. 2026: Jan byl kovář.", "DOPLNENÉ 3. 4. 2026: Jan bol kováč."),
               ("NOVĚ 3. 4. 2026: Jan byl kovář.", "NOVÉ 3. 4. 2026: Jan bol kováč."),
               ("ROZHODNUTO 3. 4. 2026: Jan byl kovář.", "ROZHODNUTÉ 3. 4. 2026: Jan bol kováč."),
               ("ZNOVU ČTENO 3. 4. 2026: Jan byl kovář.", "ZNOVU ČÍTANÉ 3. 4. 2026: Jan bol kováč."),
               ("ONLINE HLEDÁNÍ 3. 4. 2026: Jan byl kovář.", "ONLINE HĽADANIE 3. 4. 2026: Jan bol kováč."),
               ("UPOZORNĚNÍ: Jan byl kovář.", "UPOZORNENIE: Jan bol kováč."),
               ("Jan byl kovář (čteno mnou 3. 4. 2026, deník #1016).", "Jan bol kováč (čítané mnou 3. 4. 2026, denník #1016)."),
               ("Zapsáno na pokyn uživatele 12. 11. 2026. Jan byl kovář.", "Zapísané po schválení používateľom 3. 4. 2026. Jan bol kováč.")):
    ma(f"cisti: {sk[:28]} / {cz[:28]}", cisti(cz) == "Jan byl kovář." and cisti(sk) == "Jan bol kováč.", (cisti(cz), cisti(sk)))
# audit 008, D9: dátum udalosti z rokov 2020–2039 ostáva, dátum práce mizne
for vstup, cakam in (("† 12. 3. 2021 Nitra", "† 12. 3. 2021 Nitra"),
                     ("Zomrela 3. 1. 2024 v nemocnici.", "Zomrela 3. 1. 2024 v nemocnici."),
                     ("Narodený v Nitre 5. 5. 2020.", "Narodený v Nitre 5. 5. 2020."),
                     ("* 2. 2. 2022 Bratislava (čítané mnou 5. 12. 2026)", "* 2. 2. 2022 Bratislava"),
                     ("† 12. 3. 2021 Nitra; zapísané 4. 12. 2026", "† 12. 3. 2021 Nitra;"),
                     ("Úmrtie doložené 5. 12. 2026.", "Úmrtie doložené."),
                     ("Krst nájdený 3. 12. 2026 v knihe.", "Krst nájdený v knihe."),
                     ("Sobáš overený (5. 12. 2026).", "Sobáš overený."),
                     ("Zomrel vo veku (8) rokov.", "Zomrel vo veku (8) rokov.")):
    ma(f"cisti: „{vstup}“ → „{cakam}“", cisti(vstup) == cakam, cisti(vstup))
ma("cisti_prepis: dátum úmrtia ostáva, dátum čítania mizne",
   cisti_prepis("zomrela 3. 1. 2024 [čítané v zoome 5. 12. 2026]") == "zomrela 3. 1. 2024",
   cisti_prepis("zomrela 3. 1. 2024 [čítané v zoome 5. 12. 2026]"))
t = cisti("Jan bol kováč (zapísané po schválení používateľom). Kováčom bol aj jeho otec.")
ma("cisti: slovenská poznámka o zápise v zátvorke uprostred textu", t == "Jan bol kováč. Kováčom bol aj jeho otec.", t)
t = cisti("Jan bol kováč – čítané mnou pri zväčšení prehliadača (nočný beh 22.→23. 11. 2026, denník #1328). „Anno 1819“")
ma("cisti: „čítané mnou pri …“ nezje citát za vetou", t == "Jan bol kováč. „Anno 1819“", t)
t = cisti("Jan bol kováč, čaká na rozhodnutie používateľa.")
ma("cisti: čaká na rozhodnutie používateľa → nerozhodnuté", t == "Jan bol kováč, nerozhodnuté.", t)
for cz, sk in (("Joannes – čteno mnou (noční běh 22.→23. 11. 2026, deník #1336). Baptizatus",
                "Joannes – čítané mnou (nočný beh 22.→23. 11. 2026, denník #1336). Baptizatus"),
               ("Joannes, filius Josephi; viz deník č. 12", "Joannes, filius Josephi; pozri denník č. 12"),
               ("Joannes (jak jsem se domníval v deníku #12)", "Joannes (ako som sa domnieval v denníku #12)"),
               ("DOPLNĚNO 3. 4. 2026: Joannes", "DOPLNENÉ 3. 4. 2026: Joannes"),
               ("OVĚŘENO 3. 4. 2026: Joannes", "OVERENÉ 3. 4. 2026: Joannes")):
    ma(f"cisti_prepis: {sk[:34]} / {cz[:34]}", cisti_prepis(cz) == cisti_prepis(sk) and "#" not in cisti_prepis(sk)
       and "2026" not in cisti_prepis(sk) and cisti_prepis(sk).startswith("Joannes"), (cisti_prepis(cz), cisti_prepis(sk)))

# ---------- export_web: roky, vzťah, zástupný rodič ----------
import export_web   # noqa: E402
for vstup, cak in (("? – před 1743", "† pred 1743"), ("? – pred 1743", "† pred 1743"),
                   ("1701 – před 1750", "1701–?"), ("1701 – pred 1750", "1701–?"), ("1701 – 1750", "1701–1750"),
                   ("– po 1921", "žil 1921")):
    ma(f"export_web.years({vstup!r})", export_web.years(vstup) == cak, export_web.years(vstup))
ma("export_web.relation: slovenské vzťahy", [export_web.relation(k) for k in (1, 2, 3, 4, 5, 8, 64, 65)] ==
   ["východisková osoba rodokmeňa", "otec", "matka", "dedo", "babka", "pradedo", "predok v 6. generácii (prapraprapradedo)",
    "predkyňa v 6. generácii (praprapraprababka)"],
   [export_web.relation(k) for k in (1, 2, 3, 4, 5, 8, 64, 65)])
ma("export_web.placeholder: otec neuveden / neuvedený, matka neuvedena / neuvedená",
   all(export_web.placeholder({"n": n}) for n in ("otec neuveden", "otec neuvedený", "matka neuvedena", "matka neuvedená", "?"))
   and not export_web.placeholder({"n": "Jan Novák"}))
ma("cisti: rok v zátvorke zostane", "(1850)" in cisti("Narodil se v Holicích (1850)."), cisti("Narodil se v Holicích (1850)."))
ma("cisti_prepis: latinčina a čísla nedotknuté", cisti_prepis("Baptizatus est (12) Joannes, filius Josephi") ==
   "Baptizatus est (12) Joannes, filius Josephi")

# ---------- export: viac odpovedí, .htaccess, nové polia ----------
tmp = tempfile.mkdtemp(prefix="ck_web_")
try:
    d = os.path.join(tmp, "p")
    subprocess.run(PY + [os.path.join(SKILL, "tools", "novy_projekt.py"), d, "--ukazka"], capture_output=True, check=True)
    wp = os.path.join(d, "data", "web.json")
    web = json.load(open(wp, encoding="utf-8"))
    web.setdefault("prihlaseni", {}).update(otazka="Jak se jmenoval pes?", odpoved=["Alík", "pes Alik", "ALIK"])
    json.dump(web, open(wp, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run(PY + [os.path.join(d, "tools", "export_web.py"), "--nasazeni"], capture_output=True, text=True)
    ma("export s viacerými odpoveďami prebehne", r.returncode == 0, r.stdout + r.stderr)
    otisky = [hashlib.sha256(("rodokmen:" + a).encode()).hexdigest() for a in ("alik", "pesalik")]
    ht = open(os.path.join(d, "web", "public", ".htaccess"), encoding="utf-8").read()
    ma(".htaccess: obe odpovede (ALIK = alik bez duplicity)", all(o in ht for o in otisky) and ht.count("|") >= 1
       and "R=401" in ht, ht)
    brana = open(os.path.join(d, "web", "netlify", "edge-functions", "brana.js"), encoding="utf-8").read()
    ma("Netlify brána: HASHES so zoznamom", json.dumps(otisky) in brana, brana[:300])
    nginx = open(os.path.join(d, "web", "nginx.conf"), encoding="utf-8").read()
    ma("nginx: dva riadky otiskov", all(f'"{o}" 1;' in nginx for o in otisky), nginx[:500])
    worker = open(os.path.join(d, "web", "cloudflare", "worker.js"), encoding="utf-8").read()
    ma("Cloudflare brána: HASHES so zoznamom, web nie je otvorený", json.dumps(otisky) in worker
       and "const OTEVRENY = false" in worker, worker[:400])
    sab = os.path.join(d, "web", "cloudflare", "worker.sablona.js")       # starší projekt: šablóna s jednou odpoveďou
    stara = open(sab, encoding="utf-8").read().replace("const HASHES = {{HASHES}};", "const HASH = '{{HASH}}';")
    open(sab, "w", encoding="utf-8").write(stara)
    subprocess.run(PY + [os.path.join(d, "tools", "export_web.py")], capture_output=True, text=True)
    worker = open(os.path.join(d, "web", "cloudflare", "worker.js"), encoding="utf-8").read()
    ma("starší šablóna Cloudflare dostane prvú odpoveď", f"const HASH = '{otisky[0]}';" in worker, worker[:300])
    site = json.load(open(os.path.join(d, "web", "src", "data", "site.json"), encoding="utf-8"))
    osoba = site["people"][site["root"]]
    ma("site.json: osoba má top, summary, details, cz, variants",
       all(k in osoba for k in ("top", "summary", "details", "cz", "variants")), list(osoba)[:30])
    ma("site.json: rod má desc a more", all("more" in l for l in site["lines"].values()))
    ma("site.json: slovenský stav a druh zápisu", any(o["status"] == "doložené matrikou" for o in site["people"].values())
       and all(r["kindName"] in ("krst / narodenie", "sobáš", "úmrtie", "register", "sčítanie ľudu", "iný prameň")
               for r in site["records"]), [o["status"] for o in site["people"].values()][:5])
    op = os.path.join(d, "data", "osoby.py")       # alias (SAME): fakt „TÁŽ OSOBA“ / „TÁ ISTÁ OSOBA“ sa na webe vynechá
    with open(op, "a", encoding="utf-8") as f:
        f.write('\nP[8]["f"] = P[8]["f"] + ["TÁŽ OSOBA jako č. 4096", "TÁ ISTÁ OSOBA ako č. 4097"]\n'
                'SAME[4096] = 8\nSAME[4097] = 8\nP[9]["y"] = "? – pred 1743"\nP[10]["y"] = "? – před 1744"\n')
    r = subprocess.run(PY + [os.path.join(d, "tools", "export_web.py")], capture_output=True, text=True)
    site = json.load(open(os.path.join(d, "web", "src", "data", "site.json"), encoding="utf-8"))
    fakty = next(o for o in site["people"].values() if o["k"] == 8)["facts"]
    roky = {o["k"]: o["years"] for o in site["people"].values()}
    vejar = open(os.path.join(d, "web", "src", "generated", "fan.svg"), encoding="utf-8").read()
    ma("roky „pred“ aj „před“ → „† pred …“ na webe aj vo vejári", roky.get(9) == "† pred 1743" and roky.get(10) == "† pred 1744"
       and "† pred 1743" in vejar and "† pred 1744" in vejar, (roky.get(9), roky.get(10)))
    ma("alias: TÁŽ OSOBA aj TÁ ISTÁ OSOBA vynechané", r.returncode == 0 and not any("OSOBA" in x for x in fakty),
       (r.stdout + r.stderr)[-500:] + str(fakty))
    web["prihlaseni"]["odpoved"] = ["", "  "]
    json.dump(web, open(wp, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run(PY + [os.path.join(d, "tools", "export_web.py"), "--nasazeni"], capture_output=True, text=True)
    ma("--nasazeni s prázdnym zoznamom odpovedí → chyba (web by bol otvorený)", r.returncode != 0
       and "nie je odpoveď" in (r.stdout + r.stderr), r.stdout + r.stderr)
    web["prihlaseni"]["odpoved"] = ""
    web["prihlaseni"]["otevreny"] = True
    json.dump(web, open(wp, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run(PY + [os.path.join(d, "tools", "export_web.py")], capture_output=True, text=True)
    ma("otvorený web: .htaccess sa zmaže", r.returncode == 0 and not os.path.exists(os.path.join(d, "web", "public", ".htaccess")),
       r.stdout + r.stderr)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} v poriadku")
sys.exit(0 if all(VYSLEDKY) else 1)
