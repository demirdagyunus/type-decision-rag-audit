"""Loading of the YAML configs under configs/."""

from pathlib import Path
from typing import Any

import yaml

from jevbench.settings import ROOT

CONFIGS = ROOT / "configs"


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open() as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a mapping")
    return data


def models_config() -> dict[str, Any]:
    return load_yaml(CONFIGS / "models.yaml")


def role_config(role: str) -> dict[str, Any]:
    path = CONFIGS / "roles" / f"{role}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"no config for role {role!r} at {path}")
    return load_yaml(path)
