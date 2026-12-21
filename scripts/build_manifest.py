"""Build data/manifest.csv — P1.1.

Walks data/raw/ and records, per file: dataset, subject_id, exercise_id,
relative_path, sha256, size_bytes, sequence_length_frames (cheaply read
as the file's first token), and download_date.

Note on download_date: these files were already present on disk when this
project began (not freshly downloaded by this script), so there is no
genuine recorded download timestamp. This column uses each file's on-disk
last-modified time as a documented proxy, not a verified original download
date -- see docs/data_formats.md Provenance section.
"""
import csv
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

RAW = Path("data/raw")
OUT = Path("data/manifest.csv")

EXPECTED = {"kimore": 353, "ui-prmd": 1000}  # from Proposal Table II

KIMORE_RE = re.compile(r"G(\d+)S(\d+)E(\d+)R(\d+)\.skeleton$")
UIPRMD_RE = re.compile(r"A(\d+)S(\d+)E(\d+)C(\d+)\.skeleton$")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_frame_count(path: Path) -> str:
    """Cheaply read just the first whitespace-delimited token, which is the
    declared frame_count per docs/data_formats.md's confirmed file grammar.
    Returns 'unreadable' rather than raising, so one bad file doesn't abort
    the whole manifest build."""
    try:
        with path.open("r") as fh:
            first_chunk = fh.read(64)
        token = first_chunk.split()[0]
        return token
    except Exception:
        return "unreadable"


def mtime_iso(path: Path) -> str:
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


rows = []
for f in sorted(RAW.rglob("*.skeleton")):
    sha = sha256_of(f)
    frames = read_frame_count(f)
    dl_date = mtime_iso(f)
    size = f.stat().st_size

    m = KIMORE_RE.search(f.name)
    if m:
        rows.append(dict(dataset="kimore", subject_id=m[2], exercise_id=m[3],
                          relative_path=str(f), sha256=sha, size_bytes=size,
                          sequence_length_frames=frames, download_date=dl_date))
        continue

    m = UIPRMD_RE.search(f.name)
    if m:
        rows.append(dict(dataset="ui-prmd", subject_id=m[2], exercise_id=m[1],
                          relative_path=str(f), sha256=sha, size_bytes=size,
                          sequence_length_frames=frames, download_date=dl_date))
        continue

    rows.append(dict(dataset="UNRECOGNIZED", subject_id="", exercise_id="",
                      relative_path=str(f), sha256=sha, size_bytes=size,
                      sequence_length_frames=frames, download_date=dl_date))

FIELDNAMES = ["dataset", "subject_id", "exercise_id", "relative_path", "sha256",
              "size_bytes", "sequence_length_frames", "download_date"]

# Write to a temp file first, then atomically replace the real output.
# This means an interrupt (Ctrl+C, crash, etc.) during the write can never
# leave data/manifest.csv in a half-written/corrupted state.
tmp_out = OUT.with_suffix(".csv.tmp")
with tmp_out.open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDNAMES)
    w.writeheader()
    w.writerows(rows)
tmp_out.replace(OUT)

print(f"Wrote {len(rows)} rows to {OUT}")
for ds, expected in EXPECTED.items():
    actual = sum(1 for r in rows if r["dataset"] == ds)
    flag = "OK" if actual == expected else "MISMATCH - see docs/data_formats.md"
    print(f"  {ds}: {actual} files on disk vs {expected} expected ({flag})")

unrec = sum(1 for r in rows if r["dataset"] == "UNRECOGNIZED")
if unrec:
    print(f"  WARNING: {unrec} files did not match either filename pattern")

unreadable = sum(1 for r in rows if r["sequence_length_frames"] == "unreadable")
if unreadable:
    print(f"  WARNING: {unreadable} files had unreadable frame counts")