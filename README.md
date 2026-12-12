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

## What it checks

| Check | Fails when |
|---|---|
| `generation_prompt` | `add_generation_prompt=True` adds nothing, or changes earlier text |
| `content` | a system, user or assistant message is missing from the prompt |
| `prefix_stability` | adding a turn rewrites earlier turns |
| `roles` | an unknown role crashes the template instead of giving a clear error |
| `tool_calls` | a tool call, its arguments or the tool result is missing, or the template crashes |

Each check reports `PASS`, `WARN`, `FAIL` or `SKIP`. Removing old reasoning from history is a `WARN`, because many models do it on purpose.

## License

MIT
