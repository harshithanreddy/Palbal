"""Question 4: element balance with bootstrap intervals."""
from __future__ import annotations

import numpy as np
import pandas as pd

ELEMENTS = ["Normal", "Fire", "Water", "Leaf", "Electricity", "Ice", "Earth", "Dark", "Dragon"]


def bootstrap_ci(values, n_boot: int = 5000, seed: int = 42, alpha: float = 0.05) -> tuple[float, float, float]:
    v = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(v, size=(n_boot, len(v)), replace=True).mean(axis=1)
    return float(v.mean()), float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))


def has_element(df: pd.DataFrame, element: str) -> pd.Series:
    return (df["element1"] == element) | (df["element2"] == element)


def element_table(df: pd.DataFrame, resid: pd.Series | None = None) -> pd.DataFrame:
    """One row per element; dual-element Pals count under both. Pals with element 'None' are skipped."""
    overall = df["power"].mean()
    rows = []
    for e in ELEMENTS:
        m = has_element(df, e)
        mean, lo, hi = bootstrap_ci(df.loc[m, "power"])
        row = {"element": e, "pals": int(m.sum()), "primary": int((df["element1"] == e).sum()),
               "mean_power": round(mean, 1), "ci_low": round(lo, 1), "ci_high": round(hi, 1),
               "ci_excludes_overall_mean": bool(lo > overall or hi < overall)}
        if resid is not None:
            rm, rlo, rhi = bootstrap_ci(resid[m])
            row.update({"mean_resid": round(rm, 1), "resid_ci_low": round(rlo, 1), "resid_ci_high": round(rhi, 1),
                        "resid_ci_excludes_zero": bool(rlo > 0 or rhi < 0)})
        rows.append(row)
    return pd.DataFrame(rows)
