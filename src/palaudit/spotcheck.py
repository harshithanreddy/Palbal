"""Build and score the breeding spot-check against an external calculator."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .breeding import audit_combos, child, child_matrix

COLUMNS = ["case", "parent_a", "parent_b", "male_parent", "predicted_child", "calculator_result", "notes"]


def _row(case, df_by_code, a, b, pred, male=""):
    n = df_by_code["name"]
    return {"case": case, "parent_a": n[a], "parent_b": n[b], "male_parent": n[male] if male else "",
            "predicted_child": n[pred], "calculator_result": "", "notes": ""}


def build_cases(data: dict, df: pd.DataFrame, seed: int = 11, n_ordinary: int = 16, n_ties: int = 6,
                n_unique: int = 6, n_legend: int = 4) -> pd.DataFrame:
    df = df.reset_index(drop=True)
    by = df.set_index("code")
    codes = df["code"].tolist()
    rng = np.random.default_rng(seed)
    m, _ = child_matrix(data, df)
    ranks = df["rank"].to_numpy()
    pool = df.index[df["rank_result"]].to_numpy(); pool = pool[np.argsort(ranks[pool])]; pr = ranks[pool]
    target = (ranks[:, None] + ranks[None, :] + 1) // 2
    pos = np.searchsorted(pr, target)
    hi, lo = np.clip(pos, 0, len(pr) - 1), np.clip(pos - 1, 0, len(pr) - 1)
    tie = np.abs(pr[lo] - target) == np.abs(pr[hi] - target)
    uniq = {frozenset((a, b)) for a, b, _ in audit_combos(data, df)}
    directional = {frozenset(k.split("|")) for k in data["directional"]}
    legend = set(df.loc[~df["rank_result"], "code"])
    iu = np.triu_indices(len(df), 1)
    pairs = [(i, j) for i, j in zip(*iu)
             if frozenset((codes[i], codes[j])) not in uniq | directional]
    ordinary = [(i, j) for i, j in pairs if not tie[i, j] and codes[i] not in legend and codes[j] not in legend]
    ties = [(i, j) for i, j in pairs if tie[i, j]]
    legend_pairs = [(i, j) for i, j in pairs if (codes[i] in legend) != (codes[j] in legend) and not tie[i, j]]

    rows = []
    # ordinary pairs, stratified by the average parent rank so early, middle and late game are all covered
    ordinary.sort(key=lambda p: (ranks[p[0]] + ranks[p[1]]) / 2)
    chunks = np.array_split(np.arange(len(ordinary)), n_ordinary)
    for c in chunks:
        i, j = ordinary[int(rng.choice(c))]
        rows.append(_row("ordinary rank rule", by, codes[i], codes[j], codes[m[i, j]]))
    for k in rng.choice(len(ties), size=min(n_ties, len(ties)), replace=False):
        i, j = ties[int(k)]
        rows.append(_row("tie (two equally near results)", by, codes[i], codes[j], codes[m[i, j]]))
    uq = sorted(tuple(sorted((a, b))) + (c,) for a, b, c in audit_combos(data, df) if frozenset((a, b)) not in directional)
    for k in rng.choice(len(uq), size=min(n_unique, len(uq)), replace=False):
        a, b, c = uq[int(k)]
        rows.append(_row("unique combination", by, a, b, c))
    for key in data["directional"]:
        a, b = key.split("|")
        for male in (a, b):
            rows.append(_row("directional (depends on male parent)", by, a, b, child(data, df, a, b, male=male), male))
    for k in rng.choice(len(df), size=2, replace=False):
        rows.append(_row("same species", by, codes[k], codes[k], codes[k]))
    for k in rng.choice(len(legend_pairs), size=min(n_legend, len(legend_pairs)), replace=False):
        i, j = legend_pairs[int(k)]
        rows.append(_row("one legendary-tier parent", by, codes[i], codes[j], codes[m[i, j]]))
    out = pd.DataFrame(rows, columns=COLUMNS)
    out.insert(0, "id", range(1, len(out) + 1))
    return out


def _norm(s) -> str:
    return " ".join(str(s).strip().lower().split()) if pd.notna(s) else ""


def compare(filled: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (scored rows, per-case summary). Rows without a calculator result are 'not checked'."""
    d = filled.copy()
    d["status"] = np.where(d["calculator_result"].map(_norm) == "", "not checked",
                           np.where(d["calculator_result"].map(_norm) == d["predicted_child"].map(_norm), "match", "MISMATCH"))
    summ = (d.groupby("case")["status"].value_counts().unstack(fill_value=0)
            .reindex(columns=["match", "MISMATCH", "not checked"], fill_value=0).reset_index())
    return d, summ
