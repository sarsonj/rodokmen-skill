"""Brzda: poškozený stav, stopka během navazování spojení, vrácené hodiny, zámek a druh dotazu. Nic nestahuje.

Z kořene repozitáře:  python3 -I -X utf8 tests/brzda/test_stav.py skills/rodokmen/tools
"""
import contextlib, http.client, importlib.util, io, json, os, sys, tempfile, threading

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


for obsah in ('{"stop":', "[]", "", '{"stop": NaN}', '{"stop": null}', '{"odmitnuti": null}'):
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


class Tls:   # stopku zapíše jiný proces až během TLS, tedy po navázání TCP
    verify_mode, check_hostname, post_handshake_auth = 0, False, None

    def wrap_socket(self, sock, **k):
        zapis({"stop": hodiny[0] + 1800, "duvod": "HTTP 429"})
        return sock


zapis({})
ano, text = zastavi(http.client.HTTPSConnection("archiv.example", context=Tls()).request, "GET", "/a")
over("stopka zapsaná během TLS: na web nejde nic", ano and not SPOJENI, SPOJENI)
zapis({})
over("bez stopky dotaz odejde", not zastavi(http.client.HTTPConnection("archiv.example").request, "GET", "/a")[0] and SPOJENI)

zapis({"dalsi_dotaz": hodiny[0] + 365 * 86400})
cekani.clear()
zastavi(sl.pockej, WEB)
over("vrácené hodiny nezpůsobí rok čekání", sum(cekani) < 60, cekani)

zapis({})
for potize, projde in ((3, True), (1000, False)):   # soubor stavu na okamžik drží jiný proces; trvale nečitelný dotaz zastaví
    zbyva = [potize]

    def drzi(cesta, *a, **k):
        if str(cesta).endswith("archiv.example.json") and zbyva[0]:
            zbyva[0] -= 1
            raise PermissionError(13, "Permission denied", str(cesta))
        return open(cesta, *a, **k)
    sl.open = drzi
    ano, _ = zastavi(sl.pockej, WEB)
    del sl.open
    over(f"stav držený jiným procesem ({potize}×): {'dotaz odejde' if projde else 'dotaz se zastaví'}", ano is not projde)

zapis({})
mez, sl.ZAMEK_S = sl.ZAMEK_S, 0.2
vysledek = []
with sl._Zamek._vlakna:   # zámek drží jiné vlákno a nepustí ho
    v = threading.Thread(target=lambda: vysledek.append(zastavi(sl.pockej, WEB)[0]), daemon=True)
    v.start()
    v.join(5)
v.join(5)
sl.ZAMEK_S = mez
over("zámek držený jiným vláknem dotaz po limitu zastaví", vysledek == [True], vysledek)

zapis({"stop": hodiny[0] + 365 * 86400 + 1800, "poradi": 1, "odmitnuti": [hodiny[0] + 365 * 86400]})
ano, _ = zastavi(sl.pockej, WEB)
zbyva = json.load(open(sl._cesta("archiv.example"), encoding="utf-8"))["stop"] - hodiny[0]
over("vrácené hodiny neprodlouží stopku", ano and 0 < zbyva <= 1800, zbyva)

# hodiny jdou hodinu špatně a pak se srovnají: půlhodinová stopka z devíti hodin pořád platí
hodiny[0] = 1800000000.0
zapis({"stop": hodiny[0] + 1800, "duvod": "HTTP 429", "poradi": 1})
hodiny[0] -= 3600
behem = zastavi(sl.pockej, WEB)[0]
hodiny[0] += 3660
over("krátce špatné hodiny stopku nesmažou", behem and zastavi(sl.pockej, WEB)[0])

for adresa, obrazek in (("/search?q=foo.jpg", False), ("/search#help?iiif=ref", False), ("/a?dir=/iiif/", False), ("/t/1_2.jpg?v=3", True), ("/iiif/x/info.json", True),
                        ("/fcgi-bin/iipsrv.fcgi?IIIF=a", True), ("/get?f=/isrv8.cgi", True)):
    over(f"druh dotazu určuje cesta: {adresa}", sl.je_obrazek("https://archiv.example" + adresa) == obrazek)

if os.name == "nt":
    import msvcrt
    puvodni, pokusy, krok = msvcrt.locking, [], iter(range(0, 10 ** 6, 5))
    skutecne = sl.time.monotonic

    def nejde(*a):
        pokusy.append(a[1])
        if len(pokusy) > 1000:
            raise RuntimeError("zkouší to donekonečna")
        raise OSError(chyba, "nejde")
    for chyba in (22, 13):   # EINVAL: zámek tu nejde nikdy; EACCES: drží ho jiný proces
        pokusy.clear()
        msvcrt.locking, sl.time.monotonic = nejde, lambda: next(krok)
        ano, text = zastavi(sl.pockej, WEB)
        msvcrt.locking, sl.time.monotonic = puvodni, skutecne
        volny = not sl._Zamek._vlakna.locked()
        over(f"zámek, který nejde získat (chyba {chyba}), dotaz zastaví", ano and volny and "nejde získat" in text
             and set(pokusy) == {msvcrt.LK_NBLCK}, text[-80:])   # LK_LOCK by čekal přes mez
        if not volny:
            sl._Zamek._vlakna.release()

print(f"\n{sum(vysledky)} z {len(vysledky)} testů prošlo")
sys.exit(0 if all(vysledky) else 1)
