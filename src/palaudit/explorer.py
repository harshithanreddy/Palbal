"""Breeding path explorer (proposal section 4.5).

Given the Pals a player owns and a target Pal, find a breeding route. Two objectives:

  "steps"        few breedings, counting a shared sub-route once it is in the route. Heuristic: it
                 builds one route by minimising a tree cost (a sub-route used twice is counted twice)
                 and another by minimising generations, and returns whichever uses fewer breedings.
                 Always valid, but not proven minimal when sub-routes are shared.
  "generations"  fewest rounds of breeding, assuming any number of breedings per round. Exact.

Models breeding outcomes only: no incubation time, resources, or breeding-sex logistics beyond the
one pair whose result depends on the male parent. Every Pal has both sexes available (the dataset
has no fixed-sex Pals).
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .breeding import audit_combos, breeding_depth, child_matrix

INF = float("inf")


@dataclass
class Step:
    parent_a: str
    parent_b: str
    child: str
    male: str | None = None  # set only for the pair whose result depends on the male parent

    def text(self) -> str:
        who = f" (male: {self.male})" if self.male else ""
        return f"{self.parent_a} + {self.parent_b}{who} -> {self.child}"


@dataclass
class Route:
    target: str
    objective: str
    reachable: bool
    steps: list[Step] = field(default_factory=list)
    route_generations: int = 0
    min_generations: int | None = None
    reason: str = ""

    @property
    def n_steps(self) -> int:
        return len(self.steps)

    def text(self) -> str:
        if not self.reachable:
            return f"No route to {self.target}: {self.reason}"
        if not self.steps:
            return f"{self.target} is already owned."
        lines = [f"{i}. {s.text()}" for i, s in enumerate(self.steps, 1)]
        head = (f"Route to {self.target}: {self.n_steps} breeding(s) over {self.route_generations} generation(s) "
                f"(fewest possible generations: {self.min_generations}).")
        return "\n".join([head] + lines)


class Explorer:
    def __init__(self, data: dict, df: pd.DataFrame):
        self.df = df.reset_index(drop=True)
        self.names = self.df["name"].tolist()
        self.codes = self.df["code"].tolist()
        self.code_idx = {c: i for i, c in enumerate(self.codes)}
        self.lower = {n.lower(): i for i, n in enumerate(self.names)}
        self.m, self.extra = child_matrix(data, self.df)
        n = len(self.df)
        self.valid = np.triu(np.ones((n, n), dtype=bool), 1)  # unordered pairs of different Pals
        self.dir_pairs = set()
        for key in data["directional"]:
            a, b = (self.code_idx[c] for c in key.split("|"))
            self.valid[min(a, b), max(a, b)] = False   # outcome handled through `extra`, with the sex
            self.dir_pairs.add(frozenset((a, b)))
        self.rank_result = self.df["rank_result"].to_numpy()
        self.unique_children = {self.code_idx[c] for _, _, c in audit_combos(data, self.df)}
        self._combos = audit_combos(data, self.df)

    # ------------------------------------------------------------------ names
    def idx(self, name: str) -> int:
        i = self.lower.get(name.strip().lower())
        if i is None:
            close = difflib.get_close_matches(name, self.names, n=3, cutoff=0.5)
            raise KeyError(f"Unknown Pal '{name}'." + (f" Did you mean: {', '.join(close)}?" if close else ""))
        return i

    def _owned(self, owned) -> np.ndarray:
        mask = np.zeros(len(self.names), dtype=bool)
        for n in owned:
            mask[self.idx(n)] = True
        return mask

    # ------------------------------------------------------------------ search
    def depth(self, owned_mask: np.ndarray) -> np.ndarray:
        return breeding_depth(self.df, self.m, self.extra, owned_mask)

    def tree_cost(self, owned_mask: np.ndarray) -> np.ndarray:
        c = np.where(owned_mask, 0.0, INF)
        kids = self.m.ravel()
        while True:
            cand = np.where(self.valid, c[:, None] + c[None, :] + 1, INF)
            new = c.copy()
            np.minimum.at(new, kids, cand.ravel())
            for i, j, k in self.extra:
                new[k] = min(new[k], c[i] + c[j] + 1)
            if np.array_equal(new, c):
                return c
            c = new

    def _candidates(self, c: int):
        ii, jj = np.where((self.m == c) & self.valid)
        out = [(int(i), int(j), None) for i, j in zip(ii, jj)]
        out += [(i, j, i) for i, j, k in self.extra if k == c]  # first listed parent is the male
        return out

    def _why_unreachable(self, t: int, owned_mask: np.ndarray) -> str:
        if owned_mask.sum() < 2:
            return f"breeding needs two different Pals and you own {int(owned_mask.sum())}."
        if not self.rank_result[t] and t not in self.unique_children:
            return ("it cannot be produced by breeding (the rank rule never yields it and no fixed combination "
                    "creates it), so it has to be obtained another way.")
        if t in self.unique_children:
            parents = sorted({(self.names[self.code_idx[a]], self.names[self.code_idx[b]])
                              for a, b, c in self._combos if self.code_idx[c] == t})
            return ("it is only created by a fixed combination (" + "; ".join(f"{a} + {b}" for a, b in parents) +
                    "), and those parents cannot be obtained from the Pals you own.")
        return "none of the parent pairs that produce it can be obtained from the Pals you own."

    def route(self, owned, target: str, objective: str = "steps") -> Route:
        if objective not in ("steps", "generations"):
            raise ValueError("objective must be 'steps' or 'generations'")
        mask = self._owned(owned)
        t = self.idx(target)
        d = self.depth(mask)
        if d[t] < 0:
            return Route(self.names[t], objective, False, reason=self._why_unreachable(t, mask))
        cost = self.tree_cost(mask)
        if objective == "generations":
            return self._build_route(mask, t, d, cost, "generations", "generations")
        options = [self._build_route(mask, t, d, cost, "steps", m_) for m_ in ("steps", "generations")]
        return min(options, key=lambda r: (r.n_steps, r.route_generations))

    def _build_route(self, mask, t, d, cost, label: str, how: str) -> Route:
        steps: list[Step] = []
        done: set[int] = set(np.where(mask)[0].tolist())
        route_depth: dict[int, int] = {i: 0 for i in done}

        def key(p):
            i, j, _ = p
            by_cost = (cost[i] + cost[j], max(d[i], d[j]))
            by_gen = (max(d[i], d[j]), cost[i] + cost[j])
            return (by_cost if how == "steps" else by_gen) + (self.names[i], self.names[j])

        def build(c: int):
            if c in done:
                return
            cands = [p for p in self._candidates(c) if np.isfinite(cost[p[0]]) and np.isfinite(cost[p[1]])]
            if how == "generations":
                cands = [p for p in cands if max(d[p[0]], d[p[1]]) == d[c] - 1]
            i, j, male = min(cands, key=key)
            build(i); build(j)
            steps.append(Step(self.names[i], self.names[j], self.names[c], self.names[male] if male is not None else None))
            route_depth[c] = 1 + max(route_depth[i], route_depth[j])
            done.add(c)

        build(t)
        return Route(self.names[t], label, True, steps, route_depth[t], int(d[t]))

    def wild_info(self, name: str) -> dict | None:
        """Wild availability recorded in the dataset: spawn levels, or None if the Pal has no wild spawn."""
        row = self.df.iloc[self.idx(name)]
        if not row["has_spawns"]:
            return None
        lo, hi = row["wild_level_min"], row["wild_level_max"]
        return {"min_level": None if pd.isna(lo) else int(lo), "max_level": None if pd.isna(hi) else int(hi)}

    def reachability_table(self, owned) -> pd.DataFrame:
        """For every Pal: fewest generations and tree cost from the owned set (-1 / blank if unreachable)."""
        mask = self._owned(owned)
        d = self.depth(mask); c = self.tree_cost(mask)
        return pd.DataFrame({"name": self.names, "generations": d,
                             "tree_cost": np.where(np.isfinite(c), c, np.nan)})


def starter_pool(df: pd.DataFrame, max_rarity: int = 2) -> list[str]:
    return df.loc[df["rarity"] <= max_rarity, "name"].tolist()
