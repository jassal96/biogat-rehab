"""Deterministic seeding utility.

Sets every RNG BioGAT-Rehab code touches (python's `random`, numpy, and
torch, including CUDA if available) plus the cudnn determinism flags, so
that a run with the same seed and the same code is reproducible per
implementation.md P6 ("every experiment is reproducible from four things:
config, seed, dataset manifest hash, code commit hash").
"""
import random

import numpy as np
import torch


def set_seed(seed: int) -> None:
    """Seed python, numpy, and torch (CPU + all CUDA devices) RNGs, and
    force cudnn into deterministic mode.

    Note: torch.backends.cudnn.deterministic=True and benchmark=False can
    slow training slightly on GPU but are required for exact
    reproducibility, per implementation.md's reproducibility-before-
    optimization principle (P4).
    """
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False