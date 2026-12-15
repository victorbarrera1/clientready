import unittest
from datetime import date

from clientready import changes
from clientready.engagement import load
from tests.helpers import TempProject


class ChangesTest(TempProject):
    def test_out_of_scope_is_detected(self):
        found = changes.classify(load(self.toml), "Can it also send the reply on WhatsApp?")
        self.assertEqual(found.kind, "out")
        self.assertIn("WhatsApp", found.match)

    def test_maybe_included(self):
        found = changes.classify(load(self.toml), "Please log every lead in the Leads sheet")
        self.assertEqual(found.kind, "in")

    def test_new_request(self):
        found = changes.classify(load(self.toml), "Generate a monthly PDF report")
        self.assertEqual(found.kind, "new")

    def test_spanish_words(self):
        self.edit('"WhatsApp or SMS messages"', '"Mensajes por WhatsApp o SMS"')
        found = changes.classify(load(self.toml), "¿También puede mandar la respuesta por WhatsApp?")
        self.assertEqual(found.kind, "out")

    def test_render_price_and_id(self):
        text = changes.render(load(self.toml), "Add a weekly digest", 4, "CR-007", today=date(2027, 1, 2))
        self.assertIn("# Change order CR-007", text)
        self.assertIn("| 4 | 45 USD | **180 USD** |", text)
        self.assertIn("2027-01-02", text)

    def test_next_id(self):
        folder = self.dir / "changes"
        self.assertEqual(changes.next_id(folder), "CR-001")
        folder.mkdir()
        (folder / "CR-001.md").write_text("x", encoding="utf-8")
        (folder / "CR-004.md").write_text("x", encoding="utf-8")
        self.assertEqual(changes.next_id(folder), "CR-005")


if __name__ == "__main__":
    unittest.main()
