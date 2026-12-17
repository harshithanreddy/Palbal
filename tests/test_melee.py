"""Melee loader and sensitivity tests, on synthetic melee values only (no real melee data is bundled)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.dominance import dominance_matrix, feature_cols, tier_schemes
from palaudit.melee import add_melee, load_melee, power_variants, sensitivity

DATA = load_dataset()
AUD = analysis_frame(build_pal_frame(DATA)).reset_index(drop=True)


def synthetic_file(offset=0, **cols):
    t = pd.DataFrame({"name": AUD["name"], "deck": AUD["deck"], "melee_attack": AUD["attack"] + offset,
                      "hp": AUD["hp"], "shot_attack": AUD["attack"], "defense": AUD["defense"]})
    for k, v in cols.items():
        t[k] = v
    return t


class TestLoader(unittest.TestCase):
    def test_full_match_by_deck_and_validation_passes(self):
        m, rep = load_melee(synthetic_file(), AUD)
        self.assertTrue(rep["ok"]); self.assertEqual(rep["matched"], 288)
        self.assertEqual(rep["checked_columns"], ["hp", "shot_attack", "defense"])

    def test_base_pal_deck_polluted_by_name_letter_does_not_collide_with_its_variant(self):
        """Regression: a scrape read 'No.096' + 'Beakon' as deck '096B', colliding with Beakon Cryst (096B)."""
        t = synthetic_file()
        for base in ["Beakon", "Bushi", "Broncherry", "Blazehowl", "Bellanoir", "Blazamut"]:
            d = str(AUD.loc[AUD["name"] == base, "deck"].iloc[0])
            t.loc[t["name"] == base, "deck"] = d.zfill(3) + "B"
        m, rep = load_melee(t, AUD)
        self.assertTrue(rep["ok"], rep)
        self.assertEqual(rep["matched"], 288)

    def test_names_only_works_and_corrected_name_matches(self):
        t = synthetic_file().drop(columns=["deck", "hp", "shot_attack", "defense"])
        m, rep = load_melee(t, AUD)
        self.assertTrue(rep["ok"])
        self.assertIn("Snock Terra", set(AUD["name"]))

    def test_raw_dataset_name_also_matches(self):
        t = synthetic_file().drop(columns=["deck"])
        t.loc[t["name"] == "Snock Terra", "name"] = "Snock Lux"
        self.assertTrue(load_melee(t, AUD)[1]["ok"])

    def test_deck_zero_padding_and_hash_are_ignored(self):
        t = synthetic_file(); t["deck"] = ["#" + str(d).zfill(4) for d in t["deck"]]
        self.assertTrue(load_melee(t, AUD)[1]["ok"])

    def test_missing_duplicate_and_extra_rows_reported(self):
        t = synthetic_file().iloc[2:].reset_index(drop=True)
        t = pd.concat([t, t.iloc[[0]], pd.DataFrame([{"name": "Green Slime", "deck": "", "melee_attack": 50}])], ignore_index=True)
        m, rep = load_melee(t, AUD)
        self.assertFalse(rep["ok"])
        self.assertEqual(len(rep["missing"]), 2)
        self.assertEqual(len(rep["duplicates"]), 1)
        self.assertEqual(rep["unmatched_rows"], ["Green Slime"])

    def test_shifted_column_is_caught(self):
        t = synthetic_file(); t["hp"] = t["hp"].shift(1).fillna(0)
        m, rep = load_melee(t, AUD)
        self.assertFalse(rep["ok"]); self.assertTrue(rep["mismatches"])

    def test_alias_headers_and_bad_values(self):
        t = synthetic_file().rename(columns={"melee_attack": "Melee Attack", "shot_attack": "Shot Attack", "defense": "Defence", "hp": "HP"})
        t.loc[0, "Melee Attack"] = -3
        m, rep = load_melee(t, AUD)
        self.assertEqual(len(rep["bad_values"]), 1)
        with self.assertRaises(ValueError):
            load_melee(pd.DataFrame({"name": ["x"]}), AUD)


class TestSensitivity(unittest.TestCase):
    def test_melee_column_joins_dominance_features(self):
        df = add_melee(AUD, load_melee(synthetic_file(), AUD)[0])
        self.assertIn("melee", feature_cols(df))
        self.assertNotIn("melee", feature_cols(AUD))

    def test_melee_equal_to_shot_changes_no_dominance_result(self):
        df = add_melee(AUD, load_melee(synthetic_file(), AUD)[0])
        c = df[~df["no_work_suitability"]].reset_index(drop=True)
        comp = tier_schemes(c)["rarity band"]
        self.assertTrue((dominance_matrix(c, comp) == dominance_matrix(c.drop(columns=["melee"]), comp)).all())

    def test_high_melee_protects_a_pal_from_being_dominated(self):
        df = add_melee(AUD, load_melee(synthetic_file(), AUD)[0])
        c = df[~df["no_work_suitability"]].reset_index(drop=True)
        comp = tier_schemes(c)["rarity band"]
        before = dominance_matrix(c.drop(columns=["melee"]), comp)
        j = int(np.where(before.any(axis=0))[0][0])
        c.loc[j, "melee"] = c["melee"].max() + 100
        after = dominance_matrix(c, comp)
        self.assertFalse(after[:, j].any())

    def test_power_variants_formulas(self):
        d = pd.DataFrame({"hp": [100], "attack": [80], "melee": [120], "defense": [50]})
        v = power_variants(d)
        self.assertEqual(v["shot only (current)"].iloc[0], 230)
        self.assertEqual(v["mean of melee and shot"].iloc[0], 250)
        self.assertEqual(v["higher of melee and shot"].iloc[0], 270)
        self.assertEqual(v["melee and shot both counted"].iloc[0], 350)

    def test_sensitivity_runs_and_is_consistent_when_melee_equals_shot(self):
        df = add_melee(AUD, load_melee(synthetic_file(), AUD)[0])
        r = sensitivity(df)
        s = r["tuning_summary"]
        # melee == shot: shot-only, mean and higher-of are the same measure, so their results are identical
        self.assertTrue((s["rho of z vs shot-only"].iloc[:3] == 1.0).all())
        self.assertEqual(r["describe"]["melee_gt_shot"], 0)
        self.assertEqual(r["dominance"]["lost"], [])
        self.assertEqual(len(r["dominance"]["every_shot"]), 33)

    def test_sensitivity_detects_a_designed_change(self):
        rng = np.random.default_rng(1)
        df = add_melee(AUD, load_melee(synthetic_file(offset=0), AUD)[0])
        df["melee"] = (df["attack"] + rng.integers(-25, 40, len(df))).clip(lower=10)
        r = sensitivity(df)
        self.assertGreater(r["describe"]["melee_gt_shot"], 0)
        self.assertEqual(r["tuning_summary"]["power definition"].tolist(),
                         ["shot only (current)", "mean of melee and shot", "higher of melee and shot", "melee and shot both counted"])


if __name__ == "__main__":
    unittest.main()
