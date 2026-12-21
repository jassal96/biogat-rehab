"""Inspection of supplementary data sources — Task P1.4 / PROMPT-047.

Covers two sources not part of core P1.1/P1.2:
1. Official UI-PRMD Vicon + Kinect Position/Angle files (data/raw/uiprmd_official/)
2. UL-RED marker (.amc/.asf) files (data/raw/ulred/)

UL-RED's AMC format is NOT a fixed-width matrix like KIMORE/UI-PRMD's .skeleton
files -- each bone can have a different number of DOF values per frame,
declared in the paired .asf file. This script reports AMC's real structure
(frame headers, per-bone token counts) rather than forcing it into a
fixed shape it doesn't have. A full ASF/AMC parser is future harmonization
work (Phase P4/P5), not this inspection task.
"""
from pathlib import Path

VICON_POSITIONS_SAMPLE = Path("data/raw/uiprmd_official/segmented_movements/Vicon/Positions/m01_s01_e01_positions.txt")
VICON_ANGLES_SAMPLE = Path("data/raw/uiprmd_official/segmented_movements/Vicon/Angles/m01_s01_e01_angles.txt")
KINECT_POSITIONS_SAMPLE = Path("data/raw/uiprmd_official/segmented_movements/Kinect/Positions/m01_s01_e01_positions.txt")
KINECT_ANGLES_SAMPLE = Path("data/raw/uiprmd_official/segmented_movements/Kinect/Angles/m01_s01_e01_angles.txt")

ULRED_ASF_SAMPLE = Path("data/raw/ulred/S01/marker/S01.asf")
ULRED_AMC_SAMPLE = Path("data/raw/ulred/S01/marker/clean/ArmRaiseR1S01.amc")


def inspect_csv_like(path: Path, label: str) -> None:
    print("=" * 70)
    print(f"{label}")
    print(f"File: {path}")
    if not path.exists():
        print("DECISION REQUIRED: sample file not found, cannot inspect.")
        return

    print(f"File size: {path.stat().st_size} bytes")
    lines = path.read_text().splitlines()
    print(f"Total lines (frames): {len(lines)}")

    field_counts = {len(line.split(",")) for line in lines}
    print(f"Distinct field-counts-per-line found: {field_counts}")

    if len(field_counts) == 1:
        n_fields = field_counts.pop()
        rows = [[float(v) for v in line.split(",")] for line in lines]
        mins = [min(row[i] for row in rows) for i in range(n_fields)]
        maxs = [max(row[i] for row in rows) for i in range(n_fields)]
        print(f"Fields per line: {n_fields} (consistent across all {len(lines)} lines)")
        print(f"Overall value range across all fields: min={min(mins):.4f}  max={max(maxs):.4f}")
        if n_fields % 3 == 0:
            print(f"Divisible by 3 -> consistent with {n_fields // 3} joints x (x,y,z) triplets")
    else:
        print("WARNING: inconsistent field count across lines -- do not assume a fixed shape.")
    print()


def inspect_asf(path: Path) -> None:
    print("=" * 70)
    print("UL-RED skeleton definition (.asf)")
    print(f"File: {path}")
    if not path.exists():
        print("DECISION REQUIRED: sample file not found, cannot inspect.")
        return
    text = path.read_text()
    lines = text.splitlines()
    print(f"Total lines: {len(lines)}")
    bone_count = text.count("begin") - 1  # ":bonedata begin" block start, minus the root's "begin"
    print(f"Approx. bone definitions found (count of 'begin' blocks): {bone_count}")
    print("First 12 lines (header):")
    for line in lines[:12]:
        print(f"  {line}")
    print()


def inspect_amc(path: Path, asf_path: Path) -> None:
    print("=" * 70)
    print("UL-RED motion data (.amc) -- NOT fixed-width, reporting real structure")
    print(f"File: {path}")
    if not path.exists():
        print("DECISION REQUIRED: sample file not found, cannot inspect.")
        return

    lines = path.read_text().splitlines()
    print(f"Total lines: {len(lines)}")

    # AMC format: a line that is just an integer = a new frame header.
    # Lines after it, until the next integer-only line, are "bonename v1 v2 ..."
    frame_marker_lines = [i for i, line in enumerate(lines) if line.strip().isdigit()]
    print(f"Frame header lines found (integer-only lines): {len(frame_marker_lines)}")

    if frame_marker_lines:
        first_frame_start = frame_marker_lines[0]
        second_frame_start = frame_marker_lines[1] if len(frame_marker_lines) > 1 else len(lines)
        frame_1_bone_lines = lines[first_frame_start + 1:second_frame_start]
        print(f"\nFrame 1 declared as: '{lines[first_frame_start]}'")
        print(f"Bone lines in frame 1: {len(frame_1_bone_lines)}")
        print("Sample bone lines from frame 1 (showing variable DOF count per bone, not fixed-width):")
        for line in frame_1_bone_lines[:8]:
            parts = line.split()
            print(f"  {parts[0]:>20}: {len(parts) - 1} value(s) -> {parts[1:]}")

    print(f"\nNote: paired skeleton definition expected at: {asf_path}")
    print("Per-bone DOF count is declared in that .asf file's :bonedata section --")
    print("a full parser must read both files together, not assume a fixed width.")
    print()


def main():
    inspect_csv_like(VICON_POSITIONS_SAMPLE, "Official UI-PRMD Vicon Positions")
    inspect_csv_like(VICON_ANGLES_SAMPLE, "Official UI-PRMD Vicon Angles")
    inspect_csv_like(KINECT_POSITIONS_SAMPLE, "Official UI-PRMD Kinect Positions")
    inspect_csv_like(KINECT_ANGLES_SAMPLE, "Official UI-PRMD Kinect Angles")
    inspect_asf(ULRED_ASF_SAMPLE)
    inspect_amc(ULRED_AMC_SAMPLE, ULRED_ASF_SAMPLE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())