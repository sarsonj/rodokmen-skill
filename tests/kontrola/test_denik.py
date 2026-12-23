"""Počítání řádků výzkumného deníku s číselným i textovým ID (BA-1, STR-10) a hlášení opakovaných ID."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "rodokmen" / "tools"))
from kontrola import research_log_stats, zaznamy_mimo_tabulku  # noqa: E402


def zapis(obsah):
    tmp = tempfile.TemporaryDirectory()
    cesta = Path(tmp.name) / "research_log.md"
    cesta.write_text(obsah, encoding="utf-8")
    return tmp, str(cesta)


class DenikTests(unittest.TestCase):
    def test_pocita_ciselna_i_textova_id(self):
        tmp, cesta = zapis("\n".join(("| # | datum | zdroj |", "|---|---|---|", "| 1 | d | z |", "| BA-1 | d | z |",
                                      "| KA-1 | d | z |", "| STR-10 | d | z |")))
        with tmp:
            self.assertEqual(research_log_stats(cesta), (4, []))

    def test_opakovana_id_bez_ohledu_na_velikost_pismen(self):
        tmp, cesta = zapis("| BA-1 | a |\n| ba-1 | b |\n| 2 | c |\n| 2 | d |")
        with tmp:
            self.assertEqual(research_log_stats(cesta), (4, ["2", "BA-1"]))

    def test_denik_po_nadpisech_se_pozna(self):
        tmp, cesta = zapis("# Deník\n\n## 3. 5. 2026 Holice\ntext\n### 2026-05-04 – Dašice\n## Zdroje 1890\n")
        with tmp:
            self.assertEqual((research_log_stats(cesta), zaznamy_mimo_tabulku(cesta)), ((0, []), 2))

    def test_chybejici_denik_ma_nula_radku(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(research_log_stats(str(Path(tmp) / "missing.md")), (0, []))

    def test_denik_s_bom_se_precte(self):
        tmp = tempfile.TemporaryDirectory()
        cesta = Path(tmp.name) / "research_log.md"
        cesta.write_bytes(b"\xef\xbb\xbf| 1 | d | z |\n| 2 | d | z |\n")
        with tmp:
            self.assertEqual(research_log_stats(str(cesta)), (2, []))


if __name__ == "__main__":
    unittest.main()
