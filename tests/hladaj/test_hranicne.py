#!/usr/bin/env python3
"""Hraničné prípady pre tools/hladaj.py (ck-pedigree) – dotaz, text, okno a položky, súbory, osoby.py, výstup.

Všetky osoby, obce a knihy sú VYMYSLENÉ. Každá skupina si založí dočasný projekt s kópiou hladaj.py a spúšťa
nástroj ako používateľ. Nič nesťahuje, nič mimo dočasného priečinka nemení.

Z koreňa repozitára ck-pedigree:
  python3 -I tests/hladaj/test_hranicne.py skills/ck-pedigree/tools      (Windows: python -I -X utf8 …)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata

TOOLS = os.path.abspath(sys.argv[1])
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []
NFD = lambda s: unicodedata.normalize("NFD", s)  # noqa: E731


def ma(nazov, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazov + ("" if ok else f"\n    {detail[:2500]}"))


def zapis(tmp, cesta, obsah):
    p = os.path.join(tmp, cesta)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb" if isinstance(obsah, bytes) else "w", **({} if isinstance(obsah, bytes) else
                                                              {"encoding": "utf-8", "newline": ""})) as f:
        f.write(obsah)


def projekt(subory, osoby="P = {1: dict(n='Ján Vzorový')}\n"):
    tmp = tempfile.mkdtemp(prefix="hladaj_hr_")
    os.makedirs(os.path.join(tmp, "tools"))
    shutil.copy(os.path.join(TOOLS, "hladaj.py"), os.path.join(tmp, "tools"))
    if osoby is not None:
        zapis(tmp, "data/osoby.py", osoby)
    zapis(tmp, "data/research_log.md", "# Denník\n\n| # | datum | zdroj | výsledok |\n|---|---|---|---|\n")
    for cesta, obsah in subory.items():
        zapis(tmp, cesta, obsah)
    return tmp


def spust(tmp, *args, cwd=None):
    r = subprocess.run(PY + [os.path.join(tmp, "tools", "hladaj.py")] + list(args), cwd=cwd or tmp,
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout, r.stderr


def najde(tmp, dotaz, *args):
    kod, out, err = spust(tmp, dotaz, *args)
    return kod == 0, out + err


# ---------------------------------------------------------------- 1. dotaz
tmp = projekt({"data/a.md": "Svedok Wenzel Rotbart, mlynár.\n\n| 7 | 2026-01-07 | kniha 8174/231 | x |\n"})
try:
    for q in ("„Rotbart“", "(Rotbart)", "Rotbart,", "ROTBÁRT", "rotbart."):
        ok, out = najde(tmp, q)
        ma(f"dotaz s interpunkciou / veľkými písmenami / diakritikou: {q}", ok and "«Rotbart»" in out, out)
    for q in ("", "   ", "|||", "–"):
        kod, out, err = spust(tmp, q)
        ma(f"prázdny dotaz „{q}“ → kód 2", kod == 2 and "prázdny dotaz" in err, out + err)
    kod, out, err = spust(tmp, "a.b(c)*")
    ma("znaky regulárneho výrazu v dotaze nespôsobia chybu (kód 1)", kod == 1 and "Traceback" not in err, out + err)
    ok, out = najde(tmp, "8174/231")
    ma("dotaz s lomkou (kniha/snímka)", ok and "«8174/231»" in out, out)
    kod, out, err = spust(tmp, "rotbart rotbart")
    ma("to isté slovo dvakrát v dotaze", kod == 0, out + err)
    kod, out, err = spust(tmp, "--", "-rotbart")
    ma("dotaz začínajúci pomlčkou cez „--“ (bez pádu)", kod in (0, 1) and "Traceback" not in err, out + err)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- 2. zjednotenie textu
tmp = projekt({
    "data/latin.md": "Baptisata est Mariæ filia; testis Michał Wołek; Søren Holm.\n",
    "data/azbuka.md": "Kmotra Veronа Hruškovа z Lhoty.\n",                 # azbukové а na konci slov
    "data/modif.md": "Priezvisko Holarˇyt a Holar´ik (samostatná mäkčeň a dĺžeň).\n",
    "data/makky.md": "Rod Kolo­uchovcov.\n",                                    # mäkký spojovník
    "data/medzery.md": "Andreas Novák a Petr​Svoboda.\n",                 # nezlomiteľná, neviditeľná
    "data/spoj.md": "Krst: dieťa Sei-\nfert; obec Horná-\nLhota; Hof-\r\nfer v zápise.\r\n",
    "data/nfd.md": NFD("Žofie Šťastná, Großmann.") + "\n",
    "data/cp1250.txt": "Václav Holarýt, Dolní Ves.\n".encode("cp1250"),
    "data/zle.txt": b"Rotbart \xff\xfe\xfa zle\n",
})
try:
    for q, co in (("mariae", "Mariæ"), ("michal volek", "Michał"), ("soren", "Søren")):
        ok, out = najde(tmp, q)
        ma(f"ligatúra / písmeno bez rozkladu: {q} → {co}", ok and co in out, out)
    ok, out = najde(tmp, "verona hruskova")
    ma("azbukové „а“ v latinskom slove (Veronа Hruškovа)", ok and "data/azbuka.md" in out, out)
    ok, out = najde(tmp, "holarit")
    ma("samostatná mäkčeň „ˇ“ a dĺžeň „´“ v slove", ok and "Holarˇyt" in out and "Holar´ik" in out, out)
    ok, out = najde(tmp, "kolouch")
    ma("mäkký spojovník uprostred slova", ok and "data/makky.md" in out, out)
    ok, out = najde(tmp, "andre novak")
    ma("nezlomiteľná medzera medzi menom a priezviskom", ok and "data/medzery.md" in out, out)
    ok, out = najde(tmp, "svoboda")
    ma("neviditeľná medzera pred slovom (Petr​Svoboda) – slovo sa nájde", ok and "data/medzery.md" in out, out)
    ok, out = najde(tmp, "seifert")
    ma("slovo rozdelené na konci riadku (Sei-⏎fert) – spojené", ok and "data/spoj.md" in out, out)
    ok, out = najde(tmp, "lhota")
    ma("zložený názov rozdelený na konci riadku (Horná-⏎Lhota) – druhá časť ako slovo", ok and "data/spoj.md" in out, out)
    ok, out = najde(tmp, "horna")
    ma("zložený názov – prvá časť ako slovo", ok and "data/spoj.md" in out, out)
    ok, out = najde(tmp, "hofer")
    ma("rozdelené zdvojené písmeno a koniec riadku Windows (Hof-⏎fer, CRLF)", ok and "data/spoj.md" in out, out)
    ok, out = najde(tmp, "zofie stastna")
    ma("rozložená diakritika (NFD) v oboch slovách", ok and "data/nfd.md" in out, out)
    ok, out = najde(tmp, "grossman")
    ma("ß = ss, zvýraznené celé slovo", ok and "«Großmann" in out, out)
    ok, out = najde(tmp, "holaryt dolni")
    ma("súbor vo Windows-1250: nájde aj s upozornením", ok and "data/cp1250.txt" in out and "Windows-1250" in out, out)
    ok, out = najde(tmp, "rotbart")
    ma("neplatné UTF-8, ktoré nie je ani Windows-1250 – nájde a upozorní",
       ok and "data/zle.txt" in out and "nie je v UTF-8" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- 3. okno a položky
DLHY = "Andreas " + "x " * 400 + "Rotbart"
tmp = projekt({
    "data/odseky.md": "## Karta K-9\n\nPrvý odsek spomína Andreasa.\n\nDruhý odsek spomína Rotbarta.\n\n" + DLHY + "\n",
    "data/viac.md": "Rotbart tu, Rotbart tam, Rotbart znova, Rotbart a Rotbart.\n",
    "data/daleko.md": " a ".join(["Rotbart"] + ["vzdialený text " * 3 + "Rotbart"] * 4) + "\n",
    "data/zapisy.json": json.dumps([{"klic": "lhota_x_1700", "nazev": "Andreas", "shrnuti": "Rotbart"}]),
    "data/pripady/k9.json": json.dumps({"id": "k9", "pozn": "Andreas Rotbart, kandidát"}),
    "data/.skryte/x.md": "Andreas Rotbart\n",
    "data/prazdny.md": "",
    "data/skalar.json": "null",
    "data/riadky.jsonl": '{"pozn": "Andreas Rotbart"}\nrozbitý riadok Rotbart\n\n',
})
try:
    kod, out, err = spust(tmp, "andre rotbart")
    ma("slová v rôznych odsekoch Markdownu sa nespoja", "Prvý odsek" not in out, out)
    ma("slová v rôznych poliach jedného zápisu: nie v hlavnej časti, ale zvlášť v druhej",
       "lhota_x_1700" not in out.partition("Slová v rôznych poliach")[0]
       and "lhota_x_1700" in out.partition("Slová v rôznych poliach")[2], out)
    ma("slová ďalej než okno v jednom odseku sa nespoja", "data/odseky.md" not in out, out)
    kod, out, err = spust(tmp, "andre rotbart", "--okno", "1000")
    ma("--okno 1000 ich spojí", "data/odseky.md" in out, out)
    kod, out, err = spust(tmp, "andre rotbart")
    ma("podpriečinok data/pripady/ sa prehľadá", "data/pripady/k9.json" in out, out)
    ma("skrytý priečinok data/.skryte sa neprehľadá", ".skryte" not in out, out)
    ma("JSONL: platný riadok s poľom, neplatný ako text", "r. 1 · pozn" in out, out)
    kod, out, err = spust(tmp, "rotbart")
    blok = ""
    if "data/viac.md\n" in out:
        for riadok in out.split("data/viac.md\n")[1].splitlines():
            if not riadok.startswith(" "):
                break
            blok += riadok
    ma("viac blízkych výskytov v jednej položke = jeden úryvok, všetky zvýraznené",
       out.count("data/viac.md\n") == 1 and blok.count("«Rotbart»") == 5, out)
    ma("prázdny súbor a JSON „null“ bez chyby", "Traceback" not in err and kod == 0, out + err)
    kod, out, err = spust(tmp, "rotbart", "--okno", "5")
    ma("vzdialené výskyty v jednej položke (malé okno) = jedna položka s počtom ďalších",
       out.count("data/daleko.md\n") == 1 and "(+2 ďalšie výskyty v tejto položke)" in out, out)
    kod, out, err = spust(tmp, "karta")
    ma("nadpis sa nájde s menovkou „(nadpis)“", "(nadpis)" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# dlhá položka (celý .txt bez prázdnych riadkov) sa spracúva po častiach – zhoda na hranici aj na konci
dlhy = "slovo " * 3330 + "Andreas Rotbart" + " výplň" * 6000 + " Andreas Hruška Rotbart"
tmp = projekt({"pracovni/dlhy.txt": dlhy + "\n"})
try:
    kod, out, err = spust(tmp, "andre rotbart")
    ma("dlhá položka: zhoda pri hranici častí aj na konci, bez zdvojenia",
       out.count("pracovni/dlhy.txt\n") == 1 and out.count("«Rotbart»") == 2 and out.count("«Andreas»") == 2, out[:3000])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- 4. súbory a --aj
tmp = projekt({"data/a.md": "Andreas Rotbart\n", "features/n.md": "Andreas Rotbart v návrhu\n",
               "tools/pomoc.py": "# Andreas Rotbart v komentári\n", "dokumenty/list.doc": b"\xd0\xcf\x11\xe0\x00Rotbart",
               "web/stranka.html": "<p>Andreas Rotbart</p>\n"})
try:
    kod, out, err = spust(tmp, "rotbart", "--aj", "data/a.md")
    ma("--aj súbor, ktorý už je v data/ – bez duplicity", out.count("data/a.md\n") == 1, out)
    kod, out, err = spust(tmp, "rotbart", "--aj", "features")
    ma("--aj priečinok", "features/n.md" in out, out)
    ma("priečinok mimo data/ je vo výpise „Nehľadalo sa v“, kým ho nepridáš",
       "Nehľadalo sa v: dokumenty/" in spust(tmp, "rotbart")[1] and "features/" not in out.split("Nehľadalo sa v:")[-1], out)
    kod, out, err = spust(tmp, "rotbart", "--aj", "web/stranka.html", "--aj", "tools/pomoc.py")
    ma("--aj súbor iného typu (.html, .py) sa prehľadá ako text", "web/stranka.html" in out and "tools/pomoc.py" in out, out)
    kod, out, err = spust(tmp, "rotbart", "--aj", "dokumenty/list.doc")
    ma("--aj binárny súbor: upozornenie, neprehľadaný", "binárny súbor" in out and "«Rotbart»" not in out.split("data/a.md")[0], out)
    kod, out, err = spust(tmp, "rotbart", "--aj", "n.md", cwd=os.path.join(tmp, "features"))
    ma("spustenie z iného priečinka, --aj relatívne k nemu", kod == 0 and "features/n.md" in out, out + err)
    kod, out, err = spust(tmp, "rotbart", "--aj", "neexistuje.md")
    ma("--aj neexistujúca cesta → kód 2", kod == 2 and "neexistuje" in err, out + err)
    ma("bez priečinka pracovni/ funguje", "pracovni/" not in spust(tmp, "rotbart")[1].split("Prehľadané:")[1].split("\n")[0], "")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- 5. osoby.py
pripady = {
    "sys.exit v osoby.py → kód 2 a hláška": ("import sys\nP = {}\nsys.exit(3)\n", 2, "sa nedá načítať"),
    "výpis (print) z osoby.py sa nemieša do výsledku": ("print('SMETIE')\nP = {1: dict(n='Andreas Rotbart')}\n", 0, None),
    "ďalšie zoznamy (ISSUES, LINES) s menovkou":
        ("P = {}\nISSUES = ['rozpor: Rotbart 1701 alebo 1702']\nLINES = {'rot': dict(n='Rotbart')}\n", 0, "ISSUES[0]"),
    "P nie je slovník – bez pádu": ("P = ['Rotbart']\n", 1, None),
}
for nazov, (osoby, ocakavany, retazec) in pripady.items():
    tmp = projekt({}, osoby=osoby)
    try:
        kod, out, err = spust(tmp, "rotbart")
        ok = kod == ocakavany and "Traceback" not in err and (retazec is None or retazec in out + err)
        if "print" in nazov:
            ok = ok and "SMETIE" not in out
        ma(nazov, ok, f"kód {kod}\n{out}{err}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
tmp = projekt({"data/a.md": "Andreas Rotbart\n"}, osoby=None)
try:
    kod, out, err = spust(tmp, "rotbart")
    ma("chýbajúce osoby.py: výsledok + „Chýba (neprehľadané): data/osoby.py“",
       kod == 0 and "Chýba (neprehľadané): data/osoby.py" in out, out + err)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- 6. výstup
tmp = projekt({f"pracovni/p{i:02}.md": f"Andreas Rotbart {i}\n" for i in range(45)})
try:
    kod, out, err = spust(tmp, "rotbart", "--max", "3")
    ma("veľa súborov: zoznam nevypísaných nanajvýš 30 súborov + súhrn",
       "Vypísané 3 z 45" in out and "… a ďalšie súbory: 12" in out, out)
    kod, out, err = spust(tmp, "rotbart", "--vsetko")
    ma("--vsetko vypíše všetkých 45", out.count("«Rotbart»") == 45 and "Nevypísané" not in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} OK")
sys.exit(0 if all(VYSLEDKY) else 1)
