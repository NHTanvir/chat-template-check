"""Render a chat template the way transformers does, in Jinja's sandbox."""

import json
from datetime import datetime
from typing import Any

from jinja2 import nodes
from jinja2.ext import Extension
from jinja2.sandbox import ImmutableSandboxedEnvironment


class Rejected(Exception):
    """The template refused the input through raise_exception()."""


class Broken(Exception):
    """The template crashed."""


class _Generation(Extension):
    """Accept ``{% generation %}``, which transformers uses for training masks."""

    tags = {"generation"}

    def parse(self, parser: Any) -> list[nodes.Node]:
        next(parser.stream)
        return parser.parse_statements(("name:endgeneration",), drop_needle=True)


def _reject(message: str) -> None:
    raise Rejected(message)


def _tojson(value: Any, ensure_ascii: bool = False, indent: int | None = None, **options: Any) -> str:
    return json.dumps(value, ensure_ascii=ensure_ascii, indent=indent, **options)


class ChatTemplate:
    def __init__(self, source: str, tokens: dict[str, str] | None = None) -> None:
        environment = ImmutableSandboxedEnvironment(
            trim_blocks=True, lstrip_blocks=True, extensions=[_Generation, "jinja2.ext.loopcontrols"]
        )
        environment.filters["tojson"] = _tojson
        environment.globals["raise_exception"] = _reject
        environment.globals["strftime_now"] = lambda style: datetime(2026, 1, 2).strftime(style)
        self.source = source
        self.tokens = tokens or {}
        try:
            self._template = environment.from_string(source)
        except Exception as error:
            raise Broken(f"the template doesn't compile: {error}") from error

    def render(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None, prompt: bool = False
    ) -> str:
        """Render messages. ``prompt`` adds the generation prompt."""
        try:
            return self._template.render(
                messages=messages, tools=tools, documents=None, add_generation_prompt=prompt, **self.tokens
            )
        except Rejected:
            raise
        except Exception as error:
            raise Broken(f"{type(error).__name__}: {error}") from error
