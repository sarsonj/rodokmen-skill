"""Test graf.json pro stránku Důkazy (tools/export_web.py → web/src/data/graf.json).

Založí ukázkový projekt v dočasné složce, přidá k osobám zdroje a slepé cesty a kontroluje vazby, slepé cesty,
cesty ven ze složek (../), chybějící soubor, žijící osobu a kopie obrázků do web/public/graf.
Z kořene repozitáře:
  python3 -I tests/web/test_graf.py skills/rodokmen
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
vysledky = []
DOPLNEK = '''
P[8]["note"] = "Viz stopy/web/strana.html a zdroje/foto.jpg."
P[8]["zdroje"] = ["zdroje/../data/osoby.py", "../data/web.json", "stopy/zapis.txt"]
P[8]["slepe"] = ["Zápis v Holicích 1880 nenalezen", "stopy/zapis.txt: text nesedí na rok 1890"]
P[4]["note"] = "Rodina ví o kovárně."
P[4]["zdroje"] = ["stopy/chybi.txt"]
P[1]["note"] = "Žijící – TAJNE-POZNAMKA, stopy/tajny.txt"
P[1]["slepe"] = ["TAJNE-SLEPA"]
P[1]["zdroje"] = ["stopy/tajny.txt"]
P[3]["y"] = ""   # žijící bez roku: pozná se podle poznámky, ne podle údaje od rodiny
P[3]["note"] = "Od rodiny. Žijící – TAJNE-VNUK, stopy/vnuk.txt"
P[3]["zdroje"] = ["stopy/vnuk.txt"]
P[5]["note"] = "Viz stopy/noviny/vzor_* a `stopy/zapis.txt`."
'''


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:800]}", flush=True)


def main():
    tmp = tempfile.mkdtemp(prefix="graf-")
    projekt = os.path.join(tmp, "p")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(SKILL, "tools", "novy_projekt.py"), projekt, "--ukazka"],
                       capture_output=True, text=True)
    check("ukázkový projekt založen", r.returncode == 0, r.stderr)
    with open(os.path.join(projekt, "data", "osoby.py"), "a", encoding="utf-8") as f:
        f.write(DOPLNEK)
    os.makedirs(os.path.join(projekt, "stopy", "web"), exist_ok=True)
    os.makedirs(os.path.join(projekt, "zdroje"), exist_ok=True)
    shutil.copy(os.path.join(SKILL, "template", "ukazka_zdroje", "ukazka_krest_jan_novak_1890.jpg"),
                os.path.join(projekt, "zdroje", "foto.jpg"))
    for cesta, obsah in (("stopy/zapis.txt", "Zápis z testu: Jan Novák, 1890."),
                         ("stopy/web/strana.html", "<html><script>var x=1;</script><body><p>Ahoj &amp; svět</p></body></html>"),
                         ("stopy/tajny.txt", "TAJNE-SOUBOR"), ("stopy/vnuk.txt", "VNUK-SOUBOR")):
        with open(os.path.join(projekt, cesta), "w", encoding="utf-8") as f:
            f.write(obsah)

    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(projekt, "tools", "export_web.py")],
                       capture_output=True, text=True, cwd=projekt)
    check("export doběhl", r.returncode == 0, r.stderr)
    surovy = open(os.path.join(projekt, "web", "src", "data", "graf.json"), encoding="utf-8").read()
    g = json.loads(surovy)
    docs = {d["id"]: d for d in g["docs"]}
    edges = {(e["p"], e["d"]): e["sure"] for e in g["edges"]}
    persons = {p["id"]: p for p in g["persons"]}

    check("zápis doloženého předka: vazba je jistá", edges.get(("p8", "r:ukazka_krest_jan_novak_1890")) is True, edges)
    check("rodinná poznámka: dokument ze shrnutí bez jistoty",
          docs.get("n:4", {}).get("text") == "Rodina ví o kovárně." and edges.get(("p4", "n:4")) is False)
    check("otec je o generaci výš (p4 → p8)", persons["p4"]["father"] == "p8" and persons["s0"]["side"] is True and persons["s0"]["line"] == 8)
    img = docs.get("f:zdroje/foto.jpg", {}).get("img") or ""
    check("obrázek ze zdroje je zkopírován do web/public/graf",
          img.startswith("/graf/") and os.path.isfile(os.path.join(projekt, "web", "public", img.lstrip("/"))), img)
    check("text souboru jde na web", docs.get("f:stopy/zapis.txt", {}).get("text") == "Zápis z testu: Jan Novák, 1890.")
    check("HTML na web jen jako viditelný text", docs.get("f:stopy/web/strana.html", {}).get("text") == "Ahoj & svět",
          docs.get("f:stopy/web/strana.html"))
    check("chybějící soubor má důvod", docs.get("f:stopy/chybi.txt", {}).get("why") == "soubor chybí")
    check("cesty ven ze složek nejsou dokumenty",
          not any(d["id"].endswith(("osoby.py", "web.json")) for d in g["docs"]) and "P = {" not in surovy)
    check("slepá cesta: vyřazený dokument s důvodem, vazba bez jistoty",
          docs.get("x:8:0", {}).get("rejected") is True and docs["x:8:0"]["why"] == "Zápis v Holicích 1880 nenalezen"
          and edges.get(("p8", "x:8:0")) is False)
    check("slepá cesta s cestou: nadpis je cesta, důvod za dvojtečkou",
          docs.get("x:8:1", {}).get("title") == "stopy/zapis.txt" and docs["x:8:1"]["why"] == "text nesedí na rok 1890")
    check("žijící osoba: jen jméno, roky a bez odkazu", persons["p1"]["name"] == "Petr Novák" and persons["p1"]["slug"] is None
          and persons["p1"]["st"] == "", persons["p1"])
    check("žijící osoba: bez vazeb, bez statementu a bez textu poznámek a souborů",
          not any(e["p"] == "p1" for e in g["edges"]) and "n:1" not in docs and "TAJNE" not in surovy)
    check("žijící bez roku (poznámka „Od rodiny. Žijící…“): jen jméno, bez vazeb a textu",
          persons["p3"]["slug"] is None and persons["p3"]["st"] == "" and not any(e["p"] == "p3" for e in g["edges"])
          and "n:3" not in docs and "f:stopy/vnuk.txt" not in docs and "TAJNE-VNUK" not in surovy and "VNUK-SOUBOR" not in surovy)
    check("glob v poznámce (stopy/noviny/vzor_*) není dokument, zpětný apostrof se odřízne",
          not any("*" in d["id"] or "`" in d["id"] for d in g["docs"]) and ("p5", "f:stopy/zapis.txt") in edges)

    print(f"\n{sum(vysledky)}/{len(vysledky)} v pořádku")
    sys.exit(0 if all(vysledky) else 1)


main()
