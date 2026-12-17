import contextlib
import runpy
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from palaudit.dashboard_data import (DominanceLookup, filter_master, headline_numbers, load_audit,
                                     load_master, rarity_values, work_profile)

M = load_master()
A = load_audit()


class TestDataLayer(unittest.TestCase):
    def test_master_shape(self):
        self.assertEqual(len(M), 288)
        self.assertEqual(M["name"].nunique(), 288)

    def test_filters(self):
        self.assertTrue(filter_master(M, elements=["Dragon"]).apply(
            lambda r: "Dragon" in (r["element1"], r["element2"]), axis=1).all())
        r = filter_master(M, rarity=(3, 4))
        self.assertTrue(r["rarity"].between(3, 4).all())
        self.assertTrue((filter_master(M, flagged_only=True)["flag"] != "").all())
        self.assertEqual(len(filter_master(M, text="lux")), int(M["name"].str.contains("lux", case=False).sum()))
        self.assertEqual(len(filter_master(M)), 288)

    def test_headline_matches_known_results(self):
        h = headline_numbers(M)
        self.assertEqual(h["audit_pals"], 288)
        self.assertEqual(h["dominated_everywhere"], 24)
        self.assertEqual(h["not_reachable"], 30)

    def test_dominators_consistent_with_status(self):
        look = DominanceLookup(A)
        every = M[M["dominance_status"] == "dominated in every tier definition"]["name"]
        for n in every.head(10):
            self.assertGreater(len(look.dominators(n)), 0, n)
        top = M.sort_values("power").iloc[-1]["name"]
        self.assertEqual(len(look.dominators("Astralym")), 0)   # no work suitability: not compared
        self.assertGreaterEqual(len(look.dominators(top, "none (all Pals)")), 0)

    def test_dominator_really_dominates(self):
        look = DominanceLookup(A)
        c = look.complete.set_index("name")
        for n in ["Chikipi", "Lamball"]:
            for dom in look.dominators(n)["name"].head(5):
                for col in ["hp", "attack", "defense"]:
                    self.assertGreaterEqual(c.loc[dom, col], c.loc[n, col])

    def test_rarity_values_are_the_real_ones(self):
        self.assertEqual(rarity_values(M), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20])

    def test_work_profile(self):
        p = work_profile(A, "Lamball")
        self.assertTrue((p > 0).all())
        self.assertEqual(len(work_profile(A, "Astralym")), 0)


class FakeStreamlit(types.ModuleType):
    """Minimal stand-in that records calls and returns each widget's default."""

    def __init__(self, choices=None):
        super().__init__("streamlit")
        self.choices = choices or {}
        self.calls = []
        self.stopped = False
        self.sidebar = self
        self.column_config = types.SimpleNamespace(ProgressColumn=lambda *a, **k: ("progress", a, k))

    def _rec(self, name, *a, **k):
        self.calls.append((name, a, k))

    def cache_data(self, *a, **k):
        return a[0] if a and callable(a[0]) else (lambda f: f)
    cache_resource = cache_data

    def tabs(self, labels):
        return [contextlib.nullcontext() for _ in labels]

    def columns(self, spec):
        n = spec if isinstance(spec, int) else len(spec)
        return [self._col() for _ in range(n)]

    def _col(self):
        outer = self

        class C(contextlib.nullcontext):
            def __getattr__(s, name):
                return lambda *a, **k: outer._widget(name, *a, **k)
        return C()

    def expander(self, *a, **k):
        return contextlib.nullcontext()

    def _widget(self, name, label="", options=None, *a, **k):
        self._rec(name, label, options, *a, **k)
        if name == "selectbox":
            return self.choices.get(k.get("key") or label, options[k.get("index", 0)] if options else None)
        if name == "select_slider":
            return k.get("value", (options[0], options[-1]))
        if name == "multiselect":
            return self.choices.get(k.get("key") or label, k.get("default") or [])
        if name == "radio":
            return self.choices.get(label, options[0])
        if name == "slider":
            return a[1] if len(a) > 1 else (k.get("value"))
        if name == "checkbox":
            return k.get("value", False)
        if name == "text_input":
            return k.get("value", "")
        return None

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: self._widget(name, *a, **k)

    def stop(self):
        self.stopped = True
        raise SystemExit

    def slider(self, label, lo, hi, value=None, **k):
        self._rec("slider", label, lo, hi, value)
        return value if value is not None else lo


def run_app(choices=None):
    fake = FakeStreamlit(choices)
    saved = sys.modules.get("streamlit")
    sys.modules["streamlit"] = fake
    try:
        runpy.run_path(str(ROOT / "app" / "app.py"), run_name="__main__")
    finally:
        if saved is None:
            del sys.modules["streamlit"]
        else:
            sys.modules["streamlit"] = saved
    return fake


class TestAppSmoke(unittest.TestCase):
    def texts(self, fake, kinds):
        return " ".join(str(c[1][0]) for c in fake.calls if c[0] in kinds and c[1])

    def test_app_runs_with_defaults(self):
        fake = run_app()
        names = {c[0] for c in fake.calls}
        for needed in ("title", "metric", "dataframe", "image", "success"):
            self.assertIn(needed, names)

    def test_unreachable_target_shows_reason(self):
        fake = run_app({"target_pal": "Jetragon"})
        self.assertIn("No route to Jetragon", self.texts(fake, {"error"}))

    def test_reachable_target_lists_steps(self):
        fake = run_app({"target_pal": "Anubis"})
        self.assertIn("breeding(s)", self.texts(fake, {"success"}))
        self.assertIn("->", self.texts(fake, {"markdown"}))

    def test_own_pals_mode_with_nothing_picked_prompts(self):
        fake = run_app({"Pals you own": "Pick my own"})
        self.assertIn("at least one", self.texts(fake, {"info"}))

    def test_default_explorer_target_is_not_already_owned(self):
        fake = run_app()
        self.assertIn("breeding(s)", self.texts(fake, {"success"}))

    def test_explorer_shows_wild_availability(self):
        fake = run_app()   # default target Anubis has wild spawns
        self.assertIn("can also be caught in the wild", self.texts(fake, {"info"}))

    def test_explorer_warns_when_no_wild_spawn(self):
        fake = run_app({"target_pal": "Astralym"})
        self.assertIn("no wild spawn", self.texts(fake, {"warning"}))

    def test_attribution_footer_present(self):
        fake = run_app()
        self.assertIn("CC BY 4.0", self.texts(fake, {"caption"}))

    def test_one_owned_pal_explains_why(self):
        fake = run_app({"Pals you own": "Pick my own", "Owned Pals": ["Teafant"], "target_pal": "Lamball"})
        self.assertIn("needs two different Pals", self.texts(fake, {"error"}))

    def test_pal_detail_for_pal_without_work_suitability(self):
        fake = run_app({"pal_detail": "Astralym"})
        self.assertIn("No work suitability", self.texts(fake, {"caption"}))


if __name__ == "__main__":
    unittest.main()
