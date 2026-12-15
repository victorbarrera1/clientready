import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from clientready.cli import main
from clientready.engagement import load


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class EndToEndTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name) / "acme"
        self.old = os.getcwd()

    def tearDown(self):
        os.chdir(self.old)
        self._tmp.cleanup()

    def test_full_flow(self):
        code, out, _ = run("init", str(self.dir), "--example")
        self.assertEqual(code, 0)
        os.chdir(self.dir)
        self.assertEqual(run("triage")[0], 0)
        self.assertEqual(run("proposal")[0], 0)
        self.assertTrue((self.dir / "proposal.md").exists())

        code, out, _ = run("change", "Can it also send the reply on WhatsApp?", "--hours", "6")
        self.assertEqual(code, 0)
        self.assertIn("NOT included", out)
        self.assertIn("270 USD", out)
        self.assertTrue((self.dir / "changes" / "CR-001.md").exists())

        code, out, _ = run("accept", "-q")
        self.assertEqual(code, 0, out)
        self.assertIn("5/5 checks passed", out)

        code, out, _ = run("handover", "--ai", "mock")
        self.assertEqual(code, 0)
        pack = self.dir / "handover"
        text = (pack / "HANDOVER.md").read_text(encoding="utf-8")
        self.assertIn("The workflow is the same one that passed acceptance", text)
        self.assertIn("Draft written with AI (mock)", text)
        self.assertIn("`acceptance-report.md`", text)
        shipped = (pack / "workflow.json").read_text(encoding="utf-8")
        self.assertNotIn("xoxb-", shipped)
        self.assertNotIn("pinData", shipped)
        self.assertNotIn("xoxb-", text)

    def test_change_total_uses_money_format(self):
        run("init", str(self.dir), "--example")
        os.chdir(self.dir)
        toml = self.dir / "engagement.toml"
        text = toml.read_text(encoding="utf-8")
        text = text.replace('currency = "USD"', 'currency = "CLP"').replace("hourly_rate = 45", "hourly_rate = 25000")
        toml.write_text(text, encoding="utf-8")
        code, out, _ = run("change", "Connect it to the ERP", "--hours", "60")
        self.assertEqual(code, 0)
        self.assertIn("60 h = $1.500.000 CLP", out)
        self.assertNotIn("e+", out)

    def test_unknown_case_keeps_the_last_report(self):
        run("init", str(self.dir), "--example")
        os.chdir(self.dir)
        self.assertEqual(run("accept", "-q")[0], 0)
        report = (self.dir / "acceptance-report.json").read_text(encoding="utf-8")
        code, _, err = run("accept", "--case", "typo")
        self.assertEqual(code, 1)
        self.assertIn("unknown case id: typo", err)
        self.assertEqual((self.dir / "acceptance-report.json").read_text(encoding="utf-8"), report)

    def test_changed_workflow_is_flagged(self):
        run("init", str(self.dir), "--example")
        os.chdir(self.dir)
        run("accept", "-q")
        path = self.dir / "workflow.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["nodes"][0]["parameters"]["path"] = "renamed"
        path.write_text(json.dumps(data), encoding="utf-8")
        run("handover")
        text = (self.dir / "handover" / "HANDOVER.md").read_text(encoding="utf-8")
        self.assertIn("The workflow changed after acceptance", text)

    def test_failing_acceptance_exit_code(self):
        run("init", str(self.dir), "--example")
        toml = self.dir / "engagement.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace('label = "cold"', 'label = "warm"'), encoding="utf-8")
        code, out, _ = run("accept", str(toml), "-q")
        self.assertEqual(code, 1)
        self.assertIn("cold-spam", out)

    def test_blank_init_loads_and_is_red(self):
        code, _, _ = run("init", str(self.dir), "--name", "Invoice filing", "--client", "Ferretería Sur")
        self.assertEqual(code, 0)
        engagement = load(self.dir)
        self.assertEqual(engagement.project["client"], "Ferretería Sur")
        self.assertEqual(run("triage", str(self.dir))[0], 2)
        self.assertEqual(run("init", str(self.dir))[0], 1)  # will not overwrite

    def test_redact_command(self):
        run("init", str(self.dir), "--example")
        out_file = self.dir / "clean.json"
        code, _, err = run("redact", str(self.dir / "workflow.json"), "-o", str(out_file))
        self.assertEqual(code, 0)
        self.assertIn("2 secret(s) hidden", err)
        self.assertNotIn("xoxb-", out_file.read_text(encoding="utf-8"))

    def test_errors_are_friendly(self):
        code, _, err = run("triage", str(self.dir / "missing.toml"))
        self.assertEqual(code, 1)
        self.assertIn("clientready init", err)
        code, _, err = run("handover", "--ai", "openai", str(self.dir))
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
