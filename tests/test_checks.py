import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import templates

from chat_template_check import Broken, ChatTemplate, check, from_config, run


def status(source):
    """Worst status for each check."""
    order = ["PASS", "SKIP", "WARN", "FAIL"]
    worst = {}
    for result in run(ChatTemplate(source)):
        worst[result.check] = max(worst.get(result.check, "PASS"), result.status, key=order.index)
    return worst


class Checks(unittest.TestCase):
    def test_good_template(self):
        found = status(templates.GOOD)
        self.assertEqual(found.pop("tool_calls"), "WARN")  # string arguments are encoded twice
        self.assertEqual(set(found.values()), {"PASS"})

    def test_each_broken_template_fails_its_own_check(self):
        for source, name, expected in (
            (templates.NO_PROMPT, "generation_prompt", "FAIL"),
            (templates.DROPS_SYSTEM, "content", "FAIL"),
            (templates.COUNTS_TURNS, "prefix_stability", "FAIL"),
            (templates.DROPS_THINKING, "prefix_stability", "WARN"),
            (templates.NONE_CRASH, "tool_calls", "FAIL"),
            (templates.NO_PROMPT, "tool_calls", "SKIP"),
        ):
            self.assertEqual(status(source)[name], expected, name)

    def test_unknown_check(self):
        with self.assertRaises(ValueError):
            run(ChatTemplate(templates.GOOD), ["nope"])


class Loading(unittest.TestCase):
    def test_tokens_and_named_templates(self):
        named = [{"name": "tool_use", "template": "t"}, {"name": "default", "template": "{{ bos_token }}!"}]
        config = {"bos_token": {"content": "<s>"}, "eos_token": None, "chat_template": named}
        self.assertEqual(from_config(config).render([]), "<s>!")

    def test_folder_prefers_the_jinja_file(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "tokenizer_config.json").write_text(json.dumps({"chat_template": "old"}))
            Path(folder, "chat_template.jinja").write_text(templates.GOOD)
            self.assertEqual(check(folder, ["content"])[0].status, "PASS")

    def test_missing_and_invalid(self):
        with self.assertRaises(ValueError):
            from_config({})
        with self.assertRaises(Broken):
            ChatTemplate("{% if %}")

    def test_generation_tag_and_sandbox(self):
        self.assertEqual(ChatTemplate("{% generation %}a{% endgeneration %}").render([]), "a")
        with self.assertRaises(Broken):
            ChatTemplate("{{ ''.__class__.__mro__ }}").render([])


if __name__ == "__main__":
    unittest.main()
