# Environment setup (P0)

## Why these versions

PyTorch Geometric's own release notes (checked Sept 2026) confirm PyG 2.8
officially supports PyTorch 2.9-2.12, with prebuilt CUDA wheels for CUDA
12.6/12.8/13.0/13.2 depending on the torch build. PyTorch's own latest
stable release is newer than that (2.13, per PyPI). PyG has historically
lagged the newest PyTorch by one or more minor versions before wheels catch
up (see e.g. pyg-team/pytorch_geometric#10250, where PyTorch 2.7 shipped
with no PyG wheels for weeks). Given the project's own risk register
(proposal Table VII) names this exact mismatch as the highest-likelihood
setup risk, this repo pins to the newest **jointly verified** pair --
**torch 2.12.0 + torch-geometric 2.8.0** -- rather than the newest
available torch. torch-geometric-temporal 0.56.2 is its latest PyPI
release (Jul 2025) and does not hard-pin a torch ceiling.

If you want newer torch: check
https://github.com/pyg-team/pytorch_geometric/releases for whether a PyG
release now covers it before bumping the pin, and update this note with
what you verified and when -- don't silently bump the number.

## Install steps

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. Install core pinned deps
pip install -r requirements.txt

# 3. Install torch-geometric's compiled extras, matched to YOUR torch build
#    and CUDA version (or +cpu). Find your exact string by running:
python -c "import torch; print(torch.__version__)"
#    then substitute it below, e.g. 2.12.0+cu128 or 2.12.0+cpu:
pip install pyg_lib torch_scatter torch_sparse torch_cluster torch_spline_conv \
    -f https://data.pyg.org/whl/torch-<TORCH_VERSION_STRING>.html

# 4. Verify
python scripts/verify_env.py

# 5. Freeze the exact resolved environment for reproducibility
pip freeze > requirements-lock.txt
```

## Known gotchas (from proposal Table VII risk register)

- **CUDA mismatch**: the compiled extras (`torch_scatter`, `torch_sparse`,
  etc.) are matched to an exact `torch+cuda` string, not a version range.
  Installing them before torch, or with the wrong CUDA tag, is the most
  common failure mode -- always run step 3 *after* step 2, using the
  string your own `torch.__version__` actually prints.
- **CPU-only is fine for P0-P3** (data pipeline, graph construction, unit
  tests) but training in P4+ needs the GPU wheels for reasonable speed on
  an 8GB-class card.
- GATv2Conv itself does not strictly require the compiled extras, but
  install them anyway -- PyTorch Geometric Temporal's recurrent/attention
  layers do use scatter ops.
