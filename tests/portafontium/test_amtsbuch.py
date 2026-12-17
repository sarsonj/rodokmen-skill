"""Test úředních (gruntovních) knih v portafontium.py – offline na uloženém výřezu stránky knihy.

Z kořene repozitáře:
  python3 -I tests/portafontium/test_amtsbuch.py skills/rodokmen/tools
Na archiv nechodí: get() se nahradí uloženou stránkou (amtsbuch_kolinec_k05.html, stav 9. 12. 2026).
"""
import contextlib, io, json, os, sys, tempfile

TOOLS = os.path.abspath(sys.argv[1])
TU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import portafontium as pf  # noqa: E402

vysledky = []


def check(nazev, ok, detail=""):
    vysledky.append(bool(ok))
    print(f"[{'OK ' if ok else 'CHYBA'}] {nazev}{'' if ok else '  ' + str(detail)[:600]}", flush=True)


ADRESY = []


def fake_get(url, binary=False):
    ADRESY.append(url)
    if url == "/amtsbuch/soap-kt/am-kolinec/k05":
        return open(os.path.join(TU, "amtsbuch_kolinec_k05.html"), encoding="utf-8").read()
    return "<html></html>"


pf.get = fake_get
tmp = tempfile.mkdtemp()
pf.CACHE = os.path.join(tmp, "cache")
pf.ROOT = tmp
os.makedirs(os.path.join(tmp, "data"))

# adresa: úřední kniha i matrika, krátký tvar i celá adresa
for vstup, cekam in [
    ("soap-kt/am-kolinec/k05", ("soap-kt/am-kolinec/k05", "/amtsbuch/soap-kt/am-kolinec/k05")),
    ("https://www.portafontium.eu/amtsbuch/soap-kt/am-kolinec/k05?page=1",
     ("soap-kt/am-kolinec/k05", "/amtsbuch/soap-kt/am-kolinec/k05")),
    ("dolni-bela-17", ("dolni-bela-17", "/register/soap-pn/dolni-bela-17")),
    ("https://www.portafontium.eu/register/soap-pn/dolni-bela-17", ("dolni-bela-17", "/register/soap-pn/dolni-bela-17")),
]:
    check(f"adresa {vstup}", pf.adresa(vstup) == cekam, pf.adresa(vstup))

kniha, fields, scans, links = pf.info("https://www.portafontium.eu/amtsbuch/soap-kt/am-kolinec/k05")
check("info: typ knihy", fields.get("Typ knihy") == "pozemková kniha", fields)
check("info: datace", fields.get("Datace") == "1779–1816", fields.get("Datace"))
check("info: 5 snímků", len(scans) == 5, scans)
check("info: mezipaměť pod jménem bez lomítek",
      os.path.exists(os.path.join(pf.CACHE, "soap-kt_am-kolinec_k05.html")), os.listdir(pf.CACHE))

_, _, path, link = pf.scan("soap-kt/am-kolinec/k05", "2")
check("snímek 2: cesta IIIF", path.endswith("am-kolinec_k05_0020.jp2"), path)
check("snímek 2: odkaz ke stejnému snímku", link.endswith("am-kolinec_k05_0020"), link)

with contextlib.redirect_stdout(io.StringIO()):
    pf.svazek("soap-kt/am-kolinec/k05")
d = json.load(open(os.path.join(tmp, "data", "svazky.json"), encoding="utf-8"))
z = d.get("pf_soap-kt_am-kolinec_k05", {})
check("svazek: klíč a archiv s fondem", z.get("archiv", "").startswith("Klatovy") and "Kolinec" in z.get("archiv", ""), z)
check("svazek: signatura a typ", z.get("svazek") == "K 5, pozemková kniha", z.get("svazek"))
check("svazek: adresa knihy", z.get("url") == "https://www.portafontium.eu/amtsbuch/soap-kt/am-kolinec/k05", z.get("url"))
check("stránka knihy stažena jen jednou", ADRESY.count("/amtsbuch/soap-kt/am-kolinec/k05") == 1, ADRESY)

print(f"{sum(vysledky)} z {len(vysledky)} správně")
sys.exit(0 if all(vysledky) else 1)
