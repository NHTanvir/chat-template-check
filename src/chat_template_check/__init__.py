"""Test Hugging Face chat templates without loading a model."""

from pathlib import Path

from .checks import CHECKS, Result, run
from .load import from_config, from_path
from .render import Broken, ChatTemplate, Rejected

__version__ = "0.1.0"
__all__ = ["CHECKS", "Broken", "ChatTemplate", "Rejected", "Result", "check", "from_config", "from_path", "run"]


def check(path: str | Path, names: list[str] | None = None) -> list[Result]:
    """Load the template at ``path`` and run the checks."""
    return run(from_path(path), names)
