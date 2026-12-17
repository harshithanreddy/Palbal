"""Question 2: tuning residuals with median-based baselines.

Two baselines, deliberately different:
  A. median power of the Pal's rarity group
  B. running median of power over the k nearest Pals by breeding rank (excluding itself)
Residuals are scaled by the median absolute deviation (robust z). A Pal is flagged only when
both baselines agree it is an outlier. A large residual is a lead, not a verdict.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def robust_z(resid: pd.Series) -> pd.Series:
    med = resid.median()
    mad = (resid - med).abs().median() * 1.4826
    return (resid - med) / mad


def rarity_median_residual(df: pd.DataFrame, col: str = "power") -> pd.Series:
    return df[col] - df.groupby("rarity")[col].transform("median")


def running_median_residual(df: pd.DataFrame, col: str = "power", order: str = "rank", k: int = 30) -> pd.Series:
    # Many Pals share a power value; break ties by code so results do not depend on row order or library version.
    d = df.sort_values([order, "code"] if "code" in df.columns else order, kind="stable")
    v = d[col].to_numpy(dtype=float)
    n = len(v)
    out = np.empty(n)
    for i in range(n):
        s = int(max(0, min(n - (k + 1), i - k // 2)))
        w = np.delete(v[s:s + k + 1], i - s)  # i is always inside the clamped window
        out[i] = v[i] - np.median(w)
    return pd.Series(out, index=d.index).reindex(df.index)


def zmean_composite(df: pd.DataFrame) -> pd.Series:
    z = (df[["hp", "attack", "defense"]] - df[["hp", "attack", "defense"]].mean()) / df[["hp", "attack", "defense"]].std()
    return z.mean(axis=1)


def run_tuning(df: pd.DataFrame, z_cut: float = 2.0) -> pd.DataFrame:
    out = df[["code", "name", "rarity", "rank", "element1", "power"]].copy()
    out["resid_rarity"] = rarity_median_residual(df)
    out["resid_rank"] = running_median_residual(df)
    out["z_rarity"] = robust_z(out["resid_rarity"])
    out["z_rank"] = robust_z(out["resid_rank"])
    out["z_mean"] = (out["z_rarity"] + out["z_rank"]) / 2
    out["flag"] = np.select(
        [(out["z_rarity"] >= z_cut) & (out["z_rank"] >= z_cut), (out["z_rarity"] <= -z_cut) & (out["z_rank"] <= -z_cut)],
        ["above trend (both baselines)", "below trend (both baselines)"], default="")
    return out
