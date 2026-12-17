"""Run with `pytest` or `python -m unittest discover tests`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from palaudit.breeding import audit_combos, child, child_by_rank
from palaudit.clean import analysis_frame, build_pal_frame, load_dataset, work_types

DATA = load_dataset()
DF = build_pal_frame(DATA)
AUD = analysis_frame(DF)


class TestRaw(unittest.TestCase):
    def test_roster_size_matches_claim(self):
        self.assertEqual(len(DATA["pals"]), 299)
        self.assertEqual(DATA["coverage"]["pals"], 299)

    def test_game_version_recorded(self):
        self.assertTrue(DATA["gameVersion"])

    def test_codes_names_unique(self):
        self.assertEqual(DF["code"].nunique(), len(DF))
        self.assertEqual(DF["name"].nunique(), len(DF))

    def test_paldeck_numbers_unique_where_present(self):
        d = DF.loc[DF["deck"] != "", "deck"]
        self.assertEqual(d.nunique(), len(d))

    def test_stats_positive_and_present(self):
        self.assertFalse(DF[["hp", "attack", "defense"]].isna().any().any())
        self.assertTrue((DF[["hp", "attack", "defense"]] > 0).all().all())

    def test_work_levels_in_range(self):
        cols = [c for c in DF.columns if c.startswith("work_")]
        self.assertEqual(len(cols), len(work_types(DATA)))
        self.assertTrue(DF[cols].min().min() >= 0)
        self.assertTrue(DF[cols].max().max() <= 8)


class TestExclusion(unittest.TestCase):
    def test_two_signals_agree(self):
        self.assertTrue((DF["is_collab"] == DF["no_paldeck_number"]).all())

    def test_counts(self):
        self.assertEqual(int(DF["is_collab"].sum()), 11)
        self.assertEqual(len(AUD), 288)

    def test_audit_has_no_sentinel_rank(self):
        self.assertFalse((AUD["rank"] == 3100).any())

    def test_no_work_suitability_flag(self):
        self.assertEqual(sorted(AUD.loc[AUD["no_work_suitability"], "name"]), ["Astralym", "Panthalus"])

    def test_rank_ineligible_means_unique_child_or_ignorecombi(self):
        """Why rankResult is false, observed in the data: every ineligible Pal is a unique-combo child or ignoreCombi."""
        children = {c for _, _, c in audit_combos(DATA, DF)}
        inelig = AUD[~AUD["rank_result"]]
        self.assertTrue((inelig["ignore_combi"] | inelig["code"].isin(children)).all())
        self.assertFalse(AUD.loc[AUD["rank_result"], "ignore_combi"].any())
        self.assertFalse(AUD.loc[AUD["rank_result"], "code"].isin(children).any())

    def test_astralym_dominates_panthalus_on_stats(self):
        """Documents why leaving the pair out of dominance matters: it would be the only extra result."""
        s = AUD.set_index("name")[["hp", "attack", "defense"]]
        self.assertTrue((s.loc["Astralym"] >= s.loc["Panthalus"]).all())
        self.assertTrue((s.loc["Astralym"] > s.loc["Panthalus"]).any())


class TestBreedingData(unittest.TestCase):
    def test_combos_reference_known_codes(self):
        codes = set(DF["code"])
        for combo in DATA["uniqueCombos"]:
            self.assertTrue(all(c in codes for c in combo), combo)

    def test_combo_counts(self):
        self.assertEqual(len(DATA["uniqueCombos"]), 136)
        self.assertEqual(len(audit_combos(DATA, DF)), 81)

    def test_directional_pair_present(self):
        self.assertIn("CatMage|FoxMage", DATA["directional"])

    def test_same_species_gives_same_species(self):
        self.assertEqual(child(DATA, AUD, "Anubis", "Anubis"), "Anubis")

    def test_directional_needs_sex(self):
        with self.assertRaises(ValueError):
            child(DATA, AUD, "CatMage", "FoxMage")
        self.assertNotEqual(child(DATA, AUD, "CatMage", "FoxMage", male="CatMage"),
                            child(DATA, AUD, "CatMage", "FoxMage", male="FoxMage"))

    def test_rank_rule_symmetric(self):
        ranks = AUD.set_index("code")["rank"]
        sample = AUD["code"].iloc[::12].tolist()
        checked = 0
        for i, a in enumerate(sample):
            for b in sample[i + 1:]:
                self.assertEqual(child_by_rank(AUD, ranks[a], ranks[b]),
                                 child_by_rank(AUD, ranks[b], ranks[a]))
                checked += 1
        self.assertGreater(checked, 100)

    def test_rank_rule_returns_eligible_pal(self):
        eligible = set(AUD.loc[AUD["rank_result"], "code"])
        ranks = AUD.set_index("code")["rank"]
        for a, b in [(AUD["code"].iloc[0], AUD["code"].iloc[50]), (AUD["code"].iloc[100], AUD["code"].iloc[200])]:
            self.assertIn(child_by_rank(AUD, ranks[a], ranks[b]), eligible)


if __name__ == "__main__":
    unittest.main()
