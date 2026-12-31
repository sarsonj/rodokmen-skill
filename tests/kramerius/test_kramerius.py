"""Test tools/kramerius.py bez sítě: dotaz na server je podvržený, kontroluje se, co by se poslalo a co se vypíše.

Z kořene repozitáře:
  python3 -I tests/kramerius/test_kramerius.py skills/rodokmen
"""
import contextlib, io, json, os, runpy, sys, tempfile, urllib.parse, urllib.request

SKILL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen")
NASTROJ = os.path.join(SKILL, "tools", "kramerius.py")
os.environ["SLUSNE_STAV"] = tempfile.mkdtemp(prefix="kram_stav_")   # brzda nesmí sahat na skutečný stav
V = []


def check(nazev, ok, detail=""):
    V.append(bool(ok))
    print(("OK  " if ok else "CHYBA ") + nazev + ("" if ok or not detail else f"\n    {detail}"))


class Odpoved(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def spust(*argv):
    """Vrátí (výstup, odeslané dotazy q, kód ukončení); numFound je 7 u veřejných a 10 bez filtru."""
    dotazy = []

    def urlopen(url, timeout=None):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["q"][0]
        dotazy.append(q)
        n = 7 if "dostupnost:public" in q else 10
        doc = {"PID": "uuid:1", "root_title": "Kniha", "datum_str": "1907", "details": ["1"], "dostupnost": "public"}
        docs = [doc] if n == 7 else [doc, dict(doc, PID="uuid:2", dostupnost="private")]
        return Odpoved(json.dumps({"response": {"numFound": n, "docs": docs}, "highlighting": {}}).encode())

    puvodni, sys.argv = urllib.request.urlopen, [NASTROJ, *argv]
    urllib.request.urlopen = urlopen
    out, kod = io.StringIO(), 0
    try:
        with contextlib.redirect_stdout(out):
            runpy.run_path(NASTROJ, run_name="__main__")
    except SystemExit as e:
        kod = e.code if isinstance(e.code, int) else 1
        out.write(str(e.code) if isinstance(e.code, str) else "")
    finally:
        urllib.request.urlopen = puvodni
    return out.getvalue(), dotazy, kod


vystup, dotazy, kod = spust('text_ocr:"Holice" OR text_ocr:"Novák"')
check("výchozí: jediný dotaz bez filtru, původní dotaz v závorce", dotazy == ['(text_ocr:"Holice" OR text_ocr:"Novák") AND fedora.model:page'], dotazy)
check("výchozí: neveřejné dílo je ve výpisu označené, veřejné ne", "uuid:2 | NEVEŘEJNÉ (private)" in vystup and "uuid:1 | public" in vystup, vystup)
vystup, dotazy, kod = spust('text_ocr:"Holice"', "5", "--verejna")
check("--verejna: jen veřejná díla, jediný dotaz", len(dotazy) == 1 and dotazy[0].endswith("AND dostupnost:public")
      and "found 7" in vystup and "NEVEŘEJNÉ" not in vystup, (dotazy, vystup))
vystup, dotazy, kod = spust('text_ocr:"Holice"', "--veřejná")
check("neznámá volba ukončí program s použitím a nic nehledá", kod != 0 and not dotazy and "Usage" in vystup, (kod, dotazy, vystup))
sys.exit(0 if all(V) else 1)
