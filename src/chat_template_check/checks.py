"""The checks. Each one renders small conversations and compares the text."""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from .render import Broken, ChatTemplate, Rejected

_THINKING = re.compile(r"<think>.*?</think>\s*", re.S)

SYSTEM = {"role": "system", "content": "SYSTEM-7f3a"}
CHAT = [
    {"role": "user", "content": "USER-ONE-81c2"},
    {"role": "assistant", "content": "ANSWER-ONE-4d19"},
    {"role": "user", "content": "USER-TWO-a6e0"},
    {"role": "assistant", "content": "ANSWER-TWO-c35b"},
    {"role": "user", "content": "USER-THREE-92fd"},
]
TOOLS = [{"type": "function", "function": {
    "name": "lookup_9b2e", "description": "Look up a city",
    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
}}]  # fmt: skip


@dataclass(frozen=True)
class Result:
    check: str
    status: str  # PASS, WARN, FAIL or SKIP
    message: str

    def __str__(self) -> str:
        return f"{self.status}  {self.check}: {self.message}"


def generation_prompt(template: ChatTemplate) -> Iterator[tuple[str, str]]:
    plain = template.render(CHAT[:1])
    prompt = template.render(CHAT[:1], prompt=True)
    if not prompt.startswith(plain):
        yield "FAIL", "add_generation_prompt changes the earlier text"
    elif prompt == plain:
        yield "FAIL", "add_generation_prompt adds nothing"
    else:
        yield "PASS", f"adds {prompt[len(plain) :]!r}"


def content(template: ChatTemplate) -> Iterator[tuple[str, str]]:
    text = template.render(CHAT)
    lost = [message["role"] for message in CHAT if message["content"] not in text]
    if lost:
        yield "FAIL", f"lost messages: {', '.join(lost)}"
    try:
        if SYSTEM["content"] not in template.render([SYSTEM, *CHAT]):
            yield "FAIL", "the system message disappears"
    except Rejected as error:
        yield "WARN", f"system messages are refused: {error}"


def prefix_stability(template: ChatTemplate) -> Iterator[tuple[str, str]]:
    for count in range(1, len(CHAT)):
        before, after = template.render(CHAT[:count]), template.render(CHAT[: count + 1])
        if after.startswith(before):
            continue
        if _THINKING.sub("", after).startswith(_THINKING.sub("", before)):
            yield "WARN", "reasoning is removed from earlier turns, so prompt caches miss there"
        else:
            yield "FAIL", f"adding message {count + 1} rewrites the turns before it"
        return


def roles(template: ChatTemplate) -> Iterator[tuple[str, str]]:
    try:
        text = template.render([{"role": "critic", "content": "CRITIC-1e77"}, *CHAT[:1]])
    except Rejected as error:
        yield "PASS", f"unknown role refused: {error}"
    except Broken as error:
        yield "FAIL", f"unknown role crashes the template: {error}"
    else:
        if "CRITIC-1e77" not in text:
            yield "WARN", "a message with an unknown role disappears without an error"


def _tool_chat(empty: Any, arguments: Any) -> list[dict[str, Any]]:
    call = {"id": "call00001", "type": "function", "function": {"name": "lookup_9b2e", "arguments": arguments}}
    return [
        CHAT[0],
        {"role": "assistant", "content": empty, "tool_calls": [call]},
        {"role": "tool", "tool_call_id": "call00001", "name": "lookup_9b2e", "content": "RESULT-5c08"},
    ]


def tool_calls(template: ChatTemplate) -> Iterator[tuple[str, str]]:
    if "tool_calls" not in template.source:
        yield "SKIP", "the template has no tool support"
        return
    arguments = {"city": "CITY-e41d"}
    for label, empty in (("content None", None), ('content ""', "")):
        try:
            text = template.render(_tool_chat(empty, arguments), TOOLS)
        except (Broken, Rejected) as error:
            yield "FAIL", f"tool call with {label}: {error}"
            continue
        wanted = {"call": "CITY-e41d", "result": "RESULT-5c08"}
        lost = [name for name, marker in wanted.items() if marker not in text]
        if lost:
            yield "FAIL", f"tool call with {label}: the {' and '.join(lost)} disappeared"
    try:
        text = template.render(_tool_chat("", json.dumps(arguments)), TOOLS)
    except (Broken, Rejected) as error:
        yield "WARN", f"arguments as a JSON string are not accepted: {error}"
    else:
        if '\\"city\\"' in text:
            yield "WARN", "arguments as a JSON string are encoded twice"


CHECKS = {
    check.__name__: check for check in (generation_prompt, content, prefix_stability, roles, tool_calls)
}


def run(template: ChatTemplate, names: list[str] | None = None) -> list[Result]:
    """Run the checks. A check that reports nothing has passed."""
    results = []
    for name in names or CHECKS:
        if name not in CHECKS:
            raise ValueError(f"unknown check {name!r}, expected one of: {', '.join(CHECKS)}")
        try:
            found = [Result(name, *outcome) for outcome in CHECKS[name](template)]
        except (Broken, Rejected) as error:
            found = [Result(name, "FAIL", f"a normal conversation fails: {error}")]
        results += found or [Result(name, "PASS", "ok")]
    return results
