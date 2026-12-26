"""Test oddílu „Co se dělo kolem naší rodiny“ na stránce Zajímavosti (template/web/src/lib/zajimavosti.js).

Nic nestahuje, potřebuje Python a Node. Z kořene repozitáře:
  python3 -I tests/web/test_zajimavosti.py skills/rodokmen
Na Windows `python -I -X utf8`. Skončí kódem 1, když některý případ selže.
"""
import json, os, pathlib, subprocess, sys

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
LIB = os.path.join(SKILL, "template", "web", "src", "lib", "zajimavosti.js")
vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}" + (f"  {detail}" if not ok else ""))


def rozdel(html):
    js = (f"import {{ OKOLI, rozdel }} from {json.dumps(pathlib.Path(LIB).as_uri())};\n"
          f"console.log(JSON.stringify({{ nadpis: OKOLI, ...rozdel({json.dumps(html)}) }}));")
    r = subprocess.run(["node", "--input-type=module", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        sys.exit(f"node skončil chybou:\n{r.stderr}")
    return json.loads(r.stdout)


NADPIS = rozdel("")["nadpis"]
A = '<h2 id="kovarna">Kovárna</h2>\n<p>Příběh rodiny.</p>\n'
B = '<h2 id="mlyn">Mlýn</h2>\n<p>Další příběh rodiny.</p>\n'
O = f'<h2 id="okoli">{NADPIS}</h2>\n<p>Úvod.</p>\n<h3 id="pozar">Požár</h3>\n<p>Vyhořelo 11 domů.</p>\n'

for nazev, html, rodina, okoli in (
        ("bez oddílu zůstane text, jak je", "<p>Úvod.</p>\n" + A + B, "<p>Úvod.</p>\n" + A + B, ""),
        ("prázdný soubor", "", "", ""),
        ("oddíl na konci", A + B + O, A + B, O),
        ("příběh rodiny zapsaný až za oddílem zůstane u rodiny", A + O + B, A + B, O),
        ("jen oddíl, zatím bez příběhů rodiny", O, "", O),
        ("podobný nadpis se neoddělí", A.replace("Kovárna", NADPIS + " v roce 1866"), A.replace("Kovárna", NADPIS + " v roce 1866"), ""),
        ("stejný nadpis ### oddíl nezačíná", A + f"<h3>{NADPIS}</h3>", A + f"<h3>{NADPIS}</h3>", "")):
    v = rozdel(html)
    check(nazev, v["rodina"] == rodina and v["okoli"] == okoli, v)

navod = open(os.path.join(SKILL, "reference", "pribehy.md"), encoding="utf-8").read()
check("nadpis v návodu je stejný jako na webu", f"`## {NADPIS}`" in navod, NADPIS)

print(f"\n{sum(vysledky)} z {len(vysledky)} správně")
sys.exit(0 if all(vysledky) else 1)
