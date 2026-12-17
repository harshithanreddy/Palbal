"""Figures. Each figure carries one message in its title; labels are kept to a handful of Pals."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .dominance import TIER_SCHEMES_USED

GREY, BLUE, ORANGE, DARK = "#b8bec7", "#2b6cb0", "#dd6b20", "#2d3748"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 11, "axes.titleweight": "bold", "figure.dpi": 150})


def _label(ax, x, y, text, dx=6, dy=4, color=DARK):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=8, color=color,
                arrowprops=dict(arrowstyle="-", color=color, lw=.5, shrinkA=0, shrinkB=3))


def _stagger(ax, rows, color, direction):
    """Label rows (x, y, text) in a cascade so labels do not overlap. direction: +1 up, -1 down."""
    for i, (x, y, text) in enumerate(rows):
        _label(ax, x, y, text, dx=14 if direction < 0 else -14 - 6 * len(text) / 2, dy=direction * (16 + 13 * i), color=color)


def fig_dominance(per: pd.DataFrame, summary: pd.DataFrame, path):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1, 1.25]})
    s = summary.iloc[::-1]
    cols = [GREY if "none" in x else BLUE for x in s["scheme"]]
    a1.barh(s["scheme"], s["share_dominated"] * 100, color=cols)
    for i, v in enumerate(s["share_dominated"] * 100):
        a1.text(v + 0.8, i, f"{v:.0f}%", va="center", fontsize=9)
    a1.set_xlabel("Share of Pals dominated by at least one other Pal (%)")
    a1.set_title("Dominance depends heavily on how tiers are defined")
    a1.set_xlim(0, max(s["share_dominated"] * 100) * 1.15)
    col = np.select([per["n_schemes_dominated"] == len(TIER_SCHEMES_USED), per["n_schemes_dominated"] > 0], [ORANGE, BLUE], GREY)
    a2.scatter(per["rank"], per["power"], c=col, s=18, alpha=.85)
    a2.invert_xaxis()
    a2.set_xlabel("Breeding rank (axis reversed: later game to the right)")
    a2.set_ylabel("HP + shot attack + defence")
    a2.set_title("Which Pals are dominated")
    for c, t in [(GREY, "not dominated"), (BLUE, "dominated under some tier definitions"), (ORANGE, "dominated under every tier definition")]:
        a2.scatter([], [], c=c, label=t, s=18)
    a2.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_tuning(t: pd.DataFrame, path, n_extreme: int = 8, n_label: int = 4):
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.scatter(t["rank"], t["power"], c=GREY, s=16, alpha=.8)
    hi = t.nlargest(n_extreme, "z_mean"); lo = t.nsmallest(n_extreme, "z_mean")
    for sub, color, lab in [(hi, ORANGE, f"{n_extreme} furthest above trend"), (lo, BLUE, f"{n_extreme} furthest below trend")]:
        both = sub["flag"] != ""
        ax.scatter(sub["rank"][~both], sub["power"][~both], c=color, s=30, label=lab)
        ax.scatter(sub["rank"][both], sub["power"][both], c=color, s=44, edgecolors="black", linewidths=1.2)
        rows = [(r["rank"], r["power"], r["name"]) for _, r in sub.head(n_label).iterrows()]
        if color == BLUE:
            _stagger(ax, rows, color, -1)
        else:
            for i, (x, y_, t_) in enumerate(rows):
                _label(ax, x, y_, t_, dx=8, dy=6 if i % 2 == 0 else -12, color=color)
    ax.scatter([], [], c="white", edgecolors="black", s=44, label="outlined: both baselines agree (>= 2.0 robust units)")
    ax.invert_xaxis(); ax.set_ylim(bottom=120)
    ax.set_xlabel("Breeding rank (axis reversed: later game to the right)"); ax.set_ylabel("HP + shot attack + defence")
    ax.set_title("Pals furthest from the tier trend")
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_coverage(counts: pd.DataFrame, summary: pd.DataFrame, path):
    order = summary["work_type"].tolist()  # fewest Pals first = top row
    c = counts.loc[order]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.imshow(c.to_numpy(), cmap="Blues", aspect="auto")
    ax.set_xticks(range(c.shape[1])); ax.set_xticklabels(c.columns)
    ax.set_yticks(range(len(c))); ax.set_yticklabels([o.replace("_", " ") for o in c.index])
    mx = c.to_numpy().max()
    for i in range(c.shape[0]):
        for j in range(c.shape[1]):
            v = c.iat[i, j]
            ax.text(j, i, "·" if v == 0 else v, ha="center", va="center", fontsize=9,
                    color="white" if v > mx * .55 else DARK)
    ax.set_xlabel("Work level"); ax.set_title("Number of Pals at each work level (types with fewest Pals at the top)")
    for s in ax.spines.values(): s.set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_elements(e: pd.DataFrame, overall_power: float, path):
    e = e.sort_values("pals")
    y = np.arange(len(e))
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(12, 4.4), sharey=True)
    a1.barh(y, e["pals"], color=GREY, label="any element slot")
    a1.barh(y, e["primary"], color=BLUE, label="primary element")
    a1.set_yticks(y); a1.set_yticklabels(e["element"]); a1.set_xlabel("Pals"); a1.set_title("Roster count")
    a1.legend(frameon=False, fontsize=8, loc="lower right")
    a2.errorbar(e["mean_power"], y, xerr=[e["mean_power"] - e["ci_low"], e["ci_high"] - e["mean_power"]], fmt="o", color=DARK, capsize=3)
    a2.axvline(overall_power, color=GREY, ls="--"); a2.set_xlabel("Mean HP + shot attack + defence (95% bootstrap CI)"); a2.set_title("Raw strength")
    a3.errorbar(e["mean_resid"], y, xerr=[e["mean_resid"] - e["resid_ci_low"], e["resid_ci_high"] - e["mean_resid"]], fmt="o", color=ORANGE, capsize=3)
    a3.axvline(0, color=GREY, ls="--"); a3.set_xlabel("Mean residual vs tier trend (95% bootstrap CI)"); a3.set_title("Strength after adjusting for tier")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_breeding(df: pd.DataFrame, depth: np.ndarray, resid_z: pd.Series, is_child: np.ndarray, path,
                 n_extreme: int = 8, n_label: int = 4):
    """x = power, y = breeding generations. Triangles are Pals made only by a fixed unique combination."""
    rng = np.random.default_rng(7)
    reach = depth >= 0
    top = depth.max() + 2
    y = np.where(reach, depth, top) + rng.uniform(-.18, .18, len(df))
    z = resid_z.reindex(range(len(df)))
    long_idx = z.nlargest(n_extreme).index.to_numpy(); short_idx = z.nsmallest(n_extreme).index.to_numpy()
    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    x = df["power"].to_numpy()
    ax.scatter(x[~is_child], y[~is_child], c=GREY, s=16, alpha=.8, label="other Pals")
    ax.scatter(x[is_child], y[is_child], c=GREY, s=26, marker="^", alpha=.9, label="made only by a unique combination")
    for idx, color, lab in [(long_idx, ORANGE, f"{n_extreme} with the longest route for their power"),
                            (short_idx, BLUE, f"{n_extreme} with the shortest route for their power")]:
        m = is_child[idx]
        ax.scatter(x[idx][~m], y[idx][~m], c=color, s=36, label=lab)
        ax.scatter(x[idx][m], y[idx][m], c=color, s=50, marker="^")
        for i, j in enumerate(idx[:n_label]):
            _label(ax, x[j], y[j], df["name"].iloc[j], dx=-70 if color == ORANGE else 12,
                   dy=14 + 11 * (i % 2) if color == ORANGE else -16 - 14 * i, color=color)
    ticks = list(range(0, int(depth.max()) + 1)) + [top]
    ax.set_yticks(ticks); ax.set_yticklabels([str(t) for t in ticks[:-1]] + ["not reachable"])
    ax.set_xlabel("HP + shot attack + defence"); ax.set_ylabel("Breeding generations from a rarity 1-2 starter pool")
    ax.set_title("Breeding route length versus power")
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
