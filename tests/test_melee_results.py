"""Pins the results documented from the real melee file (data/external/melee_attack.csv, collected from palworld.gg)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.melee import attach_melee, load_melee, sensitivity

AUD = analysis_frame(build_pal_frame(load_dataset())).reset_index(drop=True)
DF = attach_melee(AUD)
RES = sensitivity(DF)


class TestRealMeleeFile(unittest.TestCase):
    def test_file_validates_fully(self):
        m, rep = load_melee(ROOT / "data" / "external" / "melee_attack.csv", AUD)
        self.assertTrue(rep["ok"], rep)
        self.assertEqual((rep["matched"], len(rep["unmatched_rows"])), (288, 11))   # 11 = collaboration creatures
        self.assertEqual(rep["checked_columns"], ["hp", "shot_attack", "defense"])

    def test_agrees_with_the_seven_values_read_by_hand(self):
        chk = pd.read_csv(ROOT / "data" / "external" / "melee_spotcheck.csv")
        by = DF.set_index("name")["melee"]
        for _, r in chk.iterrows():
            if r["name"] in by.index:
                self.assertEqual(int(by[r["name"]]), int(r["melee_attack"]), r["name"])

    def test_melee_and_shot_are_genuinely_different_stats(self):
        d = RES["describe"]
        self.assertEqual((d["melee_gt_shot"], d["melee_eq_shot"], d["melee_lt_shot"]), (123, 39, 126))
        self.assertLess(d["spearman"], 0.5)


class TestDocumentedConclusions(unittest.TestCase):
    def test_dominance_33_becomes_24_and_nothing_new(self):
        dm = RES["dominance"]
        self.assertEqual((len(dm["every_shot"]), len(dm["every_melee"])), (33, 24))
        self.assertEqual(dm["lost"], ["Amione", "Cinnamoth", "Direhowl", "Flopie", "Galeclaw", "Leezpunk",
                                      "Loupmoon", "Muffly", "Ribbuny Botan"])
        self.assertEqual(dm["new"], [])

    def test_astralym_and_panthalus_flagged_under_every_definition(self):
        for vn, t in RES["tuning"].items():
            flagged = set(t.loc[t["flag"].str.startswith("above"), "name"])
            self.assertTrue({"Astralym", "Panthalus"} <= flagged, vn)

    def test_gloopie_primo_and_dynamoff_stay_among_ten_furthest_below(self):
        for vn, t in RES["tuning"].items():
            bottom = set(t.nsmallest(10, "z_mean")["name"])
            self.assertTrue({"Gloopie Primo", "Dynamoff"} <= bottom, vn)

    def test_dragon_above_trend_under_every_definition(self):
        for vn, e in RES["elements"].items():
            d = e[e["element"] == "Dragon"].iloc[0]
            self.assertTrue(d["resid_ci_low"] > 0, vn)


if __name__ == "__main__":
    unittest.main()
