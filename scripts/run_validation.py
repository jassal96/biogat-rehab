"""Run all automated validation checks against every file in data/manifest.csv
and write data/validation_report.json -- P1.3 / PROMPT-006.

Label data does not exist in this project yet (confirmed by direct search of
data/raw/), so check_label_in_valid_range will report SKIPPED for every file,
not a fake pass. This is surfaced explicitly in the summary, not hidden.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from biogat.data.validate import (
    EXPECTED_JOINTS,
    check_frame_count_reasonable,
    check_joint_count,
    check_label_in_valid_range,
    check_no_duplicate_sequences,
    check_no_nan_inf,
    parse_skeleton_file,
)

MANIFEST = Path("data/manifest.csv")
OUT = Path("data/validation_report.json")

# Documented, chosen thresholds -- not derived from the papers, flagged as an
# assumption. Real KIMORE/UI-PRMD sequences observed so far range roughly
# 70-300 frames; bounds set generously wide to catch genuine corruption
# (near-empty or absurdly long files) without false-flagging normal variation.
MIN_FRAMES = 10
MAX_FRAMES = 2000


def main():
    with MANIFEST.open() as fh:
        rows = list(csv.DictReader(fh))

    per_file_results = {}
    summary = {
        "parse": {"pass": 0, "fail": 0},
        "no_nan_inf": {"pass": 0, "fail": 0},
        "joint_count": {"pass": 0, "fail": 0},
        "label_in_range": {"pass": 0, "fail": 0, "skipped": 0},
        "frame_count_reasonable": {"pass": 0, "fail": 0},
    }

    for row in rows:
        dataset = row["dataset"]
        path = row["relative_path"]

        if dataset not in EXPECTED_JOINTS:
            per_file_results[path] = {"parse_error": "Unsupported dataset"}
            summary["parse"]["fail"] += 1
            continue

        file_result = {}
        try:
            array = parse_skeleton_file(path, dataset)
            summary["parse"]["pass"] += 1
        except (ValueError, OSError) as exc:
            summary["parse"]["fail"] += 1
            file_result["parse_error"] = str(exc)
            per_file_results[path] = file_result
            continue

        ok, reason = check_no_nan_inf(array)
        file_result["no_nan_inf"] = {"pass": ok, "reason": reason}
        summary["no_nan_inf"]["pass" if ok else "fail"] += 1

        ok, reason = check_joint_count(array, EXPECTED_JOINTS[dataset])
        file_result["joint_count"] = {"pass": ok, "reason": reason}
        summary["joint_count"]["pass" if ok else "fail"] += 1

        ok, reason = check_label_in_valid_range(None, dataset)  # no label data yet
        file_result["label_in_range"] = {"pass": ok, "reason": reason}
        if "SKIPPED" in reason:
            summary["label_in_range"]["skipped"] += 1
        else:
            summary["label_in_range"]["pass" if ok else "fail"] += 1

        ok, reason = check_frame_count_reasonable(array, MIN_FRAMES, MAX_FRAMES)
        file_result["frame_count_reasonable"] = {"pass": ok, "reason": reason}
        summary["frame_count_reasonable"]["pass" if ok else "fail"] += 1

        per_file_results[path] = file_result

    duplicates = check_no_duplicate_sequences(rows)

    report = {
        "summary": summary,
        "duplicates_found": duplicates,
        "per_file_results": per_file_results,
        "note": "label_in_range is SKIPPED for all files -- no label data acquired yet, see docs/data_formats.md open items",
    }

    OUT.write_text(json.dumps(report, indent=2))

    print("=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)
    for check_name, counts in summary.items():
        line = f"{check_name:>26}: " + ", ".join(f"{k}={v}" for k, v in counts.items())
        print(line)
    print("-" * 70)
    print(f"Duplicate sequences found (by sha256): {len(duplicates)}")
    if duplicates:
        for sha, paths in list(duplicates.items())[:5]:
            print(f"  {sha[:12]}...: {paths}")
    print("-" * 70)
    print(f"Full report: {OUT}")
    print("NOTE: label_in_range checks are SKIPPED -- no label/score data exists")
    print("under data/raw/ yet. This is a real open item, not a passed check.")
    return int(not rows or bool(duplicates) or any(c["fail"] for c in summary.values()))


if __name__ == "__main__":
    raise SystemExit(main())