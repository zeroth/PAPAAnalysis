"""
Combine per-cell ratio CSVs into a single long-format CSV.

Usage:
    python ratio.py <input_dir> <output.csv>

Expects input files named cell1.csv, cell2.csv, ... in <input_dir>.
Each input must have columns:
    cycle, DR_total, PAPA_total, ratio_DR_over_PAPA, ratio_PAPA_over_DR
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

EXPECTED_COLS = [
    "cycle",
    "DR_total",
    "PAPA_total",
    "ratio_DR_over_PAPA",
    "ratio_PAPA_over_DR",
]


def natural_key(path: Path) -> int:
    """Sort cell1, cell2, ..., cell10 numerically rather than lexicographically."""
    m = re.search(r"(\d+)", path.stem)
    return int(m.group(1)) if m else 0


def combine(input_dir: Path, output_csv: Path) -> None:
    files = sorted(input_dir.glob("cell*.csv"), key=natural_key)
    if not files:
        sys.exit(f"No cell*.csv files found in {input_dir}")

    frames = []
    for f in files:
        df = pd.read_csv(f)
        missing = set(EXPECTED_COLS) - set(df.columns)
        if missing:
            sys.exit(f"{f.name} is missing columns: {sorted(missing)}")
        df.insert(0, "cell_id", f.stem.split("_")[0])  # "cell1", "cell2", ...
        frames.append(df[["cell_id", *EXPECTED_COLS]])

    combined = pd.concat(frames, ignore_index=True)
    combined.to_csv(output_csv, index=False)
    print(f"Combined {len(files)} files -> {output_csv} ({len(combined)} rows)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input_dir", type=Path, help="Directory containing cell*.csv files")
    p.add_argument("output_csv", type=Path, help="Path for the combined output CSV")
    args = p.parse_args()
    combine(args.input_dir, args.output_csv)


if __name__ == "__main__":
    main()