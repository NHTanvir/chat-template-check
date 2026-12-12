"""Runs under pytest only: ``pytest tests``."""

import unittest

import templates

try:
    import pytest
except ImportError as error:
    raise unittest.SkipTest("pytest is not installed") from error


def test_good_template_returns_results(chat_template_check, tmp_path):
    (tmp_path / "chat_template.jinja").write_text(templates.GOOD)
    assert len(chat_template_check(tmp_path)) == 5


def test_broken_template_fails_the_test(chat_template_check, tmp_path):
    (tmp_path / "chat_template.jinja").write_text(templates.NO_PROMPT)
    with pytest.raises(pytest.fail.Exception, match="adds nothing"):
        chat_template_check(tmp_path)


def test_strict_and_single_check(chat_template_check, tmp_path):
    (tmp_path / "chat_template.jinja").write_text(templates.GOOD)
    chat_template_check(tmp_path, checks=["content"], strict=True)
    with pytest.raises(pytest.fail.Exception, match="tool_calls"):
        chat_template_check(tmp_path, strict=True)
