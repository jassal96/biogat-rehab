"""Tests for src/biogat/utils/{config,seed,logging}.py — PROMPT-003."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from biogat.utils.config import ConfigValidationError, load_config
from biogat.utils.logging import get_logger

REPO_ROOT = Path(__file__).resolve().parents[1]
DEBUG_CONFIG = REPO_ROOT / "configs" / "debug.yaml"


def test_load_config_round_trips_expected_values():
    config = load_config(DEBUG_CONFIG)

    assert config["dataset"]["name"] == "kimore"
    assert config["dataset"]["batch_size"] == 4
    assert config["seed"] == 42
    assert config["model"]["name"] == "stgcn_debug"
    assert config["model"]["hidden_channels"] == 16
    assert config["training"]["epochs"] == 1
    assert config["training"]["lr"] == 0.001
    assert config["training"]["optimizer"] == "adam"


def test_load_config_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_config(REPO_ROOT / "configs" / "does_not_exist.yaml")


def test_load_config_missing_section_raises(tmp_path):
    bad_config = tmp_path / "bad.yaml"
    bad_config.write_text("dataset:\n  name: kimore\n")  # missing seed/model/training
    with pytest.raises(ConfigValidationError):
        load_config(bad_config)


def test_set_seed_gives_identical_tensors_across_fresh_processes():
    """set_seed(42) must produce identical torch.rand(5) output in two
    independent, freshly-started Python processes -- proving determinism
    isn't an artifact of shared in-process RNG state."""
    script = (
        "import torch; "
        "from biogat.utils.seed import set_seed; "
        "set_seed(42); "
        "print(torch.rand(5).tolist())"
    )

    def run_once() -> str:
        env = dict(os.environ)
        src_dir = str(REPO_ROOT / "src")
        env["PYTHONPATH"] = src_dir + os.pathsep + env.get("PYTHONPATH", "")
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return result.stdout.strip()

    output_1 = run_once()
    output_2 = run_once()

    assert output_1 != ""
    assert output_1 == output_2


def test_get_logger_creates_expected_directory_structure(tmp_path):
    experiment_dir = tmp_path / "EXP_test"
    writer, text_logger = get_logger(experiment_dir)

    log_dir = experiment_dir / "logs"
    assert log_dir.is_dir()

    text_logger.info("test message")
    writer.flush()
    writer.close()

    log_file = log_dir / "run.log"
    assert log_file.exists()
    assert "test message" in log_file.read_text()

    event_files = list(log_dir.glob("events.out.tfevents.*"))
    assert len(event_files) >= 1