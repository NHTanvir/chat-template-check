"""Small templates, one good and the rest broken in one way each."""

_TURN = "<|im_start|>{{ m.role }}\n{{ m.content or '' }}"
_CALLS = "{% for c in m.tool_calls or [] %}<tool_call>{{ c.function | tojson }}</tool_call>{% endfor %}"
_END = "<|im_end|>\n{% endfor %}"
_PROMPT = "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}"
_LOOP = "{% for m in messages %}"

GOOD = (
    _LOOP + "{% if m.role not in ['system','user','assistant','tool'] %}"
    "{{ raise_exception('Unknown role ' ~ m.role) }}{% endif %}" + _TURN + _CALLS + _END + _PROMPT
)
NO_PROMPT = _LOOP + _TURN + _END
DROPS_SYSTEM = "{% for m in messages if m.role != 'system' %}" + _TURN + _END + _PROMPT
COUNTS_TURNS = "{{ messages | length }}" + _LOOP + _TURN + _END + _PROMPT
DROPS_THINKING = (
    _LOOP + "{% if loop.last and m.role == 'assistant' %}<think>\n\n</think>\n\n{% endif %}" + _TURN + _END + _PROMPT
)
NONE_CRASH = _LOOP + "{% if '<x>' in m.content %}{% endif %}" + _TURN + _CALLS + _END + _PROMPT
