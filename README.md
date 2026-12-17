# Palworld Pal Balance Audit

A descriptive audit of Palworld's Pal roster: dominance, tuning residuals, work-suitability coverage, elements, and breeding cost versus power. It covers base stats and work suitability only, not real-play strength. See the project proposal for goals and limits.

## Dashboard Link
https://palbal.streamlit.app/

## Quick start

```bash
pip install -r requirements.txt
python scripts/day1_audit.py        # validates data, writes data/processed/* and docs/day1_audit.md
python scripts/day2_analyses.py     # five analyses: tables, docs/figures/*.png, docs/day2_findings.md
python scripts/make_spotcheck_list.py   # parent pairs to check against an external breeding calculator
python scripts/compare_spotcheck.py     # after filling in calculator_result: docs/spotcheck_results.md
python scripts/explore.py --target Anubis --starter-rarity 2   # breeding path explorer (CLI)
python scripts/melee_sensitivity.py   # melee sensitivity: docs/melee_sensitivity.md (needs data/external/melee_attack.csv)
streamlit run app/app.py  # dashboard (needs the Day 1 and Day 2 scripts run first)
python -m unittest discover tests   # or: pytest
```

## Layout

- `data/raw/`: `dataset.json`, `LICENSE.data`, `NOTICE.txt` (unmodified)
- `data/processed/`: cleaned tables written by the scripts
- `src/palaudit/`: `clean.py` (load, flag, exclusion rule), `dominance.py`, `tuning.py`, `coverage.py`, `elements.py`, `breeding.py` (breeding model), `explorer.py` (route search), `spotcheck.py`, `plots.py`
- `app/app.py`: dashboard (tabs: overview, Pal table with filters and detail, tuning, work coverage, elements, breeding explorer, method)
- `docs/`: `day1_audit.md` and `day2_findings.md` (generated), `figures/`, `data_dictionary.md`, `open_items.md`
- `tests/`: unit tests

## Status

Days 1 and 2 are done in code: data audit, and all five analyses with sensitivity checks. The breeding explorer is built and tested (route replay against the reference function; 36/36 spot-check match against palworld.gg). The dashboard is written and its data layer is tested; its UI was smoke-tested against a stand-in for Streamlit, so check it renders as expected in a real browser. The memo comes next.

## Scope

"Power" in the tuning and element analyses is HP + **shot attack** + defence: the dataset's single attack value is the Shot Attack. Melee Attack is a separate stat. It was collected from palworld.gg (`data/external/melee_attack.csv`, collection steps in `docs/melee_howto.md`) and is counted in the **dominance** analysis. `docs/melee_sensitivity.md` repeats the tuning and element results with three other power definitions that include melee; the headline results hold. Skills, partner skills and real combat are not modelled.

## Data version

The dataset is Palworld 1.0.3. The game is now at 1.0.5; public notes for 1.0.4 and 1.0.5 mention no changes to Pal stats, breeding or work suitability (see `docs/open_items.md` for the caveat). Say "dataset version 1.0.3" in anything you publish.

## Attribution

Dataset: palworld-mcp (CC BY 4.0), data sourced from paldb.cc; breeding data from palcalc-tools (MIT); game data © Pocketpair. Melee attack values and cross-checks: palworld.gg. Palworld is a trademark of Pocketpair. This is an unofficial fan project. The dataset keeps its own licence (`data/raw/LICENSE.data`); keep `data/raw/NOTICE.txt` and `LICENSE.data` with any redistribution of it. **Add a LICENSE file for this repository's code before publishing** (MIT is a common choice).
