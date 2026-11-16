import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

import common
import validate

FIXTURE = Path(__file__).parent / "fixtures" / "valid"


def run(root: Path, *flags: str) -> tuple[int, str]:
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = validate.main(["--data-dir", str(root), *flags])
    return code, out.getvalue()


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "data"
        shutil.copytree(FIXTURE, self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name: str, key: str, **cells):
        """Change cells of the row with this slug in a CSV of the copy."""
        path = self.root / name
        rows = common.read_csv(path)
        cols = list(rows[0].keys())
        for r in rows:
            if r["slug"] == key:
                r.update(cells)
                break
        common.write_csv(path, rows, cols)

    def fails(self, text: str, *flags: str):
        code, out = run(self.root, *flags)
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)

    def test_valid_root_passes_with_a_warning(self):
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("beta: rând acceptat fără descriere_scurta", out)

    def test_publication_fails_only_on_propus(self):
        self.fails("rând propus", "--publication")
        self.edit("publicatii.csv", "gama", clasificare_stare="acceptat")
        self.assertEqual(run(self.root, "--publication")[0], 0)

    def test_missing_required_cell(self):
        self.edit("publicatii.csv", "alfa", nume="")
        self.fails("lipsește nume")

    def test_missing_column(self):
        path = self.root / "publicatii.csv"
        path.write_text(path.read_text().replace(",nota,", ",notă,"), encoding="utf-8")
        self.fails("lipsesc coloanele")

    def test_bad_slug(self):
        self.edit("publicatii.csv", "alfa", slug="Alfa_1")
        self.fails("slug invalid")

    def test_duplicate_slug(self):
        self.edit("publicatii.csv", "beta", slug="alfa")
        self.fails("slug duplicat")

    def test_duplicate_identity(self):
        self.edit("publicatii.csv", "beta", url="https://www.alfa.example/alt")
        self.fails("domeniu duplicat")

    def test_shared_host_differs_by_path(self):
        self.edit("publicatii.csv", "beta", url="https://www.facebook.com/beta", judete="CJ")
        self.assertEqual(run(self.root)[0], 0)
        self.edit("publicatii.csv", "beta", url="https://www.facebook.com/gama")
        self.fails("domeniu duplicat")

    def test_unknown_code(self):
        self.edit("publicatii.csv", "alfa", categorie="inexistent")
        self.fails("cod necunoscut în categorie")

    def test_unknown_code_in_list(self):
        self.edit("publicatii.csv", "alfa", tip="investigatie,zzz")
        self.fails("cod necunoscut în tip: 'zzz'")

    def test_unknown_county(self):
        self.edit("publicatii.csv", "beta", judete="XX")
        self.fails("cod necunoscut în judete")

    def test_local_without_counties(self):
        self.edit("publicatii.csv", "beta", judete="")
        self.fails("acoperire local fără județe")

    def test_regional_without_counties(self):
        self.edit("publicatii.csv", "beta", acoperire="regional", judete="")
        self.fails("acoperire regional fără județe")

    def test_national_with_counties(self):
        self.edit("publicatii.csv", "alfa", judete="CJ")
        self.fails("acoperire națională cu județe")

    def test_bad_date(self):
        self.edit("publicatii.csv", "alfa", data_adaugarii="2026-13-40")
        self.fails("data_adaugarii invalidă")

    def test_bad_year(self):
        self.edit("publicatii.csv", "alfa", an_infiintare="15")
        self.fails("an_infiintare")

    def test_url_cell_without_http(self):
        self.edit("publicatii.csv", "alfa", pagina_despre="alfa.example/despre")
        self.fails("pagina_despre nu începe cu http")

    def test_bad_link_in_linkuri(self):
        self.edit("publicatii.csv", "alfa", linkuri="https://ok.example fb.com/x")
        self.fails("link invalid în linkuri")

    def test_short_description_too_long(self):
        self.edit("publicatii.csv", "alfa", descriere_scurta="x" * 91)
        self.fails("maximum 90")

    def test_short_description_at_limit_passes(self):
        self.edit("publicatii.csv", "alfa", descriere_scurta="x" * 90)
        self.assertEqual(run(self.root)[0], 0)

    def test_followers_unknown_slug(self):
        self.edit("urmaritori.csv", "alfa", slug="necunoscut")
        self.fails("slug necunoscut")

    def test_followers_unknown_network(self):
        self.edit("urmaritori.csv", "alfa", retea="myspace")
        self.fails("rețea necunoscută")

    def test_followers_not_integer(self):
        self.edit("urmaritori.csv", "alfa", valoare="1,5k")
        self.fails("nu este număr întreg")

    def test_followers_bad_date(self):
        self.edit("urmaritori.csv", "alfa", data="31.10.2025")
        self.fails("dată invalidă")

    def test_forbidden_row_bad(self):
        (self.root / "colectare-interzisa.csv").write_text(
            "gazda,motiv,data,nota\nhttps://x.example/p,,2026-99-99,\n", encoding="utf-8")
        code, out = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("fără schemă", out)
        self.assertIn("lipsește motivul", out)
        self.assertIn("dată invalidă", out)


if __name__ == "__main__":
    unittest.main()
