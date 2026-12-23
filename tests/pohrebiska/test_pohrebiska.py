"""Testy tools/pohrebiska.py (nabídka hřbitovů, hledání, prázdné hřbitovy, karta hrobu).

Spuštění z kořene repozitáře:
  python3 -I tests/pohrebiska/test_pohrebiska.py
  (Windows: python -I -X utf8 tests/pohrebiska/test_pohrebiska.py)
Nic nestahuje: odpovědi portálů pohrebiska.sk a pohrebiskasr.sk jsou vepsané v testu (vymyšlené osoby), get() se nahradí.
"""
import importlib.util, io, os, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "rodokmen", "tools")
os.environ.setdefault("SLUSNE_STAV", tempfile.mkdtemp(prefix="pohrebiska_slusne_"))   # brzda při importu nesahá na skutečný stav
sys.path.insert(0, TOOLS)
spec = importlib.util.spec_from_file_location("pohrebiska", os.path.join(TOOLS, "pohrebiska.py"))
pohrebiska = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pohrebiska)

# Zkrácené odpovědi portálů (tvar z 23. 12. 2026).
FORMULAR = ('<select name="id_obce"><option value="1">Divinka - Test (ZC)</option><option value="52">Staškov (CA)</option>'
            '<option value="81">Turzovka (CA)</option><option value="70">Kysucký Lieskovec (KM)</option></select>')
RADEK = ('<table><tr><th>HM</th></tr><tr class="normal">\n<td>E58</td><td>&nbsp;</td><td>2</td><td>Ing.</td><td>Anna</td>'
         '<td>Vzorová</td><td>Zkušební</td><td><a href="#d1" onClick="ukaz_okno(\'detaily\', \'1234\');">detaily</a></td></tr></table>')
PRAZDNO = "<body><script></script></body>"
HROB = ('<table><tr><td colspan="9">Hrobové\n miesto<br><b>Sekcia E, hm 58</b></td></tr><tr><td>Meno</td><td>Priezvisko</td>'
        '<td>Rodné priezvisko</td><td>Dát. narodenia</td><td>Dát. úmrtia</td><td>Dát. pohrebu</td><td>Miesto narodenia</td>'
        '<td>Miesto úmrtia</td></tr>'
        '<tr><td><b>Jan</b></td><td><b>Vzorový</b></td><td><b>&nbsp;</b></td><td><b>01.01.1930</b></td><td><b>-</b></td>'
        '<td><b>-</b></td><td><b>-</b></td><td><b>-</b></td></tr>'
        '<tr><td><b>Anna</b></td><td><b>Vzorová</b></td><td><b>Zkušební</b></td><td><b>05.02.1932</b></td><td><b>07.07.2016</b></td>'
        '<td><b>11.07.2016</b></td><td><b>Turzovka</b></td><td><b>Čadca </b></td></tr></table><img src="foto/T_E/0058.JPG">')


KRAJ = ('<a href="vyhladanie.jsp?plocha=53" class="ax" target="main">\r\n Stretava</a>&nbsp;(MI)&nbsp;</td><td>'
        '<a href="vyhladanie.jsp?plocha=144" class="ax">Staškov</a>&nbsp;(CA)&nbsp;</td><td><a href="vyhladanie.jsp?plocha=9">Test</a>&nbsp;(ZA)&nbsp;</td>')
RADEK_SK = ('<tr class="trh"><td>&nbsp;Meno&nbsp;</td></tr><tr><td class="tds">Mária&nbsp;</td><td>Vzorová&nbsp;</td><td> &nbsp;</td>'
            '<td>Skúšobná&nbsp;</td><td onclick="detail(\'153\',\'53\');">info</td><td onclick="mapa(\'153\',\'53\');">mapa</td></tr>')
HROB_SK = ('<table><tr><td><b>HM:</b></td><td colspan="3">A      ( 0      , 0 ) 153</td><td><input type="button"/></td></tr>'
           '<tr><td>Meno:</td><td><b>Mária</b></td><td>Dát-nar.:</td><td><b>.1906</b></td><td>Miesto-nar.:</td><td> </td></tr>'
           '<tr><td>Priezvisko:</td><td><b>Vzorová&nbsp;</b></td><td>Dát-úmrtia:</td><td><b>.1984</b></td><td>&nbsp;Miesto-úmrt.:</td><td> </td></tr>'
           '<tr><td>Rodné:</td><td>Skúšobná</td><td>&nbsp;Dát-pohrebu:</td><td> </td></tr>'
           '<tr><td>Meno:</td><td><b>Ján</b></td><td>Dát-nar.:</td><td><b>16.11.1939</b></td><td>Miesto-nar.:</td><td>Stretava</td></tr>'
           '<tr><td>Priezvisko:</td><td><b>Vzorový</b></td><td>Dát-úmrtia:</td><td><b>16.3.2012</b></td><td>Miesto-úmrt.:</td><td> </td></tr>'
           '<tr><td>Rodné:</td><td> </td><td>Dát-pohrebu:</td><td>18.3.2012</td></tr>'
           '<tr><td colspan="9"><br><img src="photo/53/A_0153.JPG"></td></tr></table>')
DOTAZY = []


def fake_get(portal, path, data=None, binary=False, nejvys=None):
    if portal == "sk":
        if path.startswith("vyhladanie_sk_kraj_ma.jsp"):
            return KRAJ if path.endswith("=KE") else ""
        if path.startswith("info.jsp"):
            return HROB_SK if path.endswith("ide=153&plocha=53") else ""
        DOTAZY.append((data["plocha"], data["fil1"]))
        return RADEK_SK if data["plocha"] == "53" and data["fil1"] in ("Vzorova", "M") else PRAZDNO
    if path == "hladanie_formular.php":
        return FORMULAR
    if path.startswith("zosnuly_detaily.php"):
        return HROB if path.endswith("=1234") else "Detaily nie sú k dispozícii!"
    if path == "foto/T_E/0058.JPG":
        return b"\xff\xd8foto"
    # Staškov (52) nevydá nikoho; Turzovka najde „Vz…“ a výpis bez jména; Kysucký Lieskovec jen výpis bez jména
    if data["id_obce"] == "81" and data["priezvisko"] in ("", "Vz") or data["id_obce"] == "70" and not data["priezvisko"]:
        return RADEK
    return PRAZDNO


def spust(*argv):
    out, err, kod = io.StringIO(), io.StringIO(), 0
    with mock.patch.object(pohrebiska, "get", fake_get), redirect_stdout(out), redirect_stderr(err):
        try:
            pohrebiska.main(list(argv))
        except SystemExit as e:
            kod = e.code
    return out.getvalue(), err.getvalue(), kod


class Pohrebiska(unittest.TestCase):
    def test_hledat_v_okrese(self):
        out, err, _ = spust("hledat", "--prijmeni", "Vz", "--okres", "ca,KM")
        self.assertEqual(out, "Ing. Anna Vzorová | rozená Zkušební | Turzovka (CA) | E58, chodník 2 | hrob sr:1234\n")
        self.assertIn("prohledané hřbitovy: 2.", err)
        self.assertIn("nic neříká: Staškov (CA, sk:144), Staškov (CA, sr:52)\n", err)          # prázdný hřbitov není negativní výsledek
        self.assertNotIn("Lieskovec", err)                         # data má, jen tam jméno není

    def test_hledat_v_obci_bez_diakritiky(self):
        self.assertIn("Staškov (CA, sr:52)", spust("hledat", "--rodne", "X", "--obec", "staskov")[1])

    def test_pohrebiska_sk_zkusi_i_tvar_bez_diakritiky(self):
        DOTAZY.clear()
        out, err, _ = spust("hledat", "--prijmeni", "Vzorová", "--hrbitov", "sk:53")
        self.assertEqual(out, "Mária Vzorová | rozená Skúšobná | Stretava (MI) | hrob sk:53:153\n")
        self.assertEqual(DOTAZY, [("53", "Vzorová"), ("53", "Vzorova")])

    def test_pohrebiska_sk_bez_nalezu(self):
        DOTAZY.clear()
        _, err, _ = spust("hledat", "--prijmeni", "X", "--obec", "Stretava")
        self.assertIn("prohledané hřbitovy: 1.", err)
        self.assertNotIn("nic neříká", err)
        self.assertEqual(DOTAZY, [("53", "X"), ("53", "K"), ("53", "M")])

    def test_spatne_zadani(self):
        self.assertIn("nemají", spust("hledat", "--prijmeni", "Vz", "--obec", "Praha")[2])
        self.assertIn("Zadej", spust("hledat", "--okres", "CA")[2])
        self.assertIn("Použití", spust("hledat", "--prijmeni", "Vz")[2])
        self.assertIn("Použití", spust("hledat", "--prijmeni", "Vz", "--okres", "CA", "--obec", "Turzovka")[2])

    def test_hrbitovy(self):
        self.assertEqual(spust("hrbitovy", "CA")[0], "sk:144 | Staškov | CA\nsr:52 | Staškov | CA\nsr:81 | Turzovka | CA\n")
        self.assertNotIn("Test", spust("hrbitovy")[0])

    def test_hrob(self):
        out, _, _ = spust("hrob", "sr:1234")
        self.assertIn("Hrob sr:1234 – Sekcia E, hm 58\nUložení v hrobě (2):", out)
        self.assertIn("- Jan Vzorový | * 01.01.1930 | † ?\n", out)
        self.assertIn("- Anna Vzorová | * 05.02.1932 | † 07.07.2016 | rozená Zkušební, pohřeb 11.07.2016, "
                      "místo narození Turzovka, místo úmrtí Čadca\n", out)
        self.assertIn("bývá zástupné", out)
        self.assertIn("portál nemá", spust("hrob", "sr:9")[2])
        self.assertIn("ID hrobu", spust("hrob", "1234")[2])

    def test_hrob_pohrebiska_sk(self):
        out, _, _ = spust("hrob", "sk:53:153")
        self.assertIn("Hrob sk:53:153 – A 153\nUložení v hrobě (2):", out)
        self.assertIn("- Mária Vzorová | * 1906 | † 1984 | rozená Skúšobná\n", out)
        self.assertIn("- Ján Vzorový | * 16.11.1939 | † 16.3.2012 | pohřeb 18.3.2012, místo narození Stretava\n", out)
        self.assertNotIn("zástupné", out)
        self.assertIn("info.jsp?detail=m&ide=153&plocha=53", out)
        self.assertIn("portál nemá", spust("hrob", "sk:53:9")[2])

    def test_foto(self):
        cil = os.path.join(tempfile.mkdtemp(), "nova", "hrob.jpg")
        spust("hrob", "sr:1234", "--foto", cil)
        with open(cil, "rb") as f:
            self.assertEqual(f.read(), b"\xff\xd8foto")


if __name__ == "__main__":
    unittest.main()
