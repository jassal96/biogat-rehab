"""Automated data validation checks — P1.3 / PROMPT-006.

Each check_* function returns (passed: bool, reason: str) for a single file,
except check_no_duplicate_sequences which operates across the whole manifest
and returns a dict of {sha256: [duplicate paths]} for any hash shared by more
than one file.

Label data (KIMORE PO/CF scores, UI-PRMD correct/incorrect flag) has not been
acquired in this project as of this task -- no label/score files exist under
data/raw/kimore/ or data/raw/uiprmd/ (confirmed by direct search, not assumed
absent). check_label_in_valid_range is implemented and tested against
synthetic labels so it is ready to use once label data is acquired, but
against this project's real data today it will report SKIPPED, not a fake
pass. This is a genuine open item for label acquisition (see the validation
report and docs/data_formats.md), not something this function should paper
over.
"""
from pathlib import Path
from typing import Optional

import numpy as np

# Confirmed file grammar per docs/data_formats.md.
META_WIDTH = {"kimore": 8, "ui-prmd": 10}
JOINT_WIDTH = {"kimore": 8, "ui-prmd": 9}
EXPECTED_JOINTS = {"kimore": 25, "ui-prmd": 22}

# KIMORE clinical score ranges (Proposal dataset dossier).
KIMORE_PO_RANGE = (0, 15)
KIMORE_CF_RANGE = (0, 35)


def parse_skeleton_file(path: Path, dataset: str) -> np.ndarray:
    """Parse a raw .skeleton file into a (frames, joints, fields) float array,
    using the confirmed grammar for the given dataset ('kimore' or 'ui-prmd')."""
    if dataset not in META_WIDTH:
        raise ValueError(f"Unknown dataset: {dataset}")

    meta_width = META_WIDTH[dataset]
    joint_width = JOINT_WIDTH[dataset]

    tokens = iter(Path(path).read_text(encoding="utf-8-sig").split())

    def take(field):
        try:
            return next(tokens)
        except StopIteration:
            raise ValueError(f"{path.name}: truncated at {field}") from None

    count = int(take("frame count"))
    if count < 1:
        raise ValueError("Frame count must be positive")
    frames = []
    for frame in range(count):
        if int(take("body count")) != 1:
            raise ValueError(f"Frame {frame}: expected exactly one body")
        for _ in range(meta_width):
            take("body metadata")
        joints = int(take("joint count"))
        if joints != EXPECTED_JOINTS[dataset]:
            raise ValueError(f"Frame {frame}: expected {EXPECTED_JOINTS[dataset]} joints, got {joints}")
        rows = [[float(take("joint coordinates")) for _ in range(joint_width)]
                for _ in range(joints)]
        frames.append(rows)
    if next(tokens, None) is not None:
        raise ValueError("Unexpected data after last frame")
    return np.asarray(frames, dtype=np.float64)


def check_no_nan_inf(array: np.ndarray) -> tuple[bool, str]:
    """Fail if the array contains any NaN or Inf value."""
    if np.isnan(array).any():
        return False, "array contains NaN value(s)"
    if np.isinf(array).any():
        return False, "array contains Inf value(s)"
    return True, "no NaN/Inf found"


def check_joint_count(array: np.ndarray, expected_count: int) -> tuple[bool, str]:
    """Fail if the array's joint dimension (axis 1) doesn't match expected_count."""
    if array.ndim < 2:
        return False, f"array has {array.ndim} dims, expected at least 2 (frames, joints, ...)"
    actual = array.shape[1]
    if actual != expected_count:
        return False, f"joint_count={actual}, expected {expected_count}"
    return True, f"joint_count={actual} matches expected"


def check_no_duplicate_sequences(manifest_rows: list[dict]) -> dict[str, list[str]]:
    """Hash-based duplicate check across the whole manifest. Returns a dict
    mapping sha256 -> list of relative_paths, for any hash shared by 2+ files.
    An empty dict means no duplicates found."""
    by_hash: dict[str, list[str]] = {}
    for row in manifest_rows:
        sha = row.get("sha256")
        path = row.get("relative_path")
        if not sha or not path:
            continue
        by_hash.setdefault(sha, []).append(path)

    return {sha: paths for sha, paths in by_hash.items() if len(paths) > 1}


def check_label_in_valid_range(
    label: Optional[dict], dataset: str
) -> tuple[bool, str]:
    """Validate a label against the expected range for its dataset.

    label is expected as a dict, e.g. {"PO": 10, "CF": 20} for KIMORE, or
    {"correct": 1} (1/0) for UI-PRMD. If label is None (no label data
    available for this file), this is reported as SKIPPED -- treated as a
    non-failure so it doesn't falsely flag the underlying data file as
    corrupted, but the reason string makes the gap visible rather than
    silently passing.
    """
    if label is None:
        return True, "SKIPPED: no label data available for this file"

    if dataset == "kimore":
        po = label.get("PO")
        cf = label.get("CF")
        if po is None or cf is None:
            return False, f"KIMORE label missing PO or CF field: {label}"
        if not (KIMORE_PO_RANGE[0] <= po <= KIMORE_PO_RANGE[1]):
            return False, f"PO={po} out of range {KIMORE_PO_RANGE}"
        if not (KIMORE_CF_RANGE[0] <= cf <= KIMORE_CF_RANGE[1]):
            return False, f"CF={cf} out of range {KIMORE_CF_RANGE}"
        return True, f"PO={po}, CF={cf} within valid ranges"

    elif dataset == "ui-prmd":
        correct = label.get("correct")
        if correct not in (0, 1):
            return False, f"UI-PRMD label must be 0 or 1, got {correct}"
        return True, f"correct={correct} is valid"

    return False, f"unknown dataset for label validation: {dataset}"


def check_frame_count_reasonable(
    array: np.ndarray, min_frames: int, max_frames: int
) -> tuple[bool, str]:
    """Fail if the array's frame count (axis 0) is outside [min_frames, max_frames]."""
    if array.ndim < 1:
        return False, "array has no frame dimension"
    n_frames = array.shape[0]
    if n_frames < min_frames:
        return False, f"frame_count={n_frames} below min_frames={min_frames}"
    if n_frames > max_frames:
        return False, f"frame_count={n_frames} above max_frames={max_frames}"
    return True, f"frame_count={n_frames} within [{min_frames}, {max_frames}]"