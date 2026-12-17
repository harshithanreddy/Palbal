"""Data layer for the dashboard. Pure pandas, so it can be tested without Streamlit."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .clean import analysis_frame, build_pal_frame, load_dataset
from .config import PROCESSED
from .dominance import dominance_matrix, tier_schemes, TIER_SCHEMES_USED
from .melee import attach_melee

TABLE_LABELS = {"name": "Name", "deck": "Paldeck #", "rarity": "Rarity", "rank": "Breeding rank", "element1": "Element 1",
                "element2": "Element 2", "hp": "HP", "attack": "Shot attack", "melee": "Melee attack", "defense": "Defence", "power": "Power",
                "dominance_status": "Dominance", "flag": "Tuning flag", "breeding_generations": "Breeding generations"}

TABLE_COLUMNS = ["name", "deck", "rarity", "rank", "element1", "element2", "hp", "attack", "defense", "power",
                 "dominance_status", "flag", "breeding_generations"]


def table_columns(m: pd.DataFrame) -> list[str]:
    """TABLE_COLUMNS, with melee attack after shot attack when the data has it."""
    cols = list(TABLE_COLUMNS)
    if "melee" in m.columns:
        cols.insert(cols.index("attack") + 1, "melee")
    return cols


def load_master(processed: Path = PROCESSED) -> pd.DataFrame:
    path = processed / "pal_scores.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run scripts/day1_audit.py and scripts/day2_analyses.py first.")
    # keep_default_na=False: pandas would otherwise read the element value "None" (Astralym) as missing
    m = pd.read_csv(path, keep_default_na=False, na_values=[""])
    m["element2"] = m["element2"].fillna("")
    m["flag"] = m["flag"].fillna("")
    m["dominance_status"] = m["dominance_status"].fillna("not compared (no work suitability)")
    m["breeding_generations"] = m["breeding_generations"].map(lambda v: "not reachable" if v < 0 else int(v))
    return m


def filter_master(m: pd.DataFrame, elements=(), rarity=(1, 20), status="All", flagged_only=False, text="") -> pd.DataFrame:
    out = m
    if elements:
        out = out[out["element1"].isin(elements) | out["element2"].isin(elements)]
    out = out[out["rarity"].between(rarity[0], rarity[1])]
    if status != "All":
        out = out[out["dominance_status"] == status]
    if flagged_only:
        out = out[out["flag"] != ""]
    if text:
        out = out[out["name"].str.contains(text, case=False, regex=False)]
    return out


class DominanceLookup:
    """Who dominates a given Pal under each tier definition."""

    def __init__(self, audit: pd.DataFrame):
        self.complete = audit[~audit["no_work_suitability"]].reset_index(drop=True)
        self.schemes = tier_schemes(self.complete)
        self._cache: dict[str, np.ndarray] = {}
        self.names = self.complete["name"].tolist()

    def matrix(self, scheme: str) -> np.ndarray:
        if scheme not in self._cache:
            self._cache[scheme] = dominance_matrix(self.complete, self.schemes[scheme])
        return self._cache[scheme]

    def dominators(self, name: str, scheme: str = "rarity band") -> pd.DataFrame:
        cols = ["name", "rarity", "hp", "attack"] + (["melee"] if "melee" in self.complete.columns else []) + ["defense", "power"]
        if name not in self.names:
            return pd.DataFrame(columns=cols)
        j = self.names.index(name)
        rows = self.complete.loc[self.matrix(scheme)[:, j], cols]
        return rows.sort_values("power", ascending=False).reset_index(drop=True)


def work_profile(audit: pd.DataFrame, name: str) -> pd.Series:
    row = audit.loc[audit["name"] == name].iloc[0]
    s = pd.Series({c[5:].replace("_", " "): int(row[c]) for c in audit.columns if c.startswith("work_")})
    return s[s > 0].sort_values(ascending=False)


def load_audit() -> pd.DataFrame:
    return attach_melee(analysis_frame(build_pal_frame(load_dataset())).reset_index(drop=True))


def rarity_values(m: pd.DataFrame) -> list[int]:
    """Rarity takes values 1-10 and 20 only, so a plain 1-20 slider would offer values that do not exist."""
    return sorted(int(v) for v in m["rarity"].unique())


def headline_numbers(m: pd.DataFrame) -> dict:
    return {
        "audit_pals": len(m),
        "dominated_everywhere": int((m["n_schemes_dominated"] == len(TIER_SCHEMES_USED)).sum()),
        "dominated_some": int(((m["n_schemes_dominated"] > 0) & (m["n_schemes_dominated"] < len(TIER_SCHEMES_USED))).sum()),
        "tuning_flagged": int((m["flag"] != "").sum()),
        "not_reachable": int((m["breeding_generations"] == "not reachable").sum()),
    }
