"""Kořen GEDCOM stromu podle ID (@I2@) při shodných jménech: ged_import.py vybere správnou osobu."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GED_IMPORT = Path(__file__).resolve().parents[2] / "skills" / "rodokmen" / "tools" / "ged_import.py"


class KorenPodleIdTests(unittest.TestCase):
    def test_vybere_osobu_se_shodnym_jmenem_podle_gedcom_id(self):
        gedcom = """0 HEAD
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Same /Name/
1 BIRT
2 DATE 1 JAN 1900
0 @I2@ INDI
1 NAME Same /Name/
1 BIRT
2 DATE 1 JAN 1950
0 TRLR
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tree.ged"
            path.write_text(gedcom, encoding="utf-8")
            vysledek = subprocess.run([sys.executable, "-I", str(GED_IMPORT), str(path), "@I2@"],
                                      check=True, capture_output=True, text=True, encoding="utf-8")
        self.assertIn("1 | Same Name | * 1950", vysledek.stdout)
        self.assertNotIn("* 1900", vysledek.stdout)


if __name__ == "__main__":
    unittest.main()
