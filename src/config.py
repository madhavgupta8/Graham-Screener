from pathlib import Path

import yaml


def load_config(path: str | Path = "config.yaml") -> dict:
    """Load config.yaml into a plain nested dict (all rule thresholds live here)."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)
