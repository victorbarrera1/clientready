import unittest

from clientready.engagement import EngagementError, load
from tests.helpers import TempProject


class LoadTest(TempProject):
    def test_loads_example(self):
        engagement = load(self.toml)
        self.assertEqual(engagement.project["client"], "Sonrisa Dental Clinic")
        self.assertEqual(len(engagement.cases), 5)
        self.assertEqual(engagement.cases[0].expect, {"label": "hot", "draft_created": True})

    def test_accepts_folder(self):
        self.assertEqual(load(self.dir).path.name, "engagement.toml")

    def test_missing_file(self):
        with self.assertRaisesRegex(EngagementError, "clientready init"):
            load(self.dir / "nope.toml")

    def test_bad_toml(self):
        self.toml.write_text("[project\n", encoding="utf-8")
        with self.assertRaises(EngagementError):
            load(self.toml)

    def test_reports_every_problem(self):
        self.edit('language = "en"', 'language = "fr"')
        self.edit('id = "warm-prices"', 'id = "hot-booking"')
        self.edit('runner = "command"', 'runner = "ftp"')
        self.edit("runs = 3", "runs = 0")
        with self.assertRaises(EngagementError) as ctx:
            load(self.toml)
        message = str(ctx.exception)
        self.assertIn("language", message)
        self.assertIn("repeated", message)
        self.assertIn("runner", message)
        self.assertIn("runs", message)

    def test_needs_project_table(self):
        self.toml.write_text('[scope]\noutcome = "x"\n', encoding="utf-8")
        with self.assertRaisesRegex(EngagementError, "project"):
            load(self.toml)


if __name__ == "__main__":
    unittest.main()
