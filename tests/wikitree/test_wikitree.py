"""Testy volitelné podpory WikiTree (tools/wikitree_*.py) na vymyšlených datech, bez sítě.

Z kořene repozitáře:
  python3 -I tests/wikitree/test_wikitree.py
  (Windows: python -I -X utf8 tests/wikitree/test_wikitree.py; jde i python -m unittest tests/wikitree/test_wikitree.py -v)
"""
import importlib.util, os, subprocess, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.join(REPO, "skills", "rodokmen", "tools")
os.environ["SLUSNE_STAV"] = tempfile.mkdtemp(prefix="wikitree_slusne_")   # brzda nepíše do skutečného stavu
sys.path.insert(0, TOOLS)


def nacti(jmeno):
    spec = importlib.util.spec_from_file_location(jmeno, os.path.join(TOOLS, jmeno + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SYNC, KONTROLA, NAVRH = nacti("wikitree_z_gedcomu"), nacti("wikitree_kontrola"), nacti("wikitree_navrh")

GEDCOM = """0 HEAD
1 SOUR WikiTree
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Jan /Novak/
1 REFN Novak-1234
1 BIRT
2 DATE 14 FEB 1890
2 PLAC Hostivice
1 DEAT
2 DATE 1944
0 @I2@ INDI
1 NAME Josef /Novak/
1 _WTID Novak-1235
1 BIRT
2 DATE ABT 1862
1 DEAT
0 @I3@ INDI
1 NAME Petr /Novak/
1 WWW https://www.WikiTree.com/wiki/Novak-1236
1 BIRT
2 DATE 3 MAR 1950
0 @I4@ INDI
1 NAME Marie /Novakova/
1 _UID 4F2A9C3E1B7D4E8F9A0B1C2D3E4F5A6B
1 BIRT
2 DATE 1895
1 DEAT
2 DATE 1970
0 TRLR
"""

OSOBY = """P = {
 1: dict(n="Petr Novák", y="* 1950", f=[]),
 2: dict(n="Jan Novák", y="1890–1944", f=["* 14. 2. 1890 Hostivice čp. 12", "† 1944 Hostivice"]),
 4: dict(n="Josef Novák", y="asi 1862–1920", f=[]),
 5: dict(n="Anna Pokorná", y="", f=[]),
 9: dict(n="otec neuveden", st="unk", f=[]),
}
SIDE = [dict(k=4, n="Václav Novák (1865–1920)", t="bratr")]
"""


class WikiTreeTesty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ged = os.path.join(cls.tmp.name, "export.ged")
        with open(cls.ged, "w", encoding="utf-8") as f:
            f.write(GEDCOM)
        cls.osoby = SYNC.parse_gedcom(cls.ged)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def osoba(self, jmeno):
        return next(o for o in self.osoby if o["jmeno"] == jmeno)

    def navrh(self, **zmena):
        hodnoty = dict(wikitree_id="Novak-1234", pole="datum_narozeni", stara="1890", nova="14. 2. 1890",
                       zdroj="SOA Praha, N Hostivice 1880–1900, snímek 57", scan="https://example.org/sken/57",
                       osoba="Jan Novák", datum="2026-12-22")
        hodnoty.update(zmena)
        return NAVRH.Proposal(**hodnoty)

    # 1
    def test_parse_gedcom_najde_id(self):
        jan = self.osoba("Jan")
        self.assertEqual((jan["prijmeni"], jan["narozeni"], jan["wikitree_id"]), ("Novak", "1890-02-14", "Novak-1234"))
        self.assertEqual(self.osoba("Josef")["wikitree_id"], "Novak-1235")   # _WTID
        self.assertEqual(self.osoba("Petr")["wikitree_id"], "Novak-1236")    # odkaz WWW
        self.assertEqual(self.osoba("Marie")["wikitree_id"], "")             # _UID je GUID, ne WikiTree ID

    # 2
    def test_parse_gedcom_oznaci_zijici(self):
        self.assertTrue(self.osoba("Petr")["zijici"])     # 1950, bez úmrtí
        self.assertFalse(self.osoba("Jan")["zijici"])     # zemřel
        self.assertFalse(self.osoba("Josef")["zijici"])   # DEAT bez data, narozen 1862

    # 3
    def test_proposal_bez_zdroje_neprojde(self):
        with self.assertRaisesRegex(ValueError, "zdroj"):
            self.navrh(zdroj="matrika").validate()

    # 4
    def test_proposal_stejna_hodnota_neprojde(self):
        with self.assertRaisesRegex(ValueError, "stejné"):
            self.navrh(stara="14. 2. 1890").validate()

    # 5
    def test_proposal_spatne_id_neprojde(self):
        with self.assertRaisesRegex(ValueError, "WikiTree ID"):
            self.navrh(wikitree_id="Novak1234").validate()

    # 6
    def test_proposal_platny_ma_citaci_a_summary(self):
        n = self.navrh()
        self.assertTrue(n.validate())
        md = n.markdown()
        self.assertIn("Edit → Birth Date: 14 Feb 1890", md)
        self.assertIn("<ref>SOA Praha, N Hostivice 1880–1900, snímek 57 https://example.org/sken/57</ref>", md)
        self.assertIn("Corrected birth date from 1890 to 14 Feb 1890", md)
        self.assertIn("- [ ] Save klikám já.", md)
        self.assertIn("Profil: [Novak-1234](https://www.wikitree.com/wiki/Novak-1234)", md)

    def test_proposal_odhad_nevezme_datum_z_poznamky(self):
        n = self.navrh(stara="před 1829", nova="asi 1820 (20 let při sňatku 22. 2. 1841)")
        self.assertTrue(n.validate())
        self.assertIn("Birth Date: 1820\nStav data (volba u políčka): about\n", n.text_do_okna())
        self.assertIn("from before 1829 to about 1820 per", n.change_summary())
        self.assertNotIn("22 Feb 1841", n.text_do_okna() + n.change_summary())

    def test_rozloz_datum(self):
        for vstup, cekam in (("14. 2. 1890", ("", "14 Feb 1890")), ("1890-02-14", ("", "14 Feb 1890")),
                             ("5. 11. 1878, Studenec čp. 11", ("", "5 Nov 1878")), ("ABT 1852", ("about", "1852")),
                             ("před 1870", ("before", "1870")), ("po 3. 1. 1870", ("after", "3 Jan 1870")),
                             ("MAR 1852", ("", "Mar 1852")), ("1852-03-00", ("", "Mar 1852")),
                             ("31. 2. 1890", None), ("mezi 1820 a 1825", None), ("20 let při sňatku 1841", None),
                             ("", None)):
            self.assertEqual(NAVRH.rozloz_datum(vstup), cekam, vstup)
        with self.assertRaisesRegex(ValueError, "nejde přečíst"):
            self.navrh(nova="20 let při sňatku 22. 2. 1841").validate()

    # 7
    def test_normalize_date(self):
        for vstup, cekam in (("12. 3. 1852", "1852-03-12"), ("12 MAR 1852", "1852-03-12"), ("ABT 1852", "1852"),
                             ("asi 1852", "1852"), ("MAR 1852", "1852-03"), ("1852-03-00", "1852-03"),
                             ("1852-00-00", "1852"), ("0000-00-00", ""), ("", ""), (None, "")):
            self.assertEqual(KONTROLA.normalize_date(vstup), cekam, vstup)

    # 8
    def test_find_unlinked_names_najde_josefa(self):
        bio = "Jan Novák se narodil v Hostivicích. Jeho otec Josef Novák byl kovář a matka Anna Pokorná pocházela z Ořecha."
        nalezy = KONTROLA.find_unlinked_names(bio, ["Jan Novák", "Josef Novák"], own_name="Jan Novak")
        self.assertEqual([n["jmeno"] for n in nalezy], ["Josef Novák"])
        self.assertIn("Jeho otec Josef Novák byl kovář", nalezy[0]["kontext"])
        self.assertLessEqual(len(nalezy[0]["kontext"]), 80 + len("Josef Novák") + 2)

    # 9
    def test_vlastni_jmeno_v_jinem_pravopisu_nehlasi(self):
        bio = "Engelbert Karas se narodil 1857. Dcera Josefa Janů, otec Josef Janů."
        self.assertEqual(KONTROLA.find_unlinked_names(bio, ["Engelbert Karas"], own_name="Englbert Karas"), [])
        nalezy = KONTROLA.find_unlinked_names(bio, ["Josefa Janů"], own_name="Josef Janů")
        self.assertEqual([n["jmeno"] for n in nalezy], ["Josefa Janů"])

    def test_find_unlinked_names_s_odkazem_nehlasi(self):
        bio = ("Jeho otec [[Novak-1235|Josef Novák]] byl kovář. Josef Novák zemřel 1920.<ref>Josef Novák, matrika</ref>\n"
               "== Sources ==\n* Anna Pokorná, rodinný archiv")
        self.assertEqual(KONTROLA.find_unlinked_names(bio, ["Josef Novak", "Anna Pokorná"], own_name="Jan Novák"), [])

    # 10
    def test_extract_local_names(self):
        cesta = os.path.join(self.tmp.name, "osoby.py")
        with open(cesta, "w", encoding="utf-8") as f:
            f.write(OSOBY)
        self.assertEqual(KONTROLA.extract_local_names(cesta),
                         ["Anna Pokorná", "Jan Novák", "Josef Novák", "Petr Novák", "Václav Novák"])

    # 11
    def test_prazdne_bio_vrati_prazdne(self):
        self.assertEqual(KONTROLA.find_unlinked_names("", ["Josef Novák"]), [])
        self.assertEqual(KONTROLA.find_unlinked_names(None, ["Josef Novák"]), [])
        self.assertEqual(KONTROLA.find_unlinked_names("   \n", ["Josef Novák"]), [])

    # 12
    def test_sync_dry_run_nic_nezapise_a_zapis_jen_doplni(self):
        projekt = tempfile.mkdtemp(dir=self.tmp.name)
        os.makedirs(os.path.join(projekt, "data"))
        osoby = os.path.join(projekt, "data", "osoby.py")
        with open(osoby, "w", encoding="utf-8") as f:
            f.write(OSOBY)
        spust = lambda *a: subprocess.run([sys.executable, "-I", os.path.join(TOOLS, "wikitree_z_gedcomu.py"), self.ged, *a],
                                          cwd=projekt, capture_output=True, text=True, encoding="utf-8")
        ids = os.path.join(projekt, "data", "wikitree_ids.py")
        v = spust("--dry-run")
        self.assertEqual(v.returncode, 0, v.stderr)
        self.assertIn("[Novak-1234](https://www.wikitree.com/wiki/Novak-1234)", v.stdout)
        self.assertNotIn("Novak-1236", v.stdout)   # žijící Petr přeskočen
        self.assertFalse(os.path.exists(ids))
        with open(ids, "w", encoding="utf-8") as f:   # ruční záznam s jiným ID se nesmí přepsat
            f.write("WIKITREE = {('Jan', 'Novak', '1890-02-14'): 'Novak-999'}\n")
        v = spust()
        self.assertEqual(v.returncode, 0, v.stderr)
        self.assertIn("ROZPOR", v.stdout)
        mapovani = SYNC.nacti_mapovani(ids)
        self.assertEqual(mapovani[("Jan", "Novak", "1890-02-14")], "Novak-999")
        self.assertEqual(mapovani[("Josef", "Novak", "1862")], "Novak-1235")
        self.assertNotIn("Novak-1236", mapovani.values())
        with open(osoby, encoding="utf-8") as f:
            self.assertEqual(f.read(), OSOBY)   # osoby.py beze změny


if __name__ == "__main__":
    unittest.main(verbosity=2)
