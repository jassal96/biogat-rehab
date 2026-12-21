"""Dataset acquisition check — P1.1.

This environment has no live network access, and the datasets' official
sources (univpm.it authors' contact / University of Idaho release page)
could not be reached at time of original acquisition (see
docs/data_formats.md "Provenance" section for the full account: both
returned 403 Forbidden, and the data actually on disk was sourced from a
third-party mirror published alongside the EGCN paper's code repo,
github.com/bruceyo/EGCN).

This script does NOT download anything. It validates that data already
placed under data/raw/kimore/ and data/raw/uiprmd/ is present and contains
the expected file type, and prints the documented source for the human
record. If the data is missing, it reports exactly what a human needs to
do to obtain it manually — it does not fabricate a working download.
"""
from pathlib import Path

KIMORE_DIR = Path("data/raw/kimore")
UIPRMD_DIR = Path("data/raw/uiprmd")

DOCUMENTED_SOURCE = (
    "Third-party mirror via the EGCN paper's code repo "
    "(github.com/bruceyo/EGCN), NOT the official univpm.it / uidaho.edu "
    "releases -- both returned 403 Forbidden at time of acquisition. "
    "See docs/data_formats.md 'Provenance' section for full details."
)


def check_dataset(name: str, directory: Path, extension: str = ".skeleton") -> int:
    if not directory.exists():
        print(f"[{name}] MISSING: {directory} does not exist.")
        print(f"[{name}] DECISION REQUIRED: manual download needed.")
        print(f"[{name}] Documented source: {DOCUMENTED_SOURCE}")
        return 0

    files = list(directory.rglob(f"*{extension}"))
    print(f"[{name}] Found {len(files)} '{extension}' files under {directory}")
    print(f"[{name}] Source: {DOCUMENTED_SOURCE}")
    return len(files)


def main():
    print("=" * 70)
    kimore_count = check_dataset("KIMORE", KIMORE_DIR)
    print("-" * 70)
    uiprmd_count = check_dataset("UI-PRMD", UIPRMD_DIR)
    print("=" * 70)

    print(f"\nKIMORE:  {kimore_count} files on disk (Proposal Table II expects 353 base sequences)")
    print(f"UI-PRMD: {uiprmd_count} files on disk (Proposal Table II expects ~1,000 base sequences)")
    print("\nNote: raw file counts commonly exceed base sequence counts when data is")
    print("pre-segmented (one file per repetition rather than per session) -- see")
    print("docs/data_formats.md for the specific discrepancy analysis for this data.")

    if kimore_count == 0 or uiprmd_count == 0:
        print("\nFAIL: one or both datasets are missing from data/raw/.")
        return 1

    print("\nBoth datasets present. Acquisition check PASSED (data pre-existing, not freshly downloaded).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())