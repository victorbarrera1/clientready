import unittest

from clientready.redact import MASK, redact, redact_text


class RedactTest(unittest.TestCase):
    def test_known_key_shapes(self):
        samples = [
            "sk-proj-abcdefghijklmnopqrstuvwx",
            "sk-ant-api03-abcdefghijklmnop1234",
            "ghp_abcdefghijklmnopqrstuvwxyz0123",
            "xoxb-1234567890-abcdefghij",
            "AKIAABCDEFGHIJKLMNOP",
            "Bearer abcdefghijklmnop.qrst",
            "https://hooks.slack.com/services/T00/B00/abcdefgh",
            "https://api.example.com/v1?key=abcdef123456",
        ]
        for sample in samples:
            text, count = redact_text(sample)
            self.assertEqual(count, 1, sample)
            self.assertIn(MASK, text)

    def test_header_lists_and_secret_keys(self):
        data = {
            "headers": [{"name": "X-API-Key", "value": "plainvalue123"}, {"name": "Accept", "value": "json"}],
            "password": "hunter22",
            "token": "={{ $env.TOKEN }}",
        }
        clean, count = redact(data)
        self.assertEqual(count, 2)
        self.assertEqual(clean["headers"][0]["value"], MASK)
        self.assertEqual(clean["headers"][1]["value"], "json")
        self.assertEqual(clean["password"], MASK)
        self.assertEqual(clean["token"], "={{ $env.TOKEN }}")  # expressions are not secrets
        self.assertEqual(data["password"], "hunter22")  # input untouched

    def test_plain_text_untouched(self):
        self.assertEqual(redact_text("Hi Ana, see you on Thursday"), ("Hi Ana, see you on Thursday", 0))


if __name__ == "__main__":
    unittest.main()
