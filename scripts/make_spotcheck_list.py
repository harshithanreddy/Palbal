"""Write data/processed/spotcheck_pairs.csv: ~38 parent pairs and what this repo predicts.

Fill the `calculator_result` column from an external breeding calculator, then run
scripts/compare_spotcheck.py.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from palaudit.clean import analysis_frame, build_pal_frame, load_dataset
from palaudit.config import PROCESSED
from palaudit.spotcheck import build_cases

data = load_dataset()
a = analysis_frame(build_pal_frame(data))
cases = build_cases(data, a)
PROCESSED.mkdir(parents=True, exist_ok=True)
out = PROCESSED / "spotcheck_pairs.csv"
cases.to_csv(out, index=False)
print(f"wrote {out} ({len(cases)} pairs)")
print(cases["case"].value_counts().to_string())
