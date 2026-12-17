# Breeding spot-check results

Checked on 2026-12-04 against **https://palworld.gg/breeding-calculator** (an external calculator; the dataset's breeding data comes from palcalc-tools and paldb.cc, so this is a different source). Record the patch or date the site displayed when you ran it: ______.

- File: `spotcheck_pairs.csv`; pairs: 36; checked: 36; matches: 36; mismatches: 0

| case | match | MISMATCH | not checked |
|---|---|---|---|
| directional (depends on male parent) | 2 | 0 | 0 |
| one legendary-tier parent | 4 | 0 | 0 |
| ordinary rank rule | 16 | 0 | 0 |
| same species | 2 | 0 | 0 |
| tie (two equally near results) | 6 | 0 | 0 |
| unique combination | 6 | 0 | 0 |

No mismatches among checked pairs.

## What this does and does not show

- It confirms the rank formula, the tie-break (higher rank wins), the unique-combination overrides, the male-parent rule for the one directional pair, and same-species behaviour, on a stratified sample of 36 pairs.
- 36 pairs cannot prove agreement on all ~41,000 pairs. Zero mismatches in 36 suggests the true mismatch rate is probably below about 8%.
- Calculators for the same game version should agree exactly, so a larger check would be worthwhile before anything beyond the explorer's routes depends on it.
