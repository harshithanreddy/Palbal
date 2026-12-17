"""Palworld Pal Balance Audit dashboard.   Run:  streamlit run app/app.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import streamlit as st

from palaudit.clean import load_dataset
from palaudit.dashboard_data import (TABLE_LABELS, table_columns, DominanceLookup, filter_master, headline_numbers,
                                     load_audit, load_master, rarity_values, work_profile)
from palaudit.explorer import Explorer, starter_pool

FIG = ROOT / "docs" / "figures"
st.set_page_config(page_title="Palworld Pal Balance Audit", layout="wide")


@st.cache_data
def master():
    return load_master()


@st.cache_data
def audit():
    return load_audit()


@st.cache_resource
def lookup():
    return DominanceLookup(audit())


@st.cache_resource
def explorer():
    from palaudit.clean import analysis_frame, build_pal_frame
    data = load_dataset()
    return Explorer(data, analysis_frame(build_pal_frame(data)))


def figure(name: str):
    p = FIG / name
    if p.exists():
        st.image(str(p))
    else:
        st.warning(f"{name} not found. Run scripts/day2_analyses.py to create it.")


try:
    m = master()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

st.title("Palworld Pal Balance Audit")
st.caption("Descriptive audit of base stats and work suitability for 288 Pals. Power = HP + shot attack + defence; dominance also counts melee attack, "
           "game version 1.0.3 as recorded in the dataset. It says nothing about real-play strength. "
           "A flagged Pal is a lead for review, not a verdict.")

tabs = st.tabs(["Overview", "Pal table", "Tuning", "Work coverage", "Elements", "Breeding explorer", "Method and limits"])

with tabs[0]:
    h = headline_numbers(m)
    c = st.columns(4)
    c[0].metric("Pals audited", h["audit_pals"])
    c[1].metric("Dominated under every tier definition", h["dominated_everywhere"])
    c[2].metric("Dominated under some tier definitions", h["dominated_some"])
    c[3].metric("Not breedable from a rarity 1-2 starter pool", h["not_reachable"])
    st.markdown("**Dominance depends on how tiers are defined.** Only the first group is a defensible list; "
                "the second changes with the tier definition. See the method tab.")
    figure("fig1_dominance.png")

with tabs[1]:
    st.subheader("Pal table")
    f = st.columns(5)
    elements = f[0].multiselect("Element", sorted(set(m["element1"]) - {"None"}))
    rv = rarity_values(m)
    rarity = f[1].select_slider("Rarity", options=rv, value=(rv[0], rv[-1]))
    status = f[2].selectbox("Dominance status", ["All"] + sorted(m["dominance_status"].unique()))
    flagged = f[3].checkbox("Tuning-flagged only", value=False)
    text = f[4].text_input("Name contains", value="")
    view = filter_master(m, elements, rarity, status, flagged, text)
    st.caption(f"{len(view)} of {len(m)} Pals")
    st.dataframe(view[table_columns(m)].rename(columns=TABLE_LABELS), hide_index=True)

    st.subheader("Pal detail")
    pick = st.selectbox("Pal", m["name"].tolist(), key="pal_detail")
    row = m[m["name"] == pick].iloc[0]
    d = st.columns(4)
    d[0].metric("Power", int(row["power"]))
    d[1].metric("Rarity", int(row["rarity"]))
    d[2].metric("Breeding rank", int(row["rank"]))
    d[3].metric("Breeding generations", str(row["breeding_generations"]))
    st.write(f"HP {int(row['hp'])}, shot attack {int(row['attack'])}, " + (f"melee attack {int(row['melee'])}, " if "melee" in row.index else "") + f"defence {int(row['defense'])}. "
             f"Tuning z-scores: rarity baseline {row['z_rarity']:.1f}, rank baseline {row['z_rank']:.1f}. "
             f"Dominance: {row['dominance_status']}.")
    prof = work_profile(audit(), pick)
    if len(prof):
        st.dataframe(prof.rename("level").rename_axis("work type").reset_index(), hide_index=True,
                     column_config={"level": st.column_config.ProgressColumn("Level (max 8)", min_value=0, max_value=8, format="%d")})
    else:
        st.caption("No work suitability recorded.")
    doms = lookup().dominators(pick)
    if len(doms):
        st.write("Dominated by (rarity-band tiers):")
        st.dataframe(doms.rename(columns={"name": "Name", "rarity": "Rarity", "hp": "HP", "attack": "Shot attack", "melee": "Melee attack",
                                          "defense": "Defence", "power": "Power"}), hide_index=True)

with tabs[2]:
    st.subheader("Tuning residuals")
    st.write("Power compared with two median baselines. Only Pals both baselines agree on are outlined; "
             "agreement between the baselines is modest.")
    st.info("Power here is HP + shot attack + defence. Repeating the analysis with four definitions that include melee attack (docs/melee_sensitivity.md): "
            "Astralym and Panthalus stay far above trend under all of them, and Gloopie Primo and Dynamoff stay among the ten furthest below. "
            "The ordering below the very top is moderately sensitive to the definition, so treat individual Pals as leads.")
    figure("fig2_tuning.png")
    flagged = m[m["flag"] != ""][["name", "rarity", "rank", "power", "z_rarity", "z_rank", "flag"]].round({"z_rarity": 1, "z_rank": 1})
    st.dataframe(flagged.rename(columns={"name": "Name", "rarity": "Rarity", "rank": "Breeding rank", "power": "Power",
                                         "z_rarity": "z (rarity baseline)", "z_rank": "z (rank baseline)", "flag": "Flag"}), hide_index=True)

with tabs[3]:
    st.subheader("Work coverage")
    figure("fig3_work_coverage.png")

with tabs[4]:
    st.subheader("Elements")
    st.write("A dual-element Pal counts under both elements. Intervals are 95% bootstrap intervals; "
             "with nine elements compared, treat flags as leads.")
    figure("fig4_elements.png")

with tabs[5]:
    st.subheader("Breeding explorer")
    ex = explorer()
    mode = st.radio("Pals you own", ["Starter pool: rarity 1-2", "Starter pool: rarity 1", "Starter pool: rarity 1-3", "Pick my own"])
    if mode == "Pick my own":
        owned = st.multiselect("Owned Pals", ex.names, default=[])
    else:
        owned = starter_pool(ex.df, {"Starter pool: rarity 1-2": 2, "Starter pool: rarity 1": 1, "Starter pool: rarity 1-3": 3}[mode])
        st.caption(f"{len(owned)} Pals owned.")
    target = st.selectbox("Target Pal", ex.names, index=ex.names.index("Anubis") if "Anubis" in ex.names else 0, key="target_pal")
    objective = st.radio("Optimise for", ["Fewest breedings", "Fewest generations"])
    if not owned:
        st.info("Pick at least one Pal you own.")
    else:
        r = ex.route(owned, target, "steps" if objective == "Fewest breedings" else "generations")
        if not r.reachable:
            st.error(f"No route to {r.target}: {r.reason}")
        elif not r.steps:
            st.success(f"{r.target} is already owned.")
        else:
            st.success(f"{r.n_steps} breeding(s) over {r.route_generations} generation(s). "
                       f"Fewest possible generations: {r.min_generations}.")
            st.markdown("\n".join(f"{i}. {s.text()}" for i, s in enumerate(r.steps, 1)))
    wild = ex.wild_info(target)
    if wild is None:
        st.warning(f"The dataset records no wild spawn for {target}, so it comes from outside this data (for example a boss, raid or event) or from breeding.")
    elif wild["min_level"] is not None:
        st.info(f"{target} can also be caught in the wild (spawn levels {wild['min_level']}-{wild['max_level']} in the dataset), so breeding it is optional. "
                "Routes here assume you obtain Pals only by breeding from the ones you list; most long routes are a worst case that real players skip.")
    else:
        st.info(f"{target} can also be caught in the wild, so breeding it is optional.")
    st.caption("Models breeding results only (not time, resources or the logistics of getting both sexes). "
               "The rank rule was checked on 36 pairs against palworld.gg. The fewest-breedings route is a heuristic and not proven minimal "
               "when sub-routes are shared; the fewest-generations route is exact.")

with tabs[6]:
    st.subheader("Method and limits")
    st.markdown("""
- **Data:** a community offline dataset (palworld-mcp, CC BY 4.0; paldb.cc, palcalc-tools, Pocketpair). Version 1.0.3.
- **Audit set:** 288 Pals. Eleven Tides of Terraria collaboration entities are excluded; Panthalus and Astralym are kept but have no work suitability (confirmed genuine) and are left out of dominance.
- **Power** (tuning and elements) is HP + **shot attack** + defence; the dataset's single attack value is the Shot Attack. **Dominance also counts melee attack**, collected from palworld.gg (all 288 Pals matched; HP, shot attack and defence agree with the dataset). Counting melee removes 9 of the 33 that shot attack alone gave dominated Pals, leaving 24. Tuning and element results were repeated with three other power definitions that include melee: the headline results hold. Skills, partner skills and real combat are not modelled.
- **Dominance** needs a tier definition; five are compared (exact rarity, rarity bands, the game's Common/Rare/Epic/Legendary classes, rank quintiles, a rank window) and the shares differ from 20% to 43%. The 33 Pals dominated under all five are the defensible list.
- **Tuning** uses two median baselines and only flags agreement. Astralym and Panthalus are confirmed final records far beyond the trend; whether that is intended is a question for a designer.
- **Breeding routes** are a worst case that ignores wild catches (280 of 288 Pals have wild spawns in the dataset). The rank rule was checked on 36 pairs, and rank and rarity on 60 Pals, against palworld.gg. Long routes are not treated as a finding.
- A Pal flagged here is a question for a designer, not a recommendation.
""")
    open_items = ROOT / "docs" / "open_items.md"
    if open_items.exists():
        with st.expander("Open items"):
            st.markdown(open_items.read_text(encoding="utf-8"))

st.divider()
st.caption("Dataset: palworld-mcp (CC BY 4.0), data sourced from paldb.cc; breeding data from palcalc-tools (MIT); game data (c) Pocketpair. "
           "Melee attack values and cross-checks: palworld.gg. Palworld is a trademark of Pocketpair; this is an unofficial fan project and is not affiliated with or endorsed by Pocketpair.")
