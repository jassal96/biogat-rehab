"""Create deterministic train/validation/test partitions at the subject level."""
import csv
import hashlib
from collections import defaultdict
from pathlib import Path
import re


def split_manifest(rows, seed=42):
    """Within each dataset, keep all sequences for one subject together."""
    if not rows:
        raise ValueError("Manifest has no records")
    groups = defaultdict(set)
    paths, hashes = set(), set()
    keys = []
    for line, row in enumerate(rows, 2):
        dataset, subject, path, checksum = (
            (row.get(field) or "").strip()
            for field in ("dataset", "subject_id", "relative_path", "sha256")
        )
        if dataset not in {"kimore", "ui-prmd"} or not re.fullmatch("[0-9]+", subject):
            raise ValueError(f"Invalid dataset or subject at line {line}")
        if not path or path in paths or not re.fullmatch("[a-fA-F0-9]{64}", checksum):
            raise ValueError(f"Invalid path or checksum at line {line}")
        if checksum.lower() in hashes:
            raise ValueError(f"Duplicate sequence at line {line}. Resolve duplicates before splitting.")
        hashes.add(checksum.lower())
        paths.add(path)
        key = (dataset, str(int(subject)))
        keys.append(key)
        groups[dataset].add(key[1])

    assignment = {}
    for dataset, subjects in groups.items():
        if len(subjects) < 3:
            raise ValueError(f"{dataset} needs at least three subjects")
        # Stable ordering, independent of CSV row order and Python hash randomization.
        def priority(subject):
            return hashlib.sha256(f"{seed}/{dataset}/{subject}".encode()).digest()
        ordered = sorted(subjects, key=priority)
        size = max(1, round(len(ordered) * 0.15))
        for i, subject in enumerate(ordered):
            split = "test" if i < size else "validation" if i < 2 * size else "train"
            assignment[dataset, subject] = split
    return [dict(row, split=assignment[key]) for row, key in zip(rows, keys)]


def write_split(source: Path, destination: Path, seed=42):
    with source.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if "split" in (reader.fieldnames or []):
            raise ValueError("Use the original unsplit manifest")
        rows = split_manifest(list(reader), seed)
    with destination.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=[*reader.fieldnames, "split"])
        writer.writeheader()
        writer.writerows(rows)
    return rows
