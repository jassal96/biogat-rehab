"""P0 exit-gate check: verify the pinned environment is actually importable
and report exact resolved versions + CUDA availability.

Usage:
    python scripts/verify_env.py

Exits non-zero on any import failure or version mismatch against
requirements.txt, so it can be used as a CI/pre-flight gate, not just a
human-readable report.
"""
import importlib
import importlib.metadata as ilm
import re
import sys
from pathlib import Path

REQUIRED = [
    "torch",
    "torch_geometric",
    "torch_geometric_temporal",
    "sklearn",
    "matplotlib",
    "numpy",
    "pandas",
    "scipy",
    "yaml",
    "pytest",
]

# maps import name -> pip distribution name, where they differ
DIST_NAME = {
    "torch_geometric": "torch-geometric",
    "torch_geometric_temporal": "torch-geometric-temporal",
    "sklearn": "scikit-learn",
    "yaml": "pyyaml",
}


def get_installed_version(dist_name: str, mod, fallback_attr: str = "__version__") -> str:
    """Read the version from installed distribution metadata rather than the
    module's self-reported __version__ attribute. Some packages (e.g.
    torch-geometric-temporal 0.56.2) ship a stale __version__ string in
    source that doesn't match what was actually installed by pip; metadata
    reflects the real installed distribution. Falls back to the module
    attribute only if metadata lookup fails (e.g. editable/dev installs)."""
    try:
        return ilm.version(dist_name)
    except ilm.PackageNotFoundError:
        return getattr(mod, fallback_attr, "unknown")


def normalize_version(v: str) -> str:
    """Strip a local version segment, e.g. '2.12.0+cpu' -> '2.12.0'.
    PyTorch (and others) append build-variant suffixes like +cpu/+cu126
    that are expected and not a real mismatch against a bare pin."""
    return v.split("+")[0]


def load_pinned_exact_versions(requirements_path: Path) -> dict:
    pinned = {}
    for line in requirements_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_.\-]+)==([A-Za-z0-9_.\-]+)$", line)
        if m:
            pinned[m.group(1).lower()] = m.group(2)
    return pinned


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    pinned = load_pinned_exact_versions(repo_root / "requirements.txt")

    failures = []
    print(f"{'package':<28}{'imported version':<20}{'status'}")
    print("-" * 60)

    for mod_name in REQUIRED:
        dist_name = DIST_NAME.get(mod_name, mod_name)
        try:
            mod = importlib.import_module(mod_name)
        except ImportError as exc:
            print(f"{dist_name:<28}{'MISSING':<20}FAIL ({exc})")
            failures.append(dist_name)
            continue

        version = get_installed_version(dist_name, mod)
        expected = pinned.get(dist_name.lower())
        if expected and normalize_version(version) != normalize_version(expected):
            status = f"MISMATCH (requirements.txt pins {expected})"
            failures.append(dist_name)
        else:
            status = "ok"
        print(f"{dist_name:<28}{version:<20}{status}")

    print("-" * 60)
    try:
        import torch

        cuda_ok = torch.cuda.is_available()
        print(f"CUDA available: {cuda_ok}")
        if cuda_ok:
            print(f"CUDA device: {torch.cuda.get_device_name(0)}")
        else:
            print("Running CPU-only. Fine for P0-P3; needed for real training in P4+.")
    except ImportError:
        pass

    if failures:
        print(f"\nFAILED: {failures}")
        return 1

    print("\nAll pinned packages import cleanly.")

    print("\nFunctional check: GATv2Conv forward pass on random data")
    print("-" * 60)
    try:
        from torch_geometric.nn import GATv2Conv

        num_nodes, in_channels, out_channels = 10, 16, 8
        x = torch.randn((num_nodes, in_channels), dtype=torch.float32)
        edge_index = torch.randint(0, num_nodes, (2, 20), dtype=torch.long)

        layer = GATv2Conv(in_channels, out_channels, heads=2)
        out = layer(x, edge_index)

        expected_shape = (num_nodes, out_channels * 2)
        if tuple(out.shape) != expected_shape:
            print(f"FAIL: output shape {tuple(out.shape)} != expected {expected_shape}")
            return 1

        print(f"Input shape:  {tuple(x.shape)}")
        print(f"Edge index shape: {tuple(edge_index.shape)}")
        print(f"Output shape: {tuple(out.shape)}  (expected {expected_shape})")
        print("GATv2Conv forward pass succeeded.")
    except Exception as exc:
        print(f"FAIL: GATv2Conv forward pass raised: {exc!r}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())