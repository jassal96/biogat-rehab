"""Assign whole subjects to folds. Run on a validated manifest."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from biogat.data.split import write_split


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/manifest.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/split.csv"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        rows = write_split(args.input, args.output, args.seed)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    for (dataset, fold), count in sorted(Counter((r["dataset"], r["split"]) for r in rows).items()):
        print(dataset, fold, count, "recordings")


if __name__ == "__main__":
    main()
