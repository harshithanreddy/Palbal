import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from palaudit.breeding import breeding_depth, child
from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.explorer import Explorer, starter_pool

DATA = load_dataset()
AUD = analysis_frame(build_pal_frame(DATA)).reset_index(drop=True)
EX = Explorer(DATA, AUD)
STARTER = starter_pool(AUD, 2)
BY_NAME = AUD.set_index("name")["code"].to_dict()


def replay(route, owned):
    """Apply a route step by step with the slow reference function; return the final owned set."""
    have = set(owned)
    for s in route.steps:
        assert s.parent_a in have and s.parent_b in have, f"parent not owned yet: {s.text()}"
        male = BY_NAME[s.male] if s.male else None
        got = child(DATA, AUD, BY_NAME[s.parent_a], BY_NAME[s.parent_b], male=male)
        assert got == BY_NAME[s.child], f"wrong result: {s.text()} gives {got}"
        have.add(s.child)
    return have


class TestExplorer(unittest.TestCase):
    def test_owned_target_needs_nothing(self):
        r = EX.route(["Lamball", "Cattiva"], "lamball")
        self.assertTrue(r.reachable); self.assertEqual(r.n_steps, 0)

    def test_unique_combo_is_one_step(self):
        a, b, c = next((a, b, c) for a, b, c in DATA["uniqueCombos"]
                       if all(x in BY_NAME.values() for x in (a, b, c)) and a != b
                       and {a, b} != {"CatMage", "FoxMage"})
        names = AUD.set_index("code")["name"]
        r = EX.route([names[a], names[b]], names[c])
        self.assertEqual(r.n_steps, 1)
        self.assertEqual(r.steps[0].child, names[c])

    def test_directional_pair_names_the_male(self):
        names = AUD.set_index("code")["name"]
        results = set()
        for code in ("CatMage_Fire", "FoxMage_Dark"):
            r = EX.route([names["CatMage"], names["FoxMage"]], names[code])
            self.assertEqual(r.n_steps, 1)
            self.assertIsNotNone(r.steps[0].male)
            results.add((r.steps[0].male, r.steps[0].child))
        self.assertEqual(len(results), 2)

    def test_routes_replay_correctly_for_both_objectives(self):
        d = EX.depth(EX._owned(STARTER))
        rng = np.random.default_rng(5)
        targets = rng.choice(np.where(d > 0)[0], size=40, replace=False)
        for objective in ("steps", "generations"):
            for t in targets:
                r = EX.route(STARTER, AUD["name"].iloc[t], objective)
                self.assertTrue(r.reachable)
                self.assertIn(AUD["name"].iloc[t], replay(r, STARTER))

    def test_generations_objective_is_exact(self):
        d = EX.depth(EX._owned(STARTER))
        for t in np.where(d > 0)[0][::9]:
            r = EX.route(STARTER, AUD["name"].iloc[t], "generations")
            self.assertEqual(r.route_generations, d[t])
            self.assertEqual(r.min_generations, d[t])

    def test_steps_objective_never_uses_more_breedings_than_generations_objective(self):
        d = EX.depth(EX._owned(STARTER))
        for t in np.where(d > 0)[0][::4]:
            n = AUD["name"].iloc[t]
            self.assertLessEqual(EX.route(STARTER, n, "steps").n_steps, EX.route(STARTER, n, "generations").n_steps)

    def test_steps_route_never_shorter_than_generations_bound(self):
        d = EX.depth(EX._owned(STARTER))
        for t in np.where(d > 0)[0][::11]:
            r = EX.route(STARTER, AUD["name"].iloc[t], "steps")
            self.assertGreaterEqual(r.route_generations, d[t])

    def test_unreachable_has_a_reason(self):
        r = EX.route(STARTER, "Jetragon")
        self.assertFalse(r.reachable)
        self.assertIn("cannot be produced by breeding", r.reason)

    def test_unique_child_with_unreachable_parents_explains_parents(self):
        owned = ["Lamball", "Cattiva"]
        d = EX.depth(EX._owned(owned))
        unreachable_children = [i for i in sorted(EX.unique_children) if d[i] < 0]
        self.assertTrue(unreachable_children)
        r = EX.route(owned, EX.names[unreachable_children[0]])
        self.assertFalse(r.reachable)
        self.assertIn("fixed combination", r.reason)
        self.assertIn("+", r.reason)

    def test_one_owned_pal_cannot_breed(self):
        r = EX.route(["Lamball"], "Anubis")
        self.assertFalse(r.reachable)
        self.assertIn("needs two different Pals", r.reason)

    def test_depth_matches_day2_engine(self):
        m, extra = __import__("palaudit.breeding", fromlist=["child_matrix"]).child_matrix(DATA, AUD)
        expected = breeding_depth(AUD, m, extra, (AUD["rarity"] <= 2).to_numpy())
        self.assertTrue((EX.depth(EX._owned(STARTER)) == expected).all())

    def test_name_lookup_is_forgiving_and_helpful(self):
        self.assertEqual(EX.idx("  lAmBaLl "), EX.idx("Lamball"))
        with self.assertRaises(KeyError) as cm:
            EX.idx("Anubiss")
        self.assertIn("Anubis", str(cm.exception))

    def test_deterministic(self):
        a = EX.route(STARTER, "Anubis").text(); b = EX.route(STARTER, "Anubis").text()
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
