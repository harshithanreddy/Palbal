"""Question 3: work-suitability coverage."""
from __future__ import annotations

import numpy as np
import pandas as pd


def work_cols(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("work_")]


def level_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Rows: work types. Columns: levels 1..max. Cell: number of Pals at exactly that level."""
    cols = work_cols(df)
    top = int(df[cols].to_numpy().max())
    data = {c[5:]: [int((df[c] == lv).sum()) for lv in range(1, top + 1)] for c in cols}
    return pd.DataFrame(data, index=range(1, top + 1)).T.rename_axis("work_type")


def coverage_summary(df: pd.DataFrame, top_n: int = 5) -> pd.DataFrame:
    rows = []
    for c in work_cols(df):
        lv = df[c][df[c] > 0].sort_values(ascending=False)
        have = set(lv.unique())
        top = int(lv.max())
        rows.append({
            "work_type": c[5:],
            "pals": len(lv),
            "max_level": top,
            "pals_at_max_level": int((lv == top).sum()),
            "gap_levels": [x for x in range(1, top + 1) if x not in have],
            "top5_share_of_capacity": round(float(lv.iloc[:top_n].sum() / lv.sum()), 3),
            "mean_level": round(float(lv.mean()), 2),
        })
    return pd.DataFrame(rows).sort_values("pals").reset_index(drop=True)


def breadth_table(df: pd.DataFrame) -> pd.DataFrame:
    cols = work_cols(df)
    out = df[["code", "name", "rarity", "n_work_types"]].copy()
    out["total_work_levels"] = df[cols].sum(axis=1)
    out["max_work_level"] = df[cols].max(axis=1)
    return out


def breadth_outliers(breadth: pd.DataFrame) -> dict:
    q1, q3 = breadth["n_work_types"].quantile([.25, .75])
    hi = q3 + 1.5 * (q3 - q1)
    return {"q1": float(q1), "q3": float(q3), "upper_fence": float(hi),
            "broad": breadth.loc[breadth["n_work_types"] > hi].sort_values("n_work_types", ascending=False),
            "none": breadth.loc[breadth["n_work_types"] == 0]}
