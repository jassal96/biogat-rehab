"""Configuration loading and validation utilities.

Configs are plain YAML files. `load_config` parses a YAML file into a plain
dict and validates that a minimal set of top-level sections are present, so
a malformed or incomplete config fails loudly at load time rather than
surfacing as a confusing KeyError deep inside training code.
"""
from pathlib import Path
from typing import Any, Union

import yaml

REQUIRED_SECTIONS = ("dataset", "seed", "model", "training")


class ConfigValidationError(ValueError):
    """Raised when a config file is missing one or more required sections."""


def load_config(path: Union[str, Path]) -> dict:
    """Load a YAML config file and validate its top-level schema.

    Parameters
    ----------
    path:
        Path to a YAML config file.

    Returns
    -------
    dict
        The parsed config contents.

    Raises
    ------
    FileNotFoundError
        If `path` does not exist.
    ConfigValidationError
        If any of REQUIRED_SECTIONS is missing from the top level of the
        parsed config, or the file doesn't parse to a mapping at all.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with path.open("r") as fh:
        config = yaml.safe_load(fh)

    if not isinstance(config, dict):
        raise ConfigValidationError(
            f"Config at {path} did not parse to a mapping (got {type(config)})"
        )

    missing = [key for key in REQUIRED_SECTIONS if key not in config]
    if missing:
        raise ConfigValidationError(
            f"Config at {path} is missing required section(s): {missing}"
        )

    return config