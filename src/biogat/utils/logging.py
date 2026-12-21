"""Experiment logging utilities: a TensorBoard SummaryWriter plus a plain
text logger, both rooted at experiments/<id>/logs/ so every run's logs live
next to its config/checkpoints under a single experiment directory.
"""
import logging
from pathlib import Path
from typing import Tuple, Union

from torch.utils.tensorboard import SummaryWriter


def get_logger(experiment_dir: Union[str, Path]) -> Tuple[SummaryWriter, logging.Logger]:
    """Create (or reuse) experiments/<id>/logs/ and return a TensorBoard
    SummaryWriter writing there, plus a plain-text logger that writes to
    experiments/<id>/logs/run.log (and also echoes to stdout).

    Parameters
    ----------
    experiment_dir:
        Root directory for one experiment, e.g. experiments/EXP_0001.

    Returns
    -------
    (SummaryWriter, logging.Logger)
    """
    experiment_dir = Path(experiment_dir)
    log_dir = experiment_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    writer = SummaryWriter(log_dir=str(log_dir))

    logger_name = f"biogat.{experiment_dir.name}"
    text_logger = logging.getLogger(logger_name)
    text_logger.setLevel(logging.INFO)

    # Avoid duplicate handlers if get_logger is called more than once for
    # the same experiment_dir within a single process.
    if not text_logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )

        file_handler = logging.FileHandler(log_dir / "run.log")
        file_handler.setFormatter(formatter)
        text_logger.addHandler(file_handler)

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        text_logger.addHandler(stream_handler)

    return writer, text_logger