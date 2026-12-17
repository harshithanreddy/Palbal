import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.spotcheck import build_cases, compare

DATA = load_dataset()
AUD = analysis_frame(build_pal_frame(DATA))


class TestSpotcheck(unittest.TestCase):
    def setUp(self):
        self.cases = build_cases(DATA, AUD)

    def test_deterministic(self):
        pd.testing.assert_frame_equal(self.cases, build_cases(DATA, AUD))

    def test_covers_every_case_type(self):
        kinds = set(self.cases["case"])
        for k in ["ordinary rank rule", "tie (two equally near results)", "unique combination",
                  "directional (depends on male parent)", "same species", "one legendary-tier parent"]:
            self.assertIn(k, kinds)

    def test_directional_gives_two_different_answers(self):
        d = self.cases[self.cases["case"].str.startswith("directional")]
        self.assertEqual(len(d), 2)
        self.assertEqual(d["predicted_child"].nunique(), 2)

    def test_no_duplicate_rows(self):
        self.assertFalse(self.cases.duplicated(["parent_a", "parent_b", "male_parent"]).any())

    def test_compare_scores_match_mismatch_and_unchecked(self):
        c = self.cases.copy()
        c.loc[0, "calculator_result"] = c.loc[0, "predicted_child"].upper() + " "   # case and spacing ignored
        c.loc[1, "calculator_result"] = "Not A Pal"
        d, summ = compare(c)
        self.assertEqual(d.loc[0, "status"], "match")
        self.assertEqual(d.loc[1, "status"], "MISMATCH")
        self.assertEqual(d.loc[2, "status"], "not checked")
        self.assertEqual(int(summ[["match", "MISMATCH", "not checked"]].to_numpy().sum()), len(c))


if __name__ == "__main__":
    unittest.main()
