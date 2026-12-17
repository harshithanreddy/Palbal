# Open items

Status as of 2026-12-05. Nothing blocks publishing; the remaining items are optional.

| # | Item | Status | Notes |
|---|---|---|---|
| 1 | Game version versus dataset version | **Mostly resolved** | Current game version is 1.0.5 (14 Sept 2026, per the maintainer). The dataset is 1.0.3 (generated 2026-08-18). Public summaries of the 1.0.4 and 1.0.5 notes describe missions, fishing, skill-selection behaviour, UI and bug fixes, with no change to Pal base stats, breeding or work suitability. **Caveat:** this rests on excerpts and secondary summaries, not a line-by-line read of the full official notes. Say "dataset version 1.0.3" in anything published. |
| 2 | Independent Pal count | **Done** | 288, matching the audit set. palworld.gg's Pals list shows all 299 entries, including Astralym (#204) and Panthalus (#203); only its breeding calculator omits those two (297 entries). |
| 3 | Meaning of `rarity`, `rank`, `ignoreCombi`, `rankResult` | **Resolved** | `rank` is the breeding rank (verified by the spot-check and by palworld.gg). `rankResult` is false exactly for `ignoreCombi` Pals and unique-combo children (test-enforced). `rarity` matches palworld.gg for all 61 sampled Pals, and palworld.gg labels it Common (1-4), Rare (5-7), Epic (8-10), Legendary (20); that labelling is now a fifth tier definition in the dominance analysis. |
| 4 | Panthalus and Astralym: no work suitability, Astralym no element | **Done** | Confirmed genuine. |
| 5 | Breeding spot-check against an external calculator | **Done** | 36/36 against palworld.gg (`docs/spotcheck_results.md`). |
| 6 | Tie-break and rank formula | **Done** | Confirmed by the 6 tie rows and 16 ordinary rows. |
| 7 | paldb.cc has no licence; is the NOTICE attribution enough to publish? | **Done** | Cleared to publish by the maintainer. The attribution is in the dashboard footer and README; keep `data/raw/NOTICE.txt` and `LICENSE.data` with any redistribution of the dataset. |
| 8 | Are Panthalus and Astralym final records? | **Done** | Final. Real extremes (Astralym 200/200/200; Panthalus 180/120/200), not data errors. |
| 9 | Are variants meant to need long breeding routes? | **Closed** | The long routes are an artifact of a worst-case model that ignores wild catches. 80 of the 81 unique-combo children, and all 10 of the longest-route Pals, have wild spawns in the dataset. Not a finding; the memo does not use it. |
| 10 | Snock Lux versus Snock Terra | **Fixed** | The dataset's "Snock Lux" (code `ElecSnail_Ground`, Electricity + Earth) is "Snock Terra" on palworld.gg and by its code suffix. Corrected in `config.NAME_CORRECTIONS`; the raw file is untouched and `raw_name` keeps the original. Rank and rarity were already correct. |
| 11 | Add a LICENSE file for this repository's code | Open (yours) | Needed before publishing the repo. MIT is a common choice. |

| 12 | **Melee attack is not in the dataset** | **Done** | Melee was collected from palworld.gg (`data/external/melee_attack.csv`): all 288 Pals matched, HP, shot attack and defence agree with the dataset for every Pal, and 7 values read by hand agree. Results (`docs/melee_sensitivity.md`): dominance falls from 33 to 24 Pals dominated under every tier definition (9 drop out, none newly dominated); Astralym and Panthalus stay far above trend under all four power definitions; Gloopie Primo and Dynamoff stay among the ten furthest below; Dragon stays above trend. Dominance now counts melee in the main pipeline. |

## What the cross-checks cover and do not cover

- **Covered:** HP, shot attack and defence for all 288 Pals (they agree with palworld.gg's pages); breeding rank and rarity for 61 Pals; Paldeck number, rarity, all 12 work-suitability levels and elements for a further 51 Pals (zero discrepancies); work suitability for six hand-checked Pals; the rank formula, ties, unique combinations and the directional pair (36 pairs); the roster count.
- **Melee attack:** collected from palworld.gg and validated against the dataset, but it has only one independent check of its own, 7 values read by hand that all agree. Its source is the same site used for the other cross-checks.
- **Not covered:** work suitability for the remaining ~237 Pals beyond the 57 checked; skills and partner skills (never used in the audit); support and stamina stats (not used).
