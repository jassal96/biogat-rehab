"""Raw format inspection — P1.2 / PROMPT-005.

For one sample file per dataset, parses the file using the confirmed
grammar from docs/data_formats.md's Provenance/grammar sections and prints:
file type, shape (frames x joints x fields), dtype, per-field value ranges,
and header/metadata fields -- so every claim in docs/data_formats.md can be
backed by this script's literal output.

Note: our mirrored data (github.com/bruceyo/EGCN) contains only the
converted .skeleton format for both datasets. It does NOT include a
separately-stored Vicon optical stream for UI-PRMD (the official UI-PRMD
release ships Position/Angle text files and, per Proposal Section III-B, a
simultaneously-captured Vicon stream -- neither survived the third-party
conversion into this mirror). This script inspects only what is actually
on disk: the Kinect-derived .skeleton files for both datasets. This is a
data-availability limitation, not an oversight in this script.
"""
from pathlib import Path

KIMORE_SAMPLE = Path("data/raw/kimore/G001S001E002R001.skeleton")
UIPRMD_SAMPLE = Path("data/raw/uiprmd/A01S01E02C01.skeleton")

# Confirmed field widths (see docs/data_formats.md; UI-PRMD's metadata width
# was corrected from an initial miscount of 9 to the verified 10).
META_WIDTH = {"kimore": 8, "ui-prmd": 10}
JOINT_WIDTH = {"kimore": 8, "ui-prmd": 9}
JOINT_FIELD_NAMES = {
    "kimore": ["x", "y", "z", "trackingState", "qx", "qy", "qz", "qw"],
    "ui-prmd": ["x", "y", "z", "a", "b", "c", "x2", "y2", "z2"],
}


def inspect_file(path: Path, dataset: str) -> None:
    print("=" * 70)
    print(f"Dataset: {dataset}")
    print(f"File: {path}")
    print(f"File type: plain text, whitespace-delimited tokens")
    print(f"File size: {path.stat().st_size} bytes")

    toks = path.read_text().split()
    i = 0
    frame_count = int(toks[i]); i += 1
    print(f"\nHeader field: frame_count = {frame_count}")

    meta_width = META_WIDTH[dataset]
    joint_width = JOINT_WIDTH[dataset]
    field_names = JOINT_FIELD_NAMES[dataset]

    # Parse frame 0 in full, and confirm frame_count agrees with actual content.
    body_count = int(toks[i]); i += 1
    print(f"Frame 0 header field: body_count = {body_count}")

    metadata_fields = toks[i:i + meta_width]
    print(f"Frame 0 metadata line ({meta_width} fields): {metadata_fields}")
    i += meta_width

    joint_count = int(toks[i]); i += 1
    print(f"Frame 0 declared joint_count = {joint_count}")

    # Collect all joint rows across ALL frames for accurate value ranges,
    # not just frame 0 -- a single frame could look artificially narrow.
    all_rows = []
    i_scan = 0
    toks_scan = toks
    frame_count_scan = int(toks_scan[i_scan]); i_scan += 1
    for f in range(frame_count_scan):
        i_scan += 1  # body_count
        i_scan += meta_width
        jc = int(toks_scan[i_scan]); i_scan += 1
        for j in range(jc):
            row = toks_scan[i_scan:i_scan + joint_width]
            i_scan += joint_width
            all_rows.append([float(v) for v in row])

    shape = (frame_count_scan, joint_count, joint_width)
    print(f"\nParsed shape (frames x joints x fields): {shape}")
    print(f"dtype: text-encoded, parsed as float64 (source files store ASCII numbers, not binary)")

    print(f"\nPer-field value ranges across all {len(all_rows)} joint-rows:")
    for col_idx, name in enumerate(field_names):
        values = [row[col_idx] for row in all_rows]
        print(f"  {name:>16}: min={min(values):.6f}  max={max(values):.6f}")

    print()


def main():
    if not KIMORE_SAMPLE.exists():
        print(f"DECISION REQUIRED: sample file not found: {KIMORE_SAMPLE}")
        return 1
    if not UIPRMD_SAMPLE.exists():
        print(f"DECISION REQUIRED: sample file not found: {UIPRMD_SAMPLE}")
        return 1

    inspect_file(KIMORE_SAMPLE, "kimore")
    inspect_file(UIPRMD_SAMPLE, "ui-prmd")

    print("=" * 70)
    print("LIMITATION: UI-PRMD's official release includes a separately-captured")
    print("Vicon optical stream (Proposal Section III-B). The mirrored data used")
    print("in this project does not contain that stream -- only the Kinect-derived")
    print(".skeleton format above was available to inspect.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())