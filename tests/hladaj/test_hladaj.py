#!/usr/bin/env python3
"""Testy pre tools/hladaj.py – hľadanie naprieč projektom pred ohlásením nálezu (ck-pedigree).

Všetky osoby, obce, knihy a odkazy sú VYMYSLENÉ. Test založí dočasný projekt (data/, pracovni/, kópia hladaj.py)
a spúšťa nástroj ako používateľ: python3 -I tools/hladaj.py … z koreňa projektu. Nič nesťahuje, nič mimo
dočasného priečinka nemení.

Z koreňa repozitára ck-pedigree:
  python3 -I tests/hladaj/test_hladaj.py skills/ck-pedigree/tools      (Windows: python -I -X utf8 …)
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


def ma(nazov, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazov + ("" if ok else f"\n    {detail[:3000]}"))


def zapis(tmp, cesta, obsah):
    p = os.path.join(tmp, cesta)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(obsah)


DLHY = "Prečítané snímky 1–400, mená otcov: " + ", ".join(f"Jakub Novotný {i}" for i in range(180))


def projekt(kandidati=True, osoby=None):
    tmp = tempfile.mkdtemp(prefix="hladaj_")
    os.makedirs(os.path.join(tmp, "tools"))
    shutil.copy(os.path.join(TOOLS, "hladaj.py"), os.path.join(tmp, "tools"))
    zapis(tmp, "data/research_log.md",
          "# Výskumný denník\n\n| # | datum | zdroj | rozsah | hledáno | výsledek | citace |\n"
          "|---|---|---|---|---|---|---|\n"
          f"| 1 | 2026-01-01 | ARON | sn. 1–400 | krst Václava | {DLHY}; na konci Ondřej «Hrachovec» sn. 399 | – |\n"
          "| 2 | 2026-01-02 | ARON | sn. 5–9 | sobáš | stopa: **Andreas Rotbart** × Sophia, dcéra 1728 | – |\n"
          "| 3 | 2026-01-03 | ARON | sn. 10 | úmrtie | Matthias Zeyffer, mlynár; svedok Joseph Mareyt | – |\n"
          "| 4 | 2026-01-04 | ARON | sn. 2661 | krst | dom č. 2661, otec Pavel Vrba | – |\n"
          "| 5 | 2026-01-05 | ARON | sn. 266 | krst | dom č. 266, otec Pavel Vrba | – |\n")
    zapis(tmp, "data/osoby.py", osoby if osoby is not None else
          "# Rodina Rotbartovcov z Horní Lhoty (vymyslená)\n"
          "P = {\n"
          "  1: dict(n='Jan Rotbart', f=[('1701', 'krst')], note='otec asi Rothbart Andreas, mlynář'),\n"
          "  2: dict(n='Anna Mlynářová', note='kmotra " + unicodedata.normalize("NFD", "Kolouchová") + "'),\n"
          "}\n"
          "SIDE = [dict(k=1, n='Mathias Zeiffer', t='švagor, mlynár v Lhotě')]\n")
    json.dump([dict(klic="lhota_krest_vaclav_kolouch_1720", nazev="Křest Václava Koloucha",
                    shrnuti="otec Kolouček, kmotr Andreas"),
               dict(klic="lhota_sobas_x_1730", nazev="Sobáš", shrnuti="ženích Andreas Novák", pozn="Rotbart nie")],
              open(os.path.join(tmp, "data", "zaznamy.json"), "w", encoding="utf-8"), ensure_ascii=True)
    json.dump({"lhota_krest_vaclav_kolouch_1720": {"orig": "baptisatus est Wenceslaus"}},
              open(os.path.join(tmp, "data", "prepisy.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if kandidati:
        zapis(tmp, "data/kandidati.md",
              "# Karty\n\n## K-1 Hruška\n\nDva kandidáti: Wenzel Hruš-\nka z Lhoty a Wenzel Hruschka z Dolní Vsi.\n")
    zapis(tmp, "data/rozsahy.jsonl", json.dumps(dict(svazok="aron_1", dennik=2, pozn="Andreas Rotbart sn. 7")) + "\n")
    zapis(tmp, "pracovni/otazky.md", "## Návrh R-1\n\nAndreas Rotbart × Sophia – kandidát na otca.\n")
    zapis(tmp, "pracovni/pom_x/vysledok.json", "{rozbité: Rotbart\n")
    zapis(tmp, "pracovni/kopia/data/osoby.py", "P = {9: dict(n='Andreas Rotbart')}\n")
    zapis(tmp, "pracovni/kopia/data/research_log.md", "| 9 | x | Andreas Rotbart |\n")
    open(os.path.join(tmp, "pracovni", "list.doc"), "wb").write(b"\xd0\xcf\x11\xe0 Rotbart")
    return tmp


def spust(tmp, *args):
    r = subprocess.run(PY + ["tools/hladaj.py"] + list(args), cwd=tmp, capture_output=True, text=True,
                       encoding="utf-8")
    return r.returncode, r.stdout, r.stderr


tmp = projekt()
try:
    kod, out, err = spust(tmp, "andre rotbart")
    ma("dva slová: denník #2, osoba 1, rozsahy, pracovni/ – kód 0",
       kod == 0 and "#2 (2026-01-02)" in out and "osoba 1 (Jan Rotbart) · note" in out
       and "data/rozsahy.jsonl" in out and "pracovni/otazky.md" in out, out + err)
    ma("obrátené poradie slov (Rothbart Andreas) aj th = t", "Rothbart" in out and "«Rothbart»" in out, out)
    hlavna, _, druha = out.partition("Slová v rôznych poliach tej istej položky")
    ma("okno neprekročí hranicu poľa (Andreas v shrnuti, Rotbart v pozn – nie je výskyt v hlavnej časti)",
       "lhota_sobas_x_1730" not in hlavna, out)
    ma("slová v rôznych poliach zápisu sa vypíšu zvlášť s poľami",
       "lhota_sobas_x_1730" in druha and "[pozn] «Rotbart»" in druha and "[shrnuti] ženích «Andreas»" in druha, out)
    kod, out, err = spust(tmp, "rotbart 1701", "--len-data")
    ma("meno v n, rok vo f tej istej osoby → nájde osobu 1 (audit 008, D4)",
       kod == 0 and "osoba 1 (Jan Rotbart)" in out and "«1701»" in out and "«Rotbart»" in out, out + err)
    kod, out, err = spust(tmp, "zeiffer svagor", "--len-data")
    ma("SIDE: meno v n, text v t → nájde", kod == 0 and "SIDE[0] k=1" in out, out + err)
    kod, out, err = spust(tmp, "mlynarova 1701", "--len-data")
    ma("slová u dvoch rôznych osôb → nenájde (kód 1)", kod == 1 and "nevyskytuje" in out, out + err)
    kod, out, err = spust(tmp, "andre rotbart")
    ma("kópia projektu v pracovni/ preskočená a vypísaná",
       "pracovni/kopia/data" not in out.split("Preskočené kópie")[0] and "pracovni/kopia" in out, out)
    ma("zvýraznenie «…»", "«Andreas»" in out and "«Rotbart»" in out, out)
    ma("súbor iného typu (.doc) sa nehľadá, ale počíta", "preskočené iného typu" in out and "list.doc" not in out, out)

    kod, out, err = spust(tmp, "rotbart")
    ma("poškodený JSON: upozornenie a hľadanie po riadkoch",
       "pracovni/pom_x/vysledok.json" in out and "nie je platný JSON" in out, out)
    ma("komentár v osoby.py", "komentár r. 1" in out, out)

    kod, out, err = spust(tmp, "andre rotbart", "--len-data")
    ma("--len-data: bez pracovni/", kod == 0 and "pracovni/otazky.md" not in out and "#2 (2026-01-02)" in out, out)

    kod, out, err = spust(tmp, "zeyffer")
    ma("pravopis: Zeyffer = Zeiffer (ey/ei, ff/f) – denník aj SIDE",
       "#3 (2026-01-03)" in out and "SIDE[0] k=1 (Mathias Zeiffer)" in out, out)
    kod, out, err = spust(tmp, "matias")
    ma("pravopis: Matthias = Mathias (th = t, zdvojené písmená)", "Matthias" in out and "Mathias" in out, out)
    kod, out, err = spust(tmp, "zeyffer", "--presne")
    ma("--presne: bez zjednotenia pravopisu (Zeiffer sa nenájde)", "#3 (2026-01-03)" in out and "SIDE" not in out, out)

    kod, out, err = spust(tmp, "kolouchova")
    ma("diakritika rozložená (NFD) v osoby.py sa nájde, zvýraznené celé slovo bez „…“ na konci",
       kod == 0 and "osoba 2" in out and "«" + unicodedata.normalize("NFD", "Kolouchová") + "»" in out
       and not out.split("osoba 2")[1].splitlines()[1].endswith("…"), out)
    kod, out, err = spust(tmp, "kolouc")
    ma("JSON s \\u-kódmi (ensure_ascii) sa nájde – Kolouček, Koloucha",
       "lhota_krest_vaclav_kolouch_1720 · shrnuti" in out and "«Kolouček»" in out, out)
    ma("dátový kľúč slovníka označený „(kľúč)“", "lhota_krest_vaclav_kolouch_1720 (kľúč)" in out, out)

    kod, out, err = spust(tmp, "hruska")
    ma("slovo rozdelené spojovníkom na konci riadku (Hruš-⏎ka) aj sch/š nie: Hruschka sa nenájde",
       "K-1 Hruška" in out and "Hruš-" in out, out)
    kod, out, err = spust(tmp, "hruska|hruschka")
    ma("alternatívy cez |", "Hruschka" in out, out)

    kod, out, err = spust(tmp, "hrachovec")
    ma("výskyt hlboko v dlhom riadku: úryvok s „…“ na začiatku", "#1 (2026-01-01)" in out and "      …" in out, out)

    kod, out, err = spust(tmp, "bart")
    ma("koreň len od začiatku slova (bart → Rotbart nie)", kod == 1, out)
    kod, out, err = spust(tmp, "bart", "--vnutri")
    ma("--vnutri: koreň aj vnútri slova", kod == 0 and "Rotbart" in out, out)

    kod, out, err = spust(tmp, "slamka")
    ma("nič: kód 1, veta „neznamená, že osoba … nie je“, zoznam prehľadaného",
       kod == 1 and "nevyskytuje" in out and "Neznamená to" in out and "Prehľadané: data/" in out, out)

    kod, out, err = spust(tmp, "mare")
    ma("koreň končí uprostred dvojice: mare → Mareyt (ey → i)", kod == 0 and "#3 (2026-01-03)" in out, out + err)
    kod, out, err = spust(tmp, "josep")
    ma("koreň končí uprostred dvojice: josep → Joseph (ph → f)", kod == 0 and "#3 (2026-01-03)" in out, out + err)
    kod, out, err = spust(tmp, "266")
    ma("číslo len celé: 266 nenájde 2661", "#5 (2026-01-05)" in out and "#4 (2026-01-04)" not in out, out + err)
    kod, out, err = spust(tmp, "sn. 2661")
    ma("krátke slovo popri dlhšom je povolené (sn. 2661)", kod == 0 and "#4 (2026-01-04)" in out, out + err)

    for q in ("ka", "ab|rotbart", "eis", "ka ab"):
        kod, out, err = spust(tmp, q)
        ma(f"krátky koreň „{q}“ odmietnutý (kód 2)", kod == 2 and "krátky koreň" in err, out + err)

    kod, out, err = spust(tmp, "andreas", "--max", "2")
    ma("obmedzenie výpisu: „Vypísané 2 z N“ a menovky nevypísaných",
       "Vypísané 2 z" in out and "Nevypísané:" in out and "Výskyty po súboroch:" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

tmp = projekt(kandidati=False)
try:
    kod, out, err = spust(tmp, "rotbart")
    ma("chýbajúce kandidati.md vypísané", "Chýba (neprehľadané): data/kandidati.md" in out, out)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

tmp = projekt(osoby="P = {1: dict(n='Andreas Rotbart'\n")
try:
    kod, out, err = spust(tmp, "rotbart")
    ma("osoby.py sa nedá načítať: kód 2, bez čiastočného výpisu",
       kod == 2 and "osoby.py sa nedá načítať" in err and "#2" not in out, out + err)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)} z {len(VYSLEDKY)} OK")
sys.exit(0 if all(VYSLEDKY) else 1)
