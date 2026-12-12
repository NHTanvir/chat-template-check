# chat-template-check

`chat-template-check` is a Python CLI and pytest plugin that tests Hugging Face chat templates.

A chat template is code that ships with a model, usually without tests. When it is wrong, the model just gets a bad prompt:

- a tool call with `content: None` crashes with `TypeError: argument of type 'NoneType' is not iterable`
- a system message disappears without an error
- earlier turns are rewritten, so the prompt cache misses on every request

This tool renders small conversations through the template and checks the result. It reads only the template files, so it needs no model weights, no GPU and no `transformers`.

## Install

```bash
pip install git+https://github.com/NHTanvir/chat-template-check
```

Python 3.11+. The only dependency is Jinja2.

## Use it

```bash
chat-template-check ./my-model                          # a model folder
chat-template-check chat_template.jinja                 # one file
chat-template-check Qwen/Qwen3-0.6B                     # a model on the Hub
chat-template-check org/model --revision refs/pr/5      # a Hub pull request
```

For Hub models it downloads `tokenizer_config.json` and `chat_template.jinja`, nothing else.

```text
PASS  generation_prompt: adds '<|im_start|>assistant\n'
PASS  content: ok
WARN  prefix_stability: reasoning is removed from earlier turns, so prompt caches miss there
WARN  roles: a message with an unknown role disappears without an error
PASS  tool_calls: ok
```

Add `--strict` to fail on warnings, `--json` for machine-readable output, or `--check NAME` to run one check. Exit codes: `0` ok, `1` a check failed, `2` the template can't be loaded.

## Use it in pytest

Installing the package adds a `chat_template_check` fixture:

```python
def test_template(chat_template_check):
    chat_template_check("path/to/model")                  # fails the test on FAIL
    chat_template_check("path/to/model", strict=True)     # also on WARN
```

## What it checks

| Check | Fails when |
|---|---|
| `generation_prompt` | `add_generation_prompt=True` adds nothing, or changes earlier text |
| `content` | a system, user or assistant message is missing from the prompt |
| `prefix_stability` | adding a turn rewrites earlier turns |
| `roles` | an unknown role crashes the template instead of giving a clear error |
| `tool_calls` | a tool call, its arguments or the tool result is missing, or the template crashes |

Each check reports `PASS`, `WARN`, `FAIL` or `SKIP`. Removing old reasoning from history is a `WARN`, because many models do it on purpose.

## Limits

It uses Jinja2, like transformers. llama.cpp and vLLM may use other Jinja engines, and those can behave differently. It does not test `parse_response` or response templates yet.

## License

MIT
