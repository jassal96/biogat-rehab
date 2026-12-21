"""Extend data/manifest.csv with supplementary sources — Task P1.4 / PROMPT-047.

Appends rows for the official UI-PRMD Vicon/Kinect release and UL-RED, using
the exact same schema as build_manifest.py (P1.1) so both scripts' output can
be safely concatenated. This script does NOT touch or re-write existing rows
from build_manifest.py -- it only appends new ones.
"""
import csv
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

MANIFEST = Path("data/manifest.csv")

UIPRMD_OFFICIAL_ROOT = Path("data/raw/uiprmd_official")
ULRED_ROOT = Path("data/raw/ulred")

# m{action}_s{subject}_e{episode}_positions.txt / _angles.txt
UIPRMD_OFFICIAL_RE = re.compile(r"m(\d+)_s(\d+)_e(\d+)_(positions|angles)\.txt$")

# {ExerciseName}R{rep}S{subject}.amc  e.g. ArmRaiseR1S01.amc
ULRED_AMC_RE = re.compile(r"^(?P<exercise>[A-Za-z]+)R(?P<rep>\d+)S(?P<subject>\d+)\.amc$")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def mtime_iso(path: Path) -> str:
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def read_line_count(path: Path) -> str:
    """For fixed-width position/angle files, line count = frame count.
    Cheap and matches the grammar confirmed by inspect_supplementary.py."""
    try:
        with path.open("r") as fh:
            return str(sum(1 for _ in fh))
    except Exception:
        return "unreadable"


rows = []

# --- Official UI-PRMD Vicon + Kinect ---
if UIPRMD_OFFICIAL_ROOT.exists():
    for f in sorted(UIPRMD_OFFICIAL_ROOT.rglob("*.txt")):
        m = UIPRMD_OFFICIAL_RE.search(f.name)
        # sensor + stream identified from parent folder path, e.g. .../Vicon/Positions/...
        parts = f.parts
        sensor = "vicon" if "Vicon" in parts else ("kinect" if "Kinect" in parts else "unknown_sensor")
        stream = "positions" if "Positions" in parts else ("angles" if "Angles" in parts else "unknown_stream")
        movement_category = next((p for p in parts if p in
                                   ("movements", "segmented_movements", "incorrect_movements",
                                    "incorrect_segmented_movements")), "unknown_category")

        dataset_label = f"uiprmd_official_{sensor}_{stream}"
        if m:
            action, subject, episode, _ = m.groups()
        else:
            action = subject = episode = ""

        rows.append(dict(
            dataset=dataset_label, subject_id=subject, exercise_id=action,
            relative_path=str(f), sha256=sha256_of(f), size_bytes=f.stat().st_size,
            sequence_length_frames=read_line_count(f), download_date=mtime_iso(f),
        ))

# --- UL-RED (marker/marker-less .amc files; .asf skeleton defs recorded too) ---
if ULRED_ROOT.exists():
    for f in sorted(ULRED_ROOT.rglob("*.amc")):
        m = ULRED_AMC_RE.search(f.name)
        parts = f.parts
        sensor = "marker" if "marker" in parts and "marker-less" not in parts else \
                 ("marker_less" if "marker-less" in parts else "unknown_sensor")
        variant = "clean" if "clean" in parts else ("raw" if "raw" in parts else "unknown_variant")

        dataset_label = f"ulred_{sensor}_{variant}"
        if m:
            exercise, rep, subject = m.group("exercise"), m.group("rep"), m.group("subject")
        else:
            exercise = rep = subject = ""

        rows.append(dict(
            dataset=dataset_label, subject_id=subject, exercise_id=exercise,
            relative_path=str(f), sha256=sha256_of(f), size_bytes=f.stat().st_size,
            sequence_length_frames="not_fixed_width",  # AMC frame count needs its own parser, see inspect_supplementary.py
            download_date=mtime_iso(f),
        ))

    for f in sorted(ULRED_ROOT.rglob("*.asf")):
        rows.append(dict(
            dataset="ulred_skeleton_definition", subject_id="", exercise_id="",
            relative_path=str(f), sha256=sha256_of(f), size_bytes=f.stat().st_size,
            sequence_length_frames="n/a_skeleton_definition", download_date=mtime_iso(f),
        ))

if not rows:
    print("DECISION REQUIRED: no supplementary files found under "
          f"{UIPRMD_OFFICIAL_ROOT} or {ULRED_ROOT}. Confirm these were extracted "
          "before running this script.")
    raise SystemExit(1)

# Append to the existing manifest rather than overwrite it -- this script is
# additive only, per Task P1.4's scope.
FIELDNAMES = ["dataset", "subject_id", "exercise_id", "relative_path", "sha256",
              "size_bytes", "sequence_length_frames", "download_date"]

file_exists = MANIFEST.exists()
with MANIFEST.open("a", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDNAMES)
    if not file_exists:
        w.writeheader()
    w.writerows(rows)

print(f"Appended {len(rows)} supplementary rows to {MANIFEST}")
by_dataset = {}
for r in rows:
    by_dataset[r["dataset"]] = by_dataset.get(r["dataset"], 0) + 1
for ds, count in sorted(by_dataset.items()):
    print(f"  {ds}: {count} files")