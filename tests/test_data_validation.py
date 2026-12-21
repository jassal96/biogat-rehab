"""Synthetic failure-injection tests for src/biogat/data/validate.py — PROMPT-006."""
import numpy as np

from biogat.data.validate import (
    check_frame_count_reasonable,
    check_joint_count,
    check_label_in_valid_range,
    check_no_duplicate_sequences,
    check_no_nan_inf,
)


def _clean_array(frames=50, joints=25, fields=8):
    return np.random.rand(frames, joints, fields)


def test_check_no_nan_inf_passes_clean_array():
    ok, reason = check_no_nan_inf(_clean_array())
    assert ok is True


def test_check_no_nan_inf_catches_injected_nan():
    array = _clean_array()
    array[0, 0, 0] = np.nan
    ok, reason = check_no_nan_inf(array)
    assert ok is False
    assert "NaN" in reason


def test_check_no_nan_inf_catches_injected_inf():
    array = _clean_array()
    array[3, 2, 1] = np.inf
    ok, reason = check_no_nan_inf(array)
    assert ok is False
    assert "Inf" in reason


def test_check_joint_count_passes_correct_count():
    ok, reason = check_joint_count(_clean_array(joints=25), expected_count=25)
    assert ok is True


def test_check_joint_count_catches_wrong_count():
    ok, reason = check_joint_count(_clean_array(joints=22), expected_count=25)
    assert ok is False
    assert "22" in reason and "25" in reason


def test_check_no_duplicate_sequences_catches_shared_hash():
    manifest_rows = [
        {"sha256": "aaa", "relative_path": "file1.skeleton"},
        {"sha256": "aaa", "relative_path": "file2.skeleton"},  # duplicate content
        {"sha256": "bbb", "relative_path": "file3.skeleton"},
    ]
    duplicates = check_no_duplicate_sequences(manifest_rows)
    assert "aaa" in duplicates
    assert set(duplicates["aaa"]) == {"file1.skeleton", "file2.skeleton"}
    assert "bbb" not in duplicates


def test_check_no_duplicate_sequences_empty_when_all_unique():
    manifest_rows = [
        {"sha256": "aaa", "relative_path": "file1.skeleton"},
        {"sha256": "bbb", "relative_path": "file2.skeleton"},
    ]
    duplicates = check_no_duplicate_sequences(manifest_rows)
    assert duplicates == {}


def test_check_label_in_valid_range_kimore_valid():
    ok, reason = check_label_in_valid_range({"PO": 10, "CF": 20}, "kimore")
    assert ok is True


def test_check_label_in_valid_range_kimore_out_of_range():
    ok, reason = check_label_in_valid_range({"PO": 999, "CF": 20}, "kimore")
    assert ok is False
    assert "PO=999" in reason


def test_check_label_in_valid_range_uiprmd_valid():
    ok, reason = check_label_in_valid_range({"correct": 1}, "ui-prmd")
    assert ok is True


def test_check_label_in_valid_range_uiprmd_invalid():
    ok, reason = check_label_in_valid_range({"correct": 5}, "ui-prmd")
    assert ok is False


def test_check_label_in_valid_range_none_is_skipped_not_failed():
    ok, reason = check_label_in_valid_range(None, "kimore")
    assert ok is True  # SKIPPED counts as non-failure, not a false pass on real data
    assert "SKIPPED" in reason


def test_check_frame_count_reasonable_passes_within_bounds():
    ok, reason = check_frame_count_reasonable(_clean_array(frames=100), min_frames=10, max_frames=2000)
    assert ok is True


def test_check_frame_count_reasonable_catches_too_few():
    ok, reason = check_frame_count_reasonable(_clean_array(frames=2), min_frames=10, max_frames=2000)
    assert ok is False
    assert "below" in reason


def test_check_frame_count_reasonable_catches_too_many():
    ok, reason = check_frame_count_reasonable(_clean_array(frames=5000), min_frames=10, max_frames=2000)
    assert ok is False
    assert "above" in reason