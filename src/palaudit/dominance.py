"""Question 1: dominance within comparable acquisition tiers.

A dominates B if A >= B on HP, shot attack, defence and every work level (a work type B lacks
counts as level 0), and A is strictly better on at least one of them. Comparisons are
limited to Pals in the same acquisition tier; the tier definition is varied.
Incomplete records (no work data) are left out entirely.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

STAT_COLS = ["hp", "attack", "defense"]


def feature_cols(df: pd.DataFrame) -> list[str]:
    """HP, shot attack, defence, melee attack when the frame carries it, then every work level."""
    return STAT_COLS + (["melee"] if "melee" in df.columns else []) + [c for c in df.columns if c.startswith("work_")]


def dominance_matrix(df: pd.DataFrame, comparable: np.ndarray) -> np.ndarray:
    """D[a, b] is True when row a dominates row b and they are comparable."""
    f = df[feature_cols(df)].to_numpy()
    ge = (f[:, None, :] >= f[None, :, :]).all(-1)
    gt = (f[:, None, :] > f[None, :, :]).any(-1)
    d = ge & gt & comparable
    np.fill_diagonal(d, False)
    return d


def matched_pairs(df: pd.DataFrame, comparable: np.ndarray) -> list[tuple[str, str]]:
    f = df[feature_cols(df)].to_numpy()
    eq = (f[:, None, :] == f[None, :, :]).all(-1) & comparable
    i, j = np.where(np.triu(eq, 1))
    return [(df["name"].iloc[a], df["name"].iloc[b]) for a, b in zip(i, j)]


def same_group(labels) -> np.ndarray:
    lab = np.asarray(labels)
    return lab[:, None] == lab[None, :]


def within_window(values, width: float) -> np.ndarray:
    v = np.asarray(values, dtype=float)
    return np.abs(v[:, None] - v[None, :]) <= width


RARITY_BANDS = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 3, 9: 4, 10: 4, 20: 4}

# The game's own rarity classes as labelled on palworld.gg (read 2026-12-05): Common 1-4, Rare 5-7, Epic 8-10, Legendary 20.
RARITY_CLASS = {1: 0, 2: 0, 3: 0, 4: 0, 5: 1, 6: 1, 7: 1, 8: 2, 9: 2, 10: 2, 20: 3}


def tier_schemes(df: pd.DataFrame) -> dict[str, np.ndarray]:
    """Comparability matrices for each tier definition."""
    quint = pd.qcut(df["rank"], 5, labels=False, duplicates="drop")
    return {
        "none (all Pals)": np.ones((len(df), len(df)), dtype=bool),
        "rarity (exact)": same_group(df["rarity"]),
        "rarity band": same_group(df["rarity"].map(RARITY_BANDS)),
        "rarity class (Common/Rare/Epic/Legendary)": same_group(df["rarity"].map(RARITY_CLASS)),
        "rank quintile": same_group(quint),
        "rank window +/-200": within_window(df["rank"], 200),
    }


TIER_SCHEMES_USED = ["rarity (exact)", "rarity band", "rarity class (Common/Rare/Epic/Legendary)", "rank quintile", "rank window +/-200"]


def run_dominance(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Returns (per-Pal table, per-scheme summary, details).

    df must already exclude Pals with no work suitability.
    """
    df = df.reset_index(drop=True)
    schemes = tier_schemes(df)
    per = df[["code", "name", "rarity", "rank", "power"]].copy()
    rows, details = [], {}
    for name, comp in schemes.items():
        d = dominance_matrix(df, comp)
        per[f"dominated_by[{name}]"] = d.sum(axis=0)
        rows.append({
            "scheme": name,
            "comparable_pairs": int(np.triu(comp, 1).sum()),
            "pals_dominated": int((d.sum(axis=0) > 0).sum()),
            "share_dominated": round(float((d.sum(axis=0) > 0).mean()), 3),
            "pals_dominating": int((d.sum(axis=1) > 0).sum()),
            "matched_pairs": len(matched_pairs(df, comp)),
        })
        details[name] = d
    flags = np.column_stack([per[f"dominated_by[{s}]"].to_numpy() > 0 for s in TIER_SCHEMES_USED])
    per["n_schemes_dominated"] = flags.sum(axis=1)
    per["dominance_status"] = np.select(
        [per["n_schemes_dominated"] == len(TIER_SCHEMES_USED), per["n_schemes_dominated"] > 0],
        ["dominated in every tier definition", "dominated only under some tier definitions"],
        default="not dominated")
    # nearest strong dominator (rarity band scheme): the dominator with the highest power
    d = details["rarity band"]
    best = []
    for b in range(len(df)):
        doms = np.where(d[:, b])[0]
        best.append(df["name"].iloc[doms[np.argmax(df["power"].iloc[doms].to_numpy())]] if len(doms) else "")
    per["example_dominator[rarity band]"] = best
    return per, pd.DataFrame(rows), details
