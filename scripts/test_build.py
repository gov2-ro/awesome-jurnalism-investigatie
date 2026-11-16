import json
import shutil
import tempfile
import unittest
from pathlib import Path

import build
import common

FIXTURE = Path(__file__).parent / "fixtures" / "valid"


class BuildTest(unittest.TestCase):
    def test_public_filter(self):
        slugs = [i["slug"] for i in build.build_data(FIXTURE)["items"]]
        self.assertEqual(slugs, ["alfa", "beta"])  # gama is propus, delta is ascuns

    def test_allow_draft_adds_propus_but_not_ascuns(self):
        slugs = [i["slug"] for i in build.build_data(FIXTURE, allow_draft=True)["items"]]
        self.assertEqual(slugs, ["alfa", "beta", "gama"])

    def items(self):
        return {i["slug"]: i for i in build.build_data(FIXTURE)["items"]}

    def test_curated_value_wins_over_profile(self):
        alfa = self.items()["alfa"]
        self.assertEqual(alfa["about_url"], "https://alfa.example/despre")  # curated; the profile says /cine-suntem
        self.assertEqual(alfa["metode_donatii"], ["paypal"])  # curated; the profile says patreon,paypal

    def test_profile_fills_empty_curated_cell(self):
        alfa = self.items()["alfa"]
        self.assertEqual(alfa["team_url"], "https://alfa.example/echipa")
        self.assertEqual(alfa["donate_url"], "https://alfa.example/sustine")
        self.assertEqual(alfa["latest_post"], "2026-11-12")

    def test_social_merges_profile_and_linkuri(self):
        social = self.items()["alfa"]["social"]
        self.assertEqual(social["facebook"], "https://www.facebook.com/alfa")  # linkuri wins
        self.assertEqual(social["instagram"], "https://www.instagram.com/alfa/")  # from the profile
        self.assertEqual(social["substack"], "https://substack.com/@alfa")

    def test_newest_follower_row_per_network(self):
        alfa = self.items()["alfa"]
        self.assertEqual(alfa["urmaritori"]["facebook"], {"valoare": 1500, "data": "2026-11-01"})
        self.assertEqual(alfa["urmaritori_total"], 1700)
        self.assertEqual(self.items()["beta"]["urmaritori_total"], 0)

    def test_manual_status_overrides_profile(self):
        self.assertEqual(self.items()["beta"]["status"], "offline")  # from the profile
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / "d"
            shutil.copytree(FIXTURE, root)
            rows = common.read_csv(root / "publicatii.csv")
            for r in rows:
                if r["slug"] == "beta":
                    r["stare"] = "arhivat"
            common.write_csv(root / "publicatii.csv", rows, common.PUBLICATII_COLS)
            beta = {i["slug"]: i for i in build.build_data(root)["items"]}["beta"]
            self.assertEqual(beta["status"], "arhivat")

    def test_generated_is_newest_data_date(self):
        self.assertEqual(build.build_data(FIXTURE)["generated"], "2026-11-16")

    def test_vocab_labels(self):
        self.assertEqual(build.build_data(FIXTURE)["vocab"]["categorie"]["investigatie"], "Investigație")

    def test_vocab_order_follows_the_csv(self):
        import csv
        with open(FIXTURE / "vocabular.csv", encoding="utf-8") as f:
            want = [r["cod"] for r in csv.DictReader(f) if r["camp"] == "categorie"]
        self.assertEqual(build.build_data(FIXTURE)["order"]["categorie"], want)

    def test_output_is_byte_stable(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "a", Path(t) / "b"
            build.write_outputs(build.build_data(FIXTURE), a)
            build.write_outputs(build.build_data(FIXTURE), b)
            for name in ("data.json", "llms.txt"):
                self.assertEqual((a / name).read_bytes(), (b / name).read_bytes())
            data = json.loads((a / "data.json").read_text(encoding="utf-8"))
            self.assertEqual(list(data), sorted(data))
            self.assertIn("[Alfa](https://alfa.example/)", (a / "llms.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
