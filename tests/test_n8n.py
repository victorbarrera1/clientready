import json
import tempfile
import unittest
from pathlib import Path

from clientready import n8n
from tests.helpers import EXAMPLE


def example():
    return json.loads((EXAMPLE / "workflow.json").read_text(encoding="utf-8"))


class AnalyzeTest(unittest.TestCase):
    def setUp(self):
        self.wf = n8n.analyze(example())

    def test_trigger_and_order(self):
        self.assertEqual([t["name"] for t in self.wf.triggers], ["Website form"])
        self.assertIn("POST request", n8n.describe_trigger(self.wf.triggers[0]))
        names = [s["name"] for s in self.wf.steps]
        self.assertEqual(names, ["Classify lead", "Is it hot?", "Draft reply", "Log lead", "Notify reception"])

    def test_credentials_are_names_only(self):
        labels = {c["label"]: c for c in self.wf.credentials}
        self.assertEqual(set(labels), {"OpenAI", "Gmail (OAuth)", "Google Sheets (OAuth)"})
        self.assertEqual(labels["Gmail (OAuth)"]["used_by"], ["Draft reply"])

    def test_ai_register_uses_attached_model(self):
        self.assertEqual(len(self.wf.ai), 1)
        use = self.wf.ai[0]
        self.assertEqual((use.step, use.provider, use.model), ("Classify lead", "OpenAI", "gpt-4o-mini"))
        self.assertEqual(use.fields, ["body.name", "body.message"])
        self.assertEqual(use.personal, ["body.name", "body.message"])

    def test_acting_steps(self):
        self.assertEqual([n["name"] for n in self.wf.acting], ["Draft reply", "Log lead", "Notify reception"])

    def test_findings(self):
        ids = {f.id for f in self.wf.findings}
        self.assertEqual(ids, {"no-error-workflow", "open-webhook", "hardcoded-secret", "pinned-data", "disabled-nodes"})

    def test_clean_workflow_has_fewer_findings(self):
        data = example()
        data["settings"]["errorWorkflow"] = "Alert me"
        data["nodes"][0]["parameters"]["authentication"] = "headerAuth"
        data["nodes"] = [n for n in data["nodes"] if not n.get("disabled") and n["name"] != "Notify reception"]
        data.pop("pinData")
        self.assertEqual(n8n.analyze(data).findings, [])


class ShapesTest(unittest.TestCase):
    def test_schedule_and_http_ai(self):
        data = {
            "name": "Daily digest",
            "nodes": [
                {"name": "Every morning", "type": "n8n-nodes-base.scheduleTrigger",
                 "parameters": {"rule": {"interval": [{"field": "days", "triggerAtHour": 8}]}}},
                {"name": "Ask Claude", "type": "n8n-nodes-base.httpRequest",
                 "parameters": {"method": "POST", "url": "https://api.anthropic.com/v1/messages",
                                "jsonBody": "={{ JSON.stringify({text: $json.customer_email}) }}"}},
                {"name": "Get rows", "type": "n8n-nodes-base.googleSheets", "parameters": {"operation": "read"}},
            ],
            "connections": {"Every morning": {"main": [[{"node": "Get rows"}]]}, "Get rows": {"main": [[{"node": "Ask Claude"}]]}},
            "settings": {},
        }
        wf = n8n.analyze(data)
        self.assertIn("08:00", n8n.describe_trigger(wf.triggers[0]))
        self.assertEqual(wf.ai[0].provider, "Anthropic")
        self.assertEqual(wf.ai[0].personal, ["customer_email"])
        self.assertEqual(wf.acting, [])  # reading a sheet changes nothing
        self.assertIn("no-timezone", {f.id for f in wf.findings})
        self.assertIn("ai-unchecked", {f.id for f in wf.findings})

    def test_cli_list_export_and_bad_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "list.json"
            good.write_text(json.dumps([example()]), encoding="utf-8")
            self.assertEqual(n8n.load(good).name, "Lead triage (Sonrisa Dental)")
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"hello": 1}', encoding="utf-8")
            with self.assertRaises(ValueError):
                n8n.load(bad)

    def test_humanize(self):
        self.assertEqual(n8n.humanize("n8n-nodes-base.googleSheets"), "Google Sheets")
        self.assertEqual(n8n.credential_label("openAiApi"), "OpenAI")
        self.assertEqual(n8n.credential_label("slackOAuth2Api"), "Slack (OAuth)")


if __name__ == "__main__":
    unittest.main()
