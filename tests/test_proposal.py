import unittest

from clientready import proposal
from clientready.engagement import load
from clientready.i18n import money
from tests.helpers import TempProject


class ProposalTest(TempProject):
    def test_english_sections_and_total(self):
        text = proposal.render(load(self.toml))
        self.assertIn("# Proposal: Lead triage assistant", text)
        self.assertIn("| **Total** | 3 | **900 USD** |", text)
        self.assertIn("90 USD per month.", text)
        self.assertIn("`draft_created` = `true`", text)
        self.assertIn('never "medical record"', text)
        self.assertIn("Rate: 45 USD per hour", text)

    def test_spanish(self):
        self.edit('language = "en"', 'language = "es"')
        text = proposal.render(load(self.toml))
        self.assertIn("# Propuesta:", text)
        self.assertIn("## Qué no incluye", text)
        self.assertIn("Cómo sabremos que está listo", text)

    def test_money(self):
        self.assertEqual(money(1500000, "CLP"), "$1.500.000 CLP")
        self.assertEqual(money(62502.5, "CLP"), "$62.502,50 CLP")
        self.assertEqual(money(12.5, "USD"), "12.50 USD")
        self.assertEqual(money(1200, "EUR"), "1,200 EUR")


if __name__ == "__main__":
    unittest.main()
