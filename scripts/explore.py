"""Command-line breeding path explorer.

Examples:
  python scripts/explore.py --target Anubis --starter-rarity 2
  python scripts/explore.py --target Jetragon --owned "Lamball,Cattiva,Chikipi" --objective generations
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.explorer import Explorer, starter_pool

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--target", required=True)
ap.add_argument("--owned", help="comma-separated Pal names you already own")
ap.add_argument("--starter-rarity", type=int, help="own every Pal up to this rarity (alternative to --owned)")
ap.add_argument("--objective", choices=["steps", "generations"], default="steps")
args = ap.parse_args()

data = load_dataset()
df = analysis_frame(build_pal_frame(data))
ex = Explorer(data, df)
if args.owned:
    owned = [s for s in args.owned.split(",") if s.strip()]
elif args.starter_rarity:
    owned = starter_pool(ex.df, args.starter_rarity)
else:
    ap.error("give --owned or --starter-rarity")
try:
    print(ex.route(owned, args.target, args.objective).text())
    w = ex.wild_info(args.target)
    print(f"\nNote: {args.target} can also be caught in the wild (spawn levels {w['min_level']}-{w['max_level']}), so breeding it is optional."
          if w and w["min_level"] is not None else
          (f"\nNote: {args.target} can also be caught in the wild." if w else
           f"\nNote: the dataset records no wild spawn for {args.target}."))
except KeyError as e:
    sys.exit(str(e).strip("'\""))
