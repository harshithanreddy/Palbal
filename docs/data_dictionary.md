# Data dictionary

Source: `data/raw/dataset.json` (palworld-mcp, schema v2, game version 1.0.3 as recorded in the file).
"Status" says whether the meaning is read directly from the data, inferred, or still to be confirmed against the wiki's Creature Parameters documentation.

## Raw pal record (`pals[]`)

| Field | Meaning | Status |
|---|---|---|
| `code` | Internal ID, unique | observed |
| `name`, `slug` | Display name, URL slug, unique | observed |
| `deck` | Paldeck number as text; `B` suffix marks a variant; empty for collaboration entities | observed |
| `rank` | Breeding rank used by the breeding formula (verified by the 36-pair spot-check); sentinel 3100 for collaboration entities; lower means later-game. Not the condensation-star rank | observed, verified |
| `rankResult` | Whether the Pal can be produced by the rank rule. False exactly when the Pal is `ignoreCombi` or a unique-combo child (audit set: 183 true / 105 false) | observed, verified by test |
| `ignoreCombi` | Pal cannot come out of ordinary cross-breeding ("unique breed"); 28 true in the audit set | observed |
| `maleRatio` | Percent male | observed |
| `element` | List of one or two elements; Astralym is `None` | observed |
| `stats.hp/attack/defense` | Base stats. **`attack` is the Shot Attack** (checked against palworld.gg for 7 Pals; `data/external/melee_spotcheck.csv`). There is no melee value in the dataset | observed, verified |
| `friendship` | Per-friendship-level stat bonuses | to confirm |
| `captureRate`, `size`, `genus`, `food`, `workSpeed` | Capture multiplier, size class, body type, food, work speed | observed |
| `boss` | **Stat block for the boss version of the Pal, not a separate row** | observed |
| `rarity` | Ordinal progression tier, values 1-10 and 20 (20 = legendary-class Pals); official definition unconfirmed | observed; used as an ordinal only |
| (external) `melee` | Melee Attack, not in the dataset; collected from palworld.gg into `data/external/melee_attack.csv` and validated against the dataset (HP, shot attack, defence agree for all 288) | external, validated |
| `workSuitability[]` | `{work, level}`; 12 work types, levels 1-8 | observed |
| `activeSkills`, `passiveSkills`, `partnerSkill`, `drops`, `spawns`, `summary` | Descriptive; not used in the base-stat audit | observed |

Top level: `uniqueCombos` is a list of `[parentA, parentB, child]`; `directional` holds the Katress + Wixen pair keyed `CatMage|FoxMage`, whose child depends on which parent is male.

## Cleaned table (`data/processed/pals_all_flagged.csv`, `pals_audit.csv`)

One row per Pal. Names are corrected at table-build time where the dataset is wrong (`config.NAME_CORRECTIONS`: "Snock Lux" becomes "Snock Terra", confirmed by the internal code and palworld.gg); `raw_name` keeps the original. Derived columns: `has_spawns`, `wild_level_min`, `wild_level_max` (lowest and highest wild spawn level, egg entries ignored), `deck_num`, `is_variant`, `element1/2`, `n_elements`, `power` (HP + attack + defence, a simple composite), `n_work_types`, `max_work_level`, one `work_<type>` column per work type (0 = no suitability), `is_collab`, `no_paldeck_number`, `no_work_suitability`, `in_audit`.

`pals_audit.csv` contains only rows with `in_audit` true (288 Pals).
