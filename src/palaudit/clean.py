"""Load the raw dataset and build the analysis table.

Exclusion rule (documented in docs/day1_audit.md):
  A roster entry is EXCLUDED from the audit if it is a Tides of Terraria
  collaboration entity. These are identified two independent ways that must agree
  (tests enforce this): summary prefix, and an empty Paldeck number.
The dataset has no raid/tower/boss rows. Its 'boss' field is a stat block describing
the boss version of each Pal, not a separate roster entry.
Pals with no work suitability (Panthalus, Astralym; confirmed genuine, not missing data) are KEPT but flagged
`no_work_suitability`, and left out of dominance, where the work comparison does not apply.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .config import COLLAB_PREFIX, NAME_CORRECTIONS, RANK_SENTINEL, RAW


def load_dataset(path: Path | str = RAW) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def work_slug(name: str) -> str:
    return "work_" + re.sub(r"[^a-z]+", "_", name.lower()).strip("_")


def work_types(data: dict) -> list[str]:
    return sorted({w["work"] for p in data["pals"] for w in p.get("workSuitability", [])})


def wild_levels(pal: dict) -> tuple[float, float]:
    """Lowest and highest wild spawn level, ignoring egg entries. (nan, nan) if the Pal has no wild spawn."""
    vals = []
    for s in pal.get("spawns", []):
        if "egg" in str(s.get("location", "")).lower():
            continue
        vals += [int(x) for x in re.findall(r"\d+", str(s.get("level", "")))]
    return (float(min(vals)), float(max(vals))) if vals else (float("nan"), float("nan"))


def is_collab(pal: dict) -> bool:
    return pal["summary"].startswith(COLLAB_PREFIX)


def build_pal_frame(data: dict) -> pd.DataFrame:
    """One row per roster entry (all 299), with exclusion and quality flags."""
    wtypes = work_types(data)
    rows = []
    for p in data["pals"]:
        work = {w["work"]: w["level"] for w in p.get("workSuitability", [])}
        elems = p["element"]
        row = {
            "code": p["code"],
            "name": NAME_CORRECTIONS.get(p["name"], p["name"]),
            "raw_name": p["name"],
            "deck": p["deck"],
            "deck_num": int(re.match(r"\d+", p["deck"]).group()) if p["deck"] else None,
            "is_variant": p["deck"].endswith("B"),
            "rank": p["rank"],
            "rarity": int(p["rarity"]),
            "rank_result": p["rankResult"],
            "ignore_combi": p["ignoreCombi"],
            "male_ratio": p["maleRatio"],
            "element1": elems[0],
            "element2": elems[1] if len(elems) > 1 else None,
            "n_elements": len(elems),
            "hp": p["stats"]["hp"],
            "attack": p["stats"]["attack"],  # this is the Shot Attack; the dataset has no melee value
            "defense": p["stats"]["defense"],
            "capture_rate": p["captureRate"],
            "size": p["size"],
            "genus": p.get("genus"),
            "workspeed": p["workSpeed"],
            "food": p["food"],
            "n_work_types": len(work),
            "max_work_level": max(work.values()) if work else 0,
            "has_spawns": bool(p.get("spawns")),
            "wild_level_min": wild_levels(p)[0],
            "wild_level_max": wild_levels(p)[1],
            "n_passives": len(p.get("passiveSkills", [])),
        }
        for w in wtypes:
            row[work_slug(w)] = work.get(w, 0)
        rows.append(row)
    df = pd.DataFrame(rows)
    df["power"] = df["hp"] + df["attack"] + df["defense"]
    df["is_collab"] = [is_collab(p) for p in data["pals"]]
    df["no_paldeck_number"] = df["deck"].eq("")
    df["no_work_suitability"] = df["n_work_types"].eq(0)
    df["in_audit"] = ~df["is_collab"]
    return df


def exclusion_summary(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[~df["in_audit"], ["code", "name", "deck", "rank", "rarity"]]


def analysis_frame(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[df["in_audit"]].reset_index(drop=True)


def sentinel_rank_count(df: pd.DataFrame) -> int:
    return int((df["rank"] == RANK_SENTINEL).sum())
