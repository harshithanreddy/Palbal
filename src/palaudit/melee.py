"""Load a user-supplied melee-attack table and run the melee sensitivity analysis.

Why: the dataset's single `attack` value is the Shot Attack. Melee Attack is a separate stat. This module checks how
much the dominance, tuning and element results change when melee is counted.

Input file (CSV, header required): at minimum `name,melee_attack`. Optional columns `deck`, `hp`, `shot_attack`,
`defense`. The optional columns are compared with the dataset, which catches shifted columns or wrong rows.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .config import ROOT

from .dominance import TIER_SCHEMES_USED, run_dominance
from .elements import element_table
from .tuning import run_tuning

ALIASES = {
    "melee": "melee_attack", "melee_attack": "melee_attack", "meleeattack": "melee_attack",
    "shot": "shot_attack", "shot_attack": "shot_attack", "shotattack": "shot_attack",
    "defence": "defense", "defense": "defense", "hp": "hp", "name": "name", "deck": "deck", "number": "deck", "no": "deck",
}


def _deck_key(v) -> str:
    return str(v).strip().lstrip("#").lstrip("0").upper() if pd.notna(v) and str(v).strip() else ""


def read_table(path_or_frame) -> pd.DataFrame:
    df = path_or_frame.copy() if isinstance(path_or_frame, pd.DataFrame) else pd.read_csv(path_or_frame, keep_default_na=False, na_values=[""])
    df.columns = [ALIASES.get(str(c).strip().lower().replace(" ", "_"), str(c).strip().lower()) for c in df.columns]
    for need in ("name", "melee_attack"):
        if need not in df.columns:
            raise ValueError(f"The file needs a '{need}' column (found: {', '.join(df.columns)}).")
    return df


def load_melee(path_or_frame, audit: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Match the file to the audit Pals (by name, falling back to Paldeck number). Returns (melee by code, report)."""
    t = read_table(path_or_frame)
    t["melee_attack"] = pd.to_numeric(t["melee_attack"], errors="coerce")
    t["_deck"] = t["deck"].map(_deck_key) if "deck" in t.columns else ""
    t["_name"] = t["name"].astype(str).str.strip().str.lower()
    by_deck = {_deck_key(d): i for i, d in audit["deck"].items() if _deck_key(d)}
    by_name = {n.lower(): i for i, n in audit["name"].items()}
    raw_name = {n.lower(): i for i, n in audit["raw_name"].items()} if "raw_name" in audit.columns else {}
    matched, unmatched, dup = {}, [], []
    via = {"name": 0, "deck": 0}
    for _, r in t.iterrows():
        # Name first: it is the more reliable key. A scraped Paldeck number can be wrong (for example a name's first
        # letter read as a variant suffix), and trusting it first mis-assigned rows. Deck is the fallback.
        i = by_name.get(r["_name"], raw_name.get(r["_name"]))
        if i is not None:
            via["name"] += 1
        elif r["_deck"] and r["_deck"] in by_deck:
            i = by_deck[r["_deck"]]; via["deck"] += 1
        if i is None:
            unmatched.append(r["name"]); continue
        if i in matched:
            dup.append(audit.loc[i, "name"]); continue
        matched[i] = r
    mism = []
    for col, ours in (("hp", "hp"), ("shot_attack", "attack"), ("defense", "defense")):
        if col in t.columns:
            for i, r in matched.items():
                if pd.notna(r[col]) and int(r[col]) != int(audit.loc[i, ours]):
                    mism.append({"name": audit.loc[i, "name"], "field": col, "file": int(r[col]), "dataset": int(audit.loc[i, ours])})
    out = pd.DataFrame({"code": [audit.loc[i, "code"] for i in matched],
                        "melee": [r["melee_attack"] for r in matched.values()]})
    bad_values = out[out["melee"].isna() | (out["melee"] < 0)]
    missing = audit.loc[~audit.index.isin(matched.keys()), "name"].tolist()
    report = {"audit_pals": len(audit), "matched": len(matched), "missing": missing, "unmatched_rows": unmatched,
              "duplicates": dup, "mismatches": mism, "bad_values": bad_values["code"].tolist(),
              "checked_columns": [c for c in ("hp", "shot_attack", "defense") if c in t.columns], "matched_by": via}
    report["ok"] = not (missing or dup or mism or report["bad_values"])
    return out, report


def add_melee(audit: pd.DataFrame, melee: pd.DataFrame) -> pd.DataFrame:
    return audit.merge(melee, on="code", how="left")


DEFAULT_MELEE = ROOT / "data" / "external" / "melee_attack.csv"


def attach_melee(audit: pd.DataFrame, path=DEFAULT_MELEE) -> pd.DataFrame:
    """Add a `melee` column when the melee file exists and validates; return the frame unchanged when there is no file.

    A file that exists but fails validation raises, so a bad file can never silently change results.
    """
    if not Path(path).exists():
        return audit
    audit = audit.reset_index(drop=True)
    m, rep = load_melee(path, audit)
    if not rep["ok"]:
        raise ValueError(f"{path} failed validation: missing={rep['missing'][:5]}, duplicates={rep['duplicates'][:5]}, "
                         f"mismatches={rep['mismatches'][:3]}, bad_values={rep['bad_values'][:5]}")
    return add_melee(audit, m)


def power_variants(df: pd.DataFrame) -> dict[str, pd.Series]:
    hp, sh, me, de = df["hp"], df["attack"], df["melee"], df["defense"]
    return {
        "shot only (current)": hp + sh + de,
        "mean of melee and shot": hp + (sh + me) / 2 + de,
        "higher of melee and shot": hp + np.maximum(sh, me) + de,
        "melee and shot both counted": hp + sh + me + de,
    }


def _dominance_compare(audit: pd.DataFrame) -> dict:
    complete = audit[~audit["no_work_suitability"]].reset_index(drop=True)
    p0, s0, _ = run_dominance(complete.drop(columns=["melee"]))
    p1, s1, _ = run_dominance(complete)
    k = len(TIER_SCHEMES_USED)
    a0 = set(p0.loc[p0["n_schemes_dominated"] == k, "name"]); a1 = set(p1.loc[p1["n_schemes_dominated"] == k, "name"])
    return {"shot_only": s0, "with_melee": s1, "every_shot": a0, "every_melee": a1,
            "kept": sorted(a0 & a1), "lost": sorted(a0 - a1), "new": sorted(a1 - a0),
            "some_shot": int(((p0["n_schemes_dominated"] > 0) & (p0["n_schemes_dominated"] < k)).sum()),
            "some_melee": int(((p1["n_schemes_dominated"] > 0) & (p1["n_schemes_dominated"] < k)).sum())}


def sensitivity(audit: pd.DataFrame, focus=("Gloopie Primo", "Dynamoff", "Astralym", "Panthalus", "Fenglope", "Tarantriss")) -> dict:
    """audit must already carry a `melee` column for every Pal."""
    assert audit["melee"].notna().all(), "melee must be present for every audit Pal"
    audit = audit.reset_index(drop=True)
    out: dict = {}
    out["describe"] = {
        "melee_gt_shot": int((audit["melee"] > audit["attack"]).sum()),
        "melee_eq_shot": int((audit["melee"] == audit["attack"]).sum()),
        "melee_lt_shot": int((audit["melee"] < audit["attack"]).sum()),
        "spearman": float(spearmanr(audit["melee"], audit["attack"]).statistic),
        "mean_gap": float((audit["melee"] - audit["attack"]).mean()),
    }
    out["dominance"] = _dominance_compare(audit)
    variants = power_variants(audit)
    tun, els, rows = {}, {}, []
    base = None
    for name, p in variants.items():
        t = run_tuning(audit.assign(power=p))
        tun[name] = t
        base = t if base is None else base
        flagged = t[t["flag"] != ""]
        rows.append({"power definition": name,
                     "flagged above": int(flagged["flag"].str.startswith("above").sum()),
                     "flagged below": int(flagged["flag"].str.startswith("below").sum()),
                     "rho of z vs shot-only": round(float(spearmanr(t["z_mean"], base["z_mean"]).statistic), 2),
                     "top-10 above overlap": len(set(t.nlargest(10, "z_mean")["code"]) & set(base.nlargest(10, "z_mean")["code"])),
                     "top-10 below overlap": len(set(t.nsmallest(10, "z_mean")["code"]) & set(base.nsmallest(10, "z_mean")["code"]))})
        el = audit[audit["element1"] != "None"].reset_index(drop=True)
        tt = t.set_index("code").loc[el["code"]]
        resid = pd.Series(((tt["resid_rarity"] + tt["resid_rank"]) / 2).to_numpy(), index=el.index)
        els[name] = element_table(el.assign(power=p.loc[audit["element1"] != "None"].to_numpy()), resid)
    out["tuning_summary"] = pd.DataFrame(rows)
    out["tuning"] = tun
    out["elements"] = els
    fr = []
    for n in focus:
        r = {"name": n}
        for vn, t in tun.items():
            m = t.loc[t["name"] == n, "z_mean"]
            r[vn] = round(float(m.iloc[0]), 1) if len(m) else np.nan
        fr.append(r)
    out["focus"] = pd.DataFrame(fr)
    return out
