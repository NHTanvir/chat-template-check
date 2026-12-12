"""Find the chat template in a model folder or a single file."""

import json
from pathlib import Path
from typing import Any

from .render import ChatTemplate


def from_config(config: dict[str, Any], source: str | None = None) -> ChatTemplate:
    """Build a template from tokenizer_config.json, or from a separate source."""
    template = source or config.get("chat_template")
    if isinstance(template, list):  # several named templates
        named = {item["name"]: item["template"] for item in template}
        template = named.get("default") or next(iter(named.values()), None)
    if not template:
        raise ValueError("no chat template found")
    tokens = {}
    for name, value in config.items():
        if name.endswith("_token"):
            text = value.get("content") if isinstance(value, dict) else value
            if isinstance(text, str):
                tokens[name] = text
    return ChatTemplate(template, tokens)


def from_path(path: str | Path) -> ChatTemplate:
    """Load a model folder, a ``.jinja`` file or a tokenizer_config.json."""
    path = Path(path)
    if path.is_dir():
        config, separate = path / "tokenizer_config.json", path / "chat_template.jinja"
    elif path.suffix == ".json":
        config, separate = path, path.with_name("chat_template.jinja")
    else:
        config, separate = path.with_name("tokenizer_config.json"), path
    data = json.loads(config.read_text("utf-8")) if config.exists() else {}
    return from_config(data, separate.read_text("utf-8") if separate.exists() else None)
