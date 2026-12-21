"""P0 test: the packages flagged in the proposal's risk register (Table VII)
as version/CUDA-mismatch-prone must be exact-pinned in requirements.txt,
not left as a floor version. This test fails on a fresh/unpinned
requirements.txt and passes once P0's pinning is in place -- it is the
regression guard against someone loosening the pin later without noticing.
"""
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

# The specific packages the project's own risk register calls out as the
# fiddly, mismatch-prone ones. Everything else in requirements.txt is
# allowed to be a floor version (see requirements.txt header comment).
MUST_BE_EXACT_PINNED = [
    "torch",
    "torch-geometric",
    "torch-geometric-temporal",
]


def _parse_requirements(path: Path) -> dict:
    pins = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_.\-]+)(==|>=|~=)([A-Za-z0-9_.\-]+)$", line)
        if not m:
            pytest.fail(f"requirements.txt line does not parse as a pin: {line!r}")
        name, operator, version = m.groups()
        pins[name.lower()] = (operator, version)
    return pins


def test_requirements_file_exists():
    assert (REPO_ROOT / "requirements.txt").exists(), (
        "requirements.txt must exist at repo root (P0 deliverable)"
    )


def test_high_risk_gnn_stack_is_exact_pinned():
    pins = _parse_requirements(REPO_ROOT / "requirements.txt")
    for pkg in MUST_BE_EXACT_PINNED:
        assert pkg.lower() in pins, f"{pkg} is missing from requirements.txt entirely"
        operator, _version = pins[pkg.lower()]
        assert operator == "==", (
            f"{pkg} must be exact-pinned (==) because it is flagged in the "
            f"proposal's risk register as version/CUDA-mismatch-prone; "
            f"found operator {operator!r} instead"
        )


def test_no_bare_unpinned_dependencies():
    """Every line must specify at least a floor version -- catches a bare
    'torch' or 'numpy' with no operator at all slipping back in."""
    for line in (REPO_ROOT / "requirements.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        assert re.search(r"(==|>=|~=)", line), (
            f"requirements.txt line has no version constraint at all: {line!r}"
        )
