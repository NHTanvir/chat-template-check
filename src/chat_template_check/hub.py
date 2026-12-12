"""Download only the template files of a model on the Hugging Face Hub."""

import json
import re
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .load import from_config
from .render import ChatTemplate

_REPO = re.compile(r"[\w.-]+/[\w.-]+")
_LIMIT = 50 * 1024 * 1024


def _fetch(repo: str, revision: str, name: str) -> str | None:
    url = f"https://huggingface.co/{repo}/resolve/{quote(revision, safe='')}/{name}"
    try:
        with urlopen(Request(url, headers={"User-Agent": "chat-template-check"}), timeout=30) as response:
            data = response.read(_LIMIT + 1)
    except HTTPError as error:
        if error.code == 404:
            return None
        if error.code in (401, 403):
            raise ValueError(f"{repo} is private, gated or doesn't exist") from error
        raise
    if len(data) > _LIMIT:
        raise ValueError(f"{name} is larger than 50 MB")
    return data.decode("utf-8")


def from_hub(repo: str, revision: str = "main") -> ChatTemplate:
    """Load a template from the Hub. ``refs/pr/5`` tests pull request 5."""
    if not _REPO.fullmatch(repo):
        raise ValueError(f"not a model id: {repo!r}, expected owner/name")
    config = _fetch(repo, revision, "tokenizer_config.json")
    source = _fetch(repo, revision, "chat_template.jinja")
    if config is None and source is None:
        raise ValueError(f"{repo} has no tokenizer_config.json or chat_template.jinja at {revision}")
    return from_config(json.loads(config or "{}"), source)
