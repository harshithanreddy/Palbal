"""Breeding model as documented by the dataset's source project (unverified until the
reference-calculator spot-check in docs/open_items.md is done).

  child rank = floor((rankA + rankB + 1) / 2)
  child      = eligible Pal (rank_result True) whose rank is nearest; ties go to the higher rank
  unique combos override the rank rule; one directional pair depends on parent sex
  same-species parents give that species
"""
from __future__ import annotations

from itertools import combinations_with_replacement

import pandas as pd


def audit_combos(data: dict, df: pd.DataFrame) -> list[list[str]]:
    """Unique combos whose parents and child are all in the audit set.

    Collaboration entities (Tides of Terraria) breed among themselves via 55 of the
    dataset's 136 unique combos; those are dropped with the entities.
    """
    keep = set(df.loc[df["in_audit"], "code"])
    return [c for c in data["uniqueCombos"] if all(t in keep for t in c)]


def unique_lookup(data: dict, df: pd.DataFrame | None = None) -> dict[frozenset, str]:
    combos = audit_combos(data, df) if df is not None else data["uniqueCombos"]
    return {frozenset((a, b)): c for a, b, c in combos}


def child_by_rank(df: pd.DataFrame, rank_a: int, rank_b: int) -> str:
    target = (rank_a + rank_b + 1) // 2
    pool = df.loc[df["rank_result"], ["code", "rank"]]
    dist = (pool["rank"] - target).abs()
    best = pool.loc[dist == dist.min()]
    return best.sort_values("rank", ascending=False).iloc[0]["code"]


def child(data: dict, df: pd.DataFrame, a: str, b: str, male: str | None = None) -> str:
    if a == b:
        return a
    key = f"{a}|{b}"
    for dkey, outcomes in data["directional"].items():
        if frozenset(dkey.split("|")) == frozenset((a, b)):
            if male is None:
                raise ValueError("pair outcome depends on which parent is male")
            for pa, pb, res in outcomes:
                if pa == male and {pa, pb} == {a, b}:
                    return res
    uniq = unique_lookup(data, df)
    if frozenset((a, b)) in uniq:
        return uniq[frozenset((a, b))]
    ranks = df.set_index("code")["rank"]
    return child_by_rank(df, int(ranks[a]), int(ranks[b]))


def all_pairs(df: pd.DataFrame):
    return combinations_with_replacement(df["code"].tolist(), 2)


# ---------------------------------------------------------------- fast engine (Question 5)
import numpy as np


def child_matrix(data: dict, df: pd.DataFrame):
    """Child index for every unordered parent pair, as an n x n matrix over df's rows.

    Applies the rank rule, then unique-combo overrides, then same-species. The one directional
    pair is returned as extra edges (both possible outcomes) because sex is not modelled here.
    """
    df = df.reset_index(drop=True)
    codes = df["code"].tolist()
    idx = {c: i for i, c in enumerate(codes)}
    ranks = df["rank"].to_numpy()
    pool = df.index[df["rank_result"]].to_numpy()
    pool = pool[np.argsort(ranks[pool])]
    pr = ranks[pool]
    target = (ranks[:, None] + ranks[None, :] + 1) // 2
    pos = np.searchsorted(pr, target)
    hi = np.clip(pos, 0, len(pr) - 1)
    lo = np.clip(pos - 1, 0, len(pr) - 1)
    # nearest eligible rank; ties go to the higher rank (hi)
    pick = np.where(np.abs(pr[lo] - target) < np.abs(pr[hi] - target), lo, hi)
    m = pool[pick]
    np.fill_diagonal(m, np.arange(len(df)))
    directional = {frozenset(k.split("|")) for k in data["directional"]}
    extra = []
    for a, b, c in audit_combos(data, df):
        i, j, k = idx[a], idx[b], idx[c]
        if frozenset((a, b)) in directional:
            extra.append((i, j, k))
            m[i, j] = m[j, i] = k  # last write wins; both outcomes are kept in `extra`
        else:
            m[i, j] = m[j, i] = k
    return m, extra


def breeding_depth(df: pd.DataFrame, m: np.ndarray, extra: list, start: np.ndarray) -> np.ndarray:
    """Minimum number of breeding generations to obtain each Pal from the `start` set (True = owned).

    Generation 0 = start set. Unreachable Pals get -1.
    """
    n = len(df)
    owned = start.copy()
    depth = np.where(owned, 0, -1)
    gen = 0
    while True:
        gen += 1
        mask = owned[:, None] & owned[None, :]
        kids = set(np.unique(m[mask]).tolist())
        kids |= {k for i, j, k in extra if owned[i] and owned[j]}
        new = np.array([k for k in kids if not owned[k]], dtype=int)
        if len(new) == 0:
            return depth
        owned[new] = True
        depth[new] = gen
