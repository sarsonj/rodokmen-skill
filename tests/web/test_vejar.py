"""Test interaktívneho vejára: fan_chart.py --web zapíše fan_data.json a web/src/lib/fan.js z nich kreslí vejár
rovnako ako Python (kruh od osoby 1), polkruh, vejár od inej osoby s rovnakou farebnou škálou a počet generácií 2–10.

Z koreňa repozitára:
  python3 -I tests/web/test_vejar.py skills/ck-pedigree
  (Windows: python -I -X utf8 …)
Postaví projekt s ukážkovými dátami (novy_projekt.py --ukazka), spustí export dát (bez Astra a bez siete)
a fan.js vyskúša v Node.js.
"""
import json, os, shutil, subprocess, sys, tempfile

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/ck-pedigree")
PY = [sys.executable, "-I", "-X", "utf8"]
VYSLEDKY = []


def ma(nazev, ok, detail=""):
    ok = bool(ok)
    VYSLEDKY.append(ok)
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {str(detail)[-1500:]}"))


NODE = r"""
import fs from 'fs';
import { pathToFileURL } from 'url';
const [fanJs, dataPath, svgPath] = process.argv.slice(2);
const { renderFan, maxGensFor, depthOf } = await import(pathToFileURL(fanJs).href);
const data = JSON.parse(fs.readFileSync(dataPath, 'utf8'));
const py = fs.readFileSync(svgPath, 'utf8');
const strip = (s) => s.replace(/<svg[^>]*>/, '').replace(/ data-k="\d+"/g, '').replace(/<text x="2260"[^>]*>[^<]*<\/text>/g, '');
const a = strip(renderFan(data, { root: 1, gens: 11 }).svg), b = strip(py);
const ta = a.split(/(?=[<"\s,])/), tb = b.split(/(?=[<"\s,])/);
let diffs = 0;
ta.forEach((t, i) => {
  if (t === tb[i]) return;
  const x = parseFloat(t.replace(/^[^\d-]+/, '')), y = parseFloat((tb[i] ?? '').replace(/^[^\d-]+/, ''));
  if (!(Math.abs(x - y) <= 0.011)) diffs++;
});
const full = renderFan(data, { root: 1, gens: 7 }), half = renderFan(data, { root: 1, gens: 7, half: true });
const vb = (s) => s.viewBox.split(' ').map(Number);
const root = Number(Object.keys(data.p).find((k) => Number(k) >= 4 && data.p[2 * k]));
const sub = renderFan(data, { root, gens: 3 });
const colorOf = (svg, k) => (svg.match(new RegExp(`<a href="[^"]*" data-k="${k}">`)) ? true : false);
const father = 2 * root;
const known = (svg) => [...svg.matchAll(/<path d="[^"]*" fill="(#[0-9A-F]{6})"/g)].map((m) => m[1]).filter((c) => c !== '#ECE8E0');
const fill = (svg) => [...svg.matchAll(/<path d="[^"]*" fill="(#[0-9A-F]{6})"/g)].map((m) => m[1]);
console.log(JSON.stringify({
  tokens: [ta.length, tb.length], diffs,
  fullVb: vb(full), halfVb: vb(half),
  root, rootLink: colorOf(sub.svg, father), subFills: fill(sub.svg),
  sideOk: known(renderFan(data, { root, gens: 3 }).svg).slice(1).every((c) => /^#(E9DFCF|D6E2EC|F[0-9A-F]{5})$/.test(c)),
  lineColor8: (await import(pathToFileURL(fanJs).href)).lineColor(8),
  max1: maxGensFor(data, 1), depth1: depthOf(data, 1),
  maxLeaf: maxGensFor(data, Math.max(...Object.keys(data.p).map(Number))),
  sixFewer: (renderFan(data, { root: 1, gens: 3 }).svg.match(/<a /g) || []).length,
  sixLinks: (renderFan(data, { root: 1, gens: 2 }).svg.match(/<a /g) || []).length,
}));
"""

tmp = tempfile.mkdtemp(prefix="vejar_")
d = os.path.join(tmp, "projekt")
try:
    subprocess.run(PY + [os.path.join(SKILL, "tools", "novy_projekt.py"), d, "--ukazka"], capture_output=True, check=True)
    r = subprocess.run(PY + [os.path.join(d, "tools", "export_web.py")], capture_output=True, text=True, encoding="utf-8")
    ma("export dát prebehne", r.returncode == 0, r.stdout + r.stderr)
    gen = os.path.join(d, "web", "src", "generated")
    data_path = os.path.join(gen, "fan_data.json")
    ma("fan_chart.py --web zapíše fan_data.json", os.path.exists(data_path))
    data = json.load(open(data_path, encoding="utf-8"))
    p1 = data["p"]["1"]
    ma("fan_data: [meno, roky, stav, farba, slug] pri osobe 1",
       len(p1) == 5 and p1[3].startswith("#") and p1[4], p1)
    ma("fan_data: názvy rodov 8–15", all(k in data["lines"] for k in data["lines"]) and data["lines"], data["lines"])
    js = os.path.join(tmp, "t.mjs")
    open(js, "w", encoding="utf-8").write(NODE)
    fan_js = os.path.join(d, "web", "src", "lib", "fan.js")
    ma("šablóna má web/src/lib/fan.js", os.path.exists(fan_js))
    n = subprocess.run(["node", js, fan_js, data_path, os.path.join(gen, "fan.svg")], capture_output=True, text=True,
                       encoding="utf-8")
    ma("fan.js beží v Node.js", n.returncode == 0, n.stdout + n.stderr)
    o = json.loads(n.stdout)
    ma("kruh od osoby 1 (11 generácií) = vejár z fan_chart.py (rozdiel len v zaokrúhlení)",
       o["tokens"][0] == o["tokens"][1] and o["diffs"] == 0, o)
    ma("polkruh má polovičnú výšku", abs(o["halfVb"][3] - o["fullVb"][3] / 2) < 30, (o["halfVb"], o["fullVb"]))
    ma("vejár od inej osoby: otec je pole s odkazom, rodičia a starí rodičia vo farbách strán ako pri osobe 1",
       o["rootLink"] and "#E9DFCF" in o["subFills"] and o["sideOk"], o)
    ma("lineColor(8) = farba prvého rodu", o["lineColor8"] == "#EFB45F", o["lineColor8"])
    ma("počet generácií: najviac 10", o["max1"] <= 10, o["max1"])
    ma("počet generácií: najmenej 2 aj pre osobu bez známych predkov", o["maxLeaf"] == 2, o["maxLeaf"])
    ma("menej generácií = menej polí", o["sixLinks"] < o["sixFewer"], o)
    vejir = open(os.path.join(d, "web", "src", "pages", "vejir.astro"), encoding="utf-8").read()
    ma("vejir.astro: kruh/polkruh, + / −, zavretie panela, vejár od osoby",
       all(s in vejir for s in ('data-tvar="pol"', 'data-g="1"', "sel-close", "sel-root", "fan-back", "drawRody")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(VYSLEDKY)}/{len(VYSLEDKY)} OK")
sys.exit(0 if all(VYSLEDKY) else 1)
