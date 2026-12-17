from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "dataset.json"
PROCESSED = ROOT / "data" / "processed"

# Sentinel rank the dataset gives to entries outside the breeding system.
RANK_SENTINEL = 3100

# Display-name corrections. The raw file is never edited; names are corrected when the table is built.
# Snock Lux: the dataset's internal code is ElecSnail_Ground and the Pal is Electricity + Earth. palworld.gg lists
# the same Pal (breeding rank 1500, rarity 3) as "Snock Terra"; the code suffix agrees. Checked 2026-12-05.
NAME_CORRECTIONS = {"Snock Lux": "Snock Terra"}

# Prefix the dataset puts on summaries of Tides of Terraria collaboration entities.
COLLAB_PREFIX = "[Tides of Terraria]"
