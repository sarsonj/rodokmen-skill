"""Brzda: poškozený stav, stopka během navazování spojení, vrácené hodiny, zámek a druh dotazu. Nic nestahuje.

Z kořene repozitáře:  python3 -I -X utf8 tests/brzda/test_stav.py skills/rodokmen/tools
"""
import contextlib, http.client, importlib.util, io, json, os, sys, tempfile

TOOLS = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "skills/rodokmen/tools")
os.environ["SLUSNE_STAV"] = tempfile.mkdtemp(prefix="test_stav_")
spec = importlib.util.spec_from_file_location("slusne", os.path.join(TOOLS, "slusne.py"))
sl = importlib.util.module_from_spec(spec)
SPOJENI = []   # co by odešlo na web


class Zasuvka:
    sendall = staticmethod(SPOJENI.append)
    close = staticmethod(lambda: None)


def spoj(self):   # místo skutečného spojení; mezitím může web zastavit jiný proces
    self.sock = Zasuvka()
    behem_spojeni()


http.client.HTTPConnection.connect = spoj   # před načtením brzdy, ta si connect obalí
spec.loader.exec_module(sl)
behem_spojeni = lambda: None
WEB, vysledky, cekani, hodiny = "https://archiv.example/hledej", [], [], [1800000000.0]
sl.time.time, sl.time.sleep = lambda: hodiny[0], lambda s: (cekani.append(s), hodiny.__setitem__(0, hodiny[0] + s))


def over(nazev, podminka, info=""):
    vysledky.append(bool(podminka))
    print(f"[{'OK ' if podminka else 'CHYBA'}] {nazev} {info}")


def zapis(obsah):
    with open(sl._cesta("archiv.example"), "w", encoding="utf-8") as f:
        f.write(obsah if isinstance(obsah, str) else json.dumps(obsah))


def zastavi(fce, *a):
    hlasky = io.StringIO()
    with contextlib.redirect_stderr(hlasky), contextlib.redirect_stdout(hlasky):
        try:
            fce(*a)
        except sl.Zastaveno:
            return True, hlasky.getvalue()
        except Exception as e:   # noqa: BLE001 – pád není zastavení
            return False, repr(e)
    return False, hlasky.getvalue()


for obsah in ('{"stop":', "[]", ""):
    zapis(obsah)
    ano, text = zastavi(sl.pockej, WEB)
    over(f"poškozený stav {obsah!r} dotaz zastaví", ano and "odblokuj archiv.example" in text, text[-90:])
over("slusne.py stav o něm řekne a nespadne", "žádný web není zastavený" not in zastavi(sl._stav)[1])
zastavi(sl._odblokuj, "archiv.example")
over("po odblokování dotaz projde", not zastavi(sl.pockej, WEB)[0])
over("poškozený soubor zůstal stranou", os.path.isfile(sl._cesta("archiv.example") + ".poskozeny"))

zapis({})
behem_spojeni = lambda: zapis({"stop": hodiny[0] + 1800, "duvod": "HTTP 429"})
c = http.client.HTTPConnection("archiv.example")
ano, text = zastavi(c.request, "GET", "/a")
over("stopka zapsaná během navazování spojení: na web nejde nic", ano and not SPOJENI, SPOJENI)
behem_spojeni = lambda: None
zapis({})
over("bez stopky dotaz odejde", not zastavi(http.client.HTTPConnection("archiv.example").request, "GET", "/a")[0] and SPOJENI)

zapis({"dalsi_dotaz": hodiny[0] + 365 * 86400})
cekani.clear()
zastavi(sl.pockej, WEB)
over("vrácené hodiny nezpůsobí rok čekání", sum(cekani) < 60, cekani)

for adresa, obrazek in (("/search?q=foo.jpg", False), ("/a?dir=/iiif/", False), ("/t/1_2.jpg?v=3", True), ("/iiif/x/info.json", True),
                        ("/fcgi-bin/iipsrv.fcgi?IIIF=a", True), ("/get?f=/isrv8.cgi", True)):
    over(f"druh dotazu určuje cesta: {adresa}", sl.je_obrazek("https://archiv.example" + adresa) == obrazek)

if os.name == "nt":
    import msvcrt
    puvodni, pokusy, krok = msvcrt.locking, [], iter(range(0, 10 ** 6, 5))
    skutecne = sl.time.monotonic

    def nejde(*a):
        pokusy.append(1)
        if len(pokusy) > 1000:
            raise RuntimeError("zkouší to donekonečna")
        raise OSError(chyba, "nejde")
    for chyba in (22, 13):   # EINVAL: zámek tu nejde nikdy; EACCES: drží ho jiný proces
        pokusy.clear()
        msvcrt.locking, sl.time.monotonic = nejde, lambda: next(krok)
        ano, text = zastavi(sl.pockej, WEB)
        msvcrt.locking, sl.time.monotonic = puvodni, skutecne
        volny = not sl._Zamek._vlakna.locked()
        over(f"zámek, který nejde získat (chyba {chyba}), dotaz zastaví", ano and volny and "nejde získat" in text, text[-80:])
        if not volny:
            sl._Zamek._vlakna.release()

print(f"\n{sum(vysledky)} z {len(vysledky)} testů prošlo")
sys.exit(0 if all(vysledky) else 1)
