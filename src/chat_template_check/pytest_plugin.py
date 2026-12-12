"""pytest fixture: ``chat_template_check(path)`` fails the test on problems."""

from collections.abc import Callable
from pathlib import Path

import pytest

from . import Result, check


@pytest.fixture
def chat_template_check() -> Callable[..., list[Result]]:
    def run(path: str | Path, checks: list[str] | None = None, strict: bool = False) -> list[Result]:
        __tracebackhide__ = True
        results = check(path, checks)
        bad = {"FAIL", "WARN"} if strict else {"FAIL"}
        problems = [str(result) for result in results if result.status in bad]
        if problems:
            pytest.fail("\n".join([f"chat template {path} has problems:", *problems]), pytrace=False)
        return results

    return run
