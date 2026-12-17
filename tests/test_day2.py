"""Day 2 tests: toy cases with known answers, plus checks on the real data."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from palaudit.breeding import breeding_depth, child, child_matrix
from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.coverage import coverage_summary, level_counts
from palaudit.dominance import dominance_matrix, matched_pairs, same_group
from palaudit.elements import bootstrap_ci, element_table
from palaudit.tuning import robust_z, running_median_residual

DATA = load_dataset()
AUD = analysis_frame(build_pal_frame(DATA)).reset_index(drop=True)


def toy(rows):
    return pd.DataFrame(rows, columns=["name", "hp", "attack", "defense", "work_a", "work_b"])


class TestDominance(unittest.TestCase):
    def setUp(self):
        self.df = toy([("A", 100, 100, 100, 3, 0), ("B", 90, 100, 100, 3, 0),
                       ("C", 100, 100, 100, 3, 0), ("D", 120, 80, 100, 3, 0),
                       ("E", 100, 100, 100, 2, 1)])
        self.all = np.ones((5, 5), dtype=bool)

    def test_strict_dominance(self):
        d = dominance_matrix(self.df, self.all)
        self.assertTrue(d[0, 1])      # A beats B on HP
        self.assertFalse(d[1, 0])

    def test_identical_profiles_do_not_dominate(self):
        d = dominance_matrix(self.df, self.all)
        self.assertFalse(d[0, 2] or d[2, 0])
        self.assertEqual(matched_pairs(self.df, self.all), [("A", "C")])

    def test_trade_offs_do_not_dominate(self):
        d = dominance_matrix(self.df, self.all)
        self.assertFalse(d[0, 3] or d[3, 0])   # D has more HP, A has more attack
        self.assertFalse(d[0, 4] or d[4, 0])   # E trades work_a for work_b

    def test_tier_restriction(self):
        comp = same_group(["x", "y", "x", "x", "x"])  # A and B in different tiers
        self.assertFalse(dominance_matrix(self.df, comp)[0, 1])

    def test_diagonal_empty(self):
        self.assertFalse(np.diag(dominance_matrix(self.df, self.all)).any())


class TestTuning(unittest.TestCase):
    def test_robust_z_centres_on_median(self):
        z = robust_z(pd.Series([1.0, 2, 3, 4, 100]))
        self.assertAlmostEqual(z.iloc[2], 0.0)
        self.assertGreater(z.iloc[4], 10)

    def test_running_median_zero_on_linear_trend(self):
        df = pd.DataFrame({"rank": np.arange(100), "power": np.arange(100) * 2.0})
        r = running_median_residual(df, k=10)
        self.assertTrue((r.iloc[5:95].abs() < 1e-9).all())  # symmetric interior window: median = value

    def test_running_median_edges_are_one_sided(self):
        # known limitation: at the ends the window is one-sided, so a steady trend leaves a residual
        df = pd.DataFrame({"rank": np.arange(100), "power": np.arange(100) * 2.0})
        r = running_median_residual(df, k=10)
        self.assertLess(r.iloc[0], 0)
        self.assertGreater(r.iloc[99], 0)

    def test_running_median_catches_spike(self):
        p = np.arange(100) * 2.0; p[50] += 500
        r = running_median_residual(pd.DataFrame({"rank": np.arange(100), "power": p}), k=10)
        self.assertAlmostEqual(r.iloc[50], 500.0)


class TestTieDeterminism(unittest.TestCase):
    def test_residuals_do_not_depend_on_row_order(self):
        df = AUD[["code", "power", "rank"]].copy()
        df["depth"] = (df["power"] // 40).astype(float)   # heavy ties on purpose
        base = running_median_residual(df, col="depth", order="power", k=30)
        shuffled = df.sample(frac=1, random_state=3)
        other = running_median_residual(shuffled, col="depth", order="power", k=30)
        pd.testing.assert_series_equal(base.sort_index(), other.sort_index())


class TestCoverage(unittest.TestCase):
    def test_level_counts_sum_to_pals_per_type(self):
        counts, summ = level_counts(AUD), coverage_summary(AUD).set_index("work_type")
        for t in counts.index:
            self.assertEqual(int(counts.loc[t].sum()), int(summ.loc[t, "pals"]))

    def test_every_type_has_a_max_level_pal(self):
        self.assertTrue((coverage_summary(AUD)["pals_at_max_level"] >= 1).all())


class TestElements(unittest.TestCase):
    def test_bootstrap_deterministic_and_brackets_mean(self):
        v = np.arange(50.0)
        a, b = bootstrap_ci(v), bootstrap_ci(v)
        self.assertEqual(a, b)
        self.assertLess(a[1], a[0]); self.assertGreater(a[2], a[0])

    def test_dual_element_counts_in_both(self):
        e = element_table(AUD[AUD["element1"] != "None"]).set_index("element")
        self.assertGreater(e["pals"].sum(), len(AUD) - 1)  # more memberships than Pals
        self.assertTrue((e["pals"] >= e["primary"]).all())


class TestBreedingEngine(unittest.TestCase):
    def test_matrix_matches_slow_reference(self):
        m, _ = child_matrix(DATA, AUD)
        codes = AUD["code"].tolist()
        directional = {frozenset(k.split("|")) for k in DATA["directional"]}
        rng = np.random.default_rng(0)
        checked = 0
        for _ in range(300):
            i, j = rng.choice(len(codes), 2, replace=False)
            if frozenset((codes[i], codes[j])) in directional:
                continue
            self.assertEqual(codes[m[i, j]], child(DATA, AUD, codes[i], codes[j]))
            checked += 1
        self.assertGreater(checked, 250)

    def test_matrix_symmetric(self):
        m, _ = child_matrix(DATA, AUD)
        self.assertTrue((m == m.T).all())

    def test_depth_start_is_zero_and_unreachable_is_minus_one(self):
        m, extra = child_matrix(DATA, AUD)
        start = (AUD["rarity"] <= 2).to_numpy()
        d = breeding_depth(AUD, m, extra, start)
        self.assertTrue((d[start] == 0).all())
        self.assertTrue(((d >= 0) | (d == -1)).all())
        self.assertGreater((d == -1).sum(), 0)

    def test_bigger_starter_pool_never_lengthens_routes(self):
        m, extra = child_matrix(DATA, AUD)
        small = breeding_depth(AUD, m, extra, (AUD["rarity"] <= 1).to_numpy())
        big = breeding_depth(AUD, m, extra, (AUD["rarity"] <= 3).to_numpy())
        both = (small >= 0) & (big >= 0)
        self.assertTrue((big[both] <= small[both]).all())
        self.assertTrue((big[small >= 0] >= 0).all())  # anything reachable stays reachable


if __name__ == "__main__":
    unittest.main()
