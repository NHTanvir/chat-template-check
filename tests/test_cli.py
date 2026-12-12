import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).parent))
import templates

from chat_template_check import hub
from chat_template_check.cli import main


def run_cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Cli(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name, "chat_template.jinja")

    def test_exit_codes(self):
        self.file.write_text(templates.GOOD)
        self.assertEqual(run_cli(str(self.file))[0], 0)
        self.assertEqual(run_cli(str(self.file), "--strict")[0], 1)
        self.file.write_text(templates.NO_PROMPT)
        self.assertEqual(run_cli(str(self.file))[0], 1)
        self.file.write_text("{% if %}")
        self.assertEqual(run_cli(str(self.file))[0], 2)

    def test_json(self):
        self.file.write_text(templates.GOOD)
        _, out, _ = run_cli(str(self.file), "--json", "--check", "content")
        self.assertEqual(json.loads(out)["results"], [{"check": "content", "status": "PASS", "message": "ok"}])


class Hub(unittest.TestCase):
    def test_pull_request_revision(self):
        seen = []

        def fake(request, timeout):
            seen.append(request.full_url)
            if request.full_url.endswith(".json"):
                raise HTTPError(request.full_url, 404, "no", None, None)
            return contextlib.closing(io.BytesIO(templates.GOOD.encode()))

        with mock.patch.object(hub, "urlopen", fake):
            self.assertEqual(run_cli("org/model", "--revision", "refs/pr/5")[0], 0)
        self.assertIn("org/model/resolve/refs%2Fpr%2F5/tokenizer_config.json", seen[0])

    def test_bad_id(self):
        code, _, err = run_cli("not a model")
        self.assertEqual(code, 2)
        self.assertIn("not a model id", err)


if __name__ == "__main__":
    unittest.main()
