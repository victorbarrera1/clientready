import unittest

from clientready import triage
from clientready.engagement import load
from tests.helpers import TempProject


def statuses(engagement):
    return {p.name: p.status for p in triage.triage(engagement)}


class TriageTest(TempProject):
    def test_example_is_green(self):
        points = triage.triage(load(self.toml))
        self.assertEqual(triage.verdict(points)[0], triage.GREEN)

    def test_vague_outcome_is_red(self):
        self.edit("outcome = \"Every new website lead", "outcome = \"Add AI to the clinic\" # ")
        engagement = load(self.toml)
        self.assertEqual(statuses(engagement)["Outcome"], triage.RED)
        self.assertEqual(triage.verdict(triage.triage(engagement))[0], triage.RED)

    def test_unmeasurable_outcome_is_amber(self):
        self.edit("outcome = \"Every new website lead", "outcome = \"Leads are handled better\" # ")
        self.assertEqual(statuses(load(self.toml))["Outcome"], triage.AMBER)

    def test_fully_automatic_is_amber(self):
        self.edit('human_approval = "Reception', 'human_approval = "none" # ')
        self.assertEqual(statuses(load(self.toml))["Human approval"], triage.AMBER)

    def test_missing_rollback_and_boundary(self):
        self.edit('rollback = "Turn', 'rollback = "" # ')
        self.edit('excluded_data = ["Patient medical records", "Payment details"]', "excluded_data = []")
        got = statuses(load(self.toml))
        self.assertEqual(got["Rollback"], triage.RED)
        self.assertEqual(got["Data boundary"], triage.AMBER)

    def test_few_examples_is_amber(self):
        self.edit("labeled_examples = 30", "labeled_examples = 3")
        text = self.toml.read_text(encoding="utf-8")
        cut = text.index('[[acceptance.cases]]\nid = "warm-prices"')
        end = text.index("[handover]")
        self.toml.write_text(text[:cut] + text[end:], encoding="utf-8")
        self.assertEqual(statuses(load(self.toml))["Evidence"], triage.AMBER)

    def test_render_has_verdict(self):
        text = triage.render(triage.triage(load(self.toml)))
        self.assertIn("Verdict: GREEN", text)
        self.assertEqual(text.count("[ok]"), 6)


if __name__ == "__main__":
    unittest.main()
