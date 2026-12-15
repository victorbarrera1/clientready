import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from clientready import accept
from clientready.engagement import Case, load
from tests.helpers import TempProject


class CheckTest(unittest.TestCase):
    def test_subset_regex_and_lists(self):
        case = Case("c", "", {}, expect={"label": "hot", "draft": "re:^Hi \\w+"}, contains=["sonrisa"], not_contains=["$"])
        self.assertEqual(accept.check(case, [{"label": "hot", "draft": "Hi Ana, Sonrisa here", "x": 1}]), [])
        problems = accept.check(case, {"label": "warm", "draft": "Hello", "price": "$90"})
        self.assertEqual(len(problems), 4)

    def test_bool_is_not_int(self):
        case = Case("c", "", {}, expect={"ok": True})
        self.assertTrue(accept.check(case, {"ok": 1}))
        self.assertFalse(accept.check(case, {"ok": True}))

    def test_missing_key(self):
        case = Case("c", "", {}, expect={"label": "hot"})
        self.assertEqual(accept.check(case, "plain text"), ["missing 'label'"])


class CommandRunnerTest(TempProject):
    def test_example_passes(self):
        results = accept.run(load(self.toml))
        self.assertEqual(len(results), 5)
        self.assertTrue(all(r.passed for r in results))
        self.assertEqual(results[0].passed_runs, 3)

    def test_failure_is_reported(self):
        self.edit('expect = { label = "warm", draft_created = false }', 'expect = { label = "hot" }')
        results = {r.id: r for r in accept.run(load(self.toml))}
        self.assertFalse(results["warm-prices"].passed)
        self.assertIn("'label' was \"warm\"", results["warm-prices"].problems[0])

    def test_flaky_case_and_pass_rate(self):
        (self.dir / "flaky.py").write_text(
            "import json, pathlib, sys\n"
            "json.load(sys.stdin)\n"
            "p = pathlib.Path('count.txt')\n"
            "n = int(p.read_text()) + 1 if p.exists() else 1\n"
            "p.write_text(str(n))\n"
            "print(json.dumps({'label': 'hot' if n % 3 else 'warm'}))\n",
            encoding="utf-8",
        )
        self.edit('command = ["{python}", "fake_workflow.py"]', 'command = ["{python}", "flaky.py"]')
        self.edit("min_pass_rate = 1.0", "min_pass_rate = 0.6")
        result = accept.run(load(self.toml), only=["hot-booking"])
        self.assertEqual(len(result), 1)
        # expect also needs draft_created, so make the case lenient first
        self.edit('expect = { label = "hot", draft_created = true }', 'expect = { label = "hot" }')
        result = accept.run(load(self.toml), only=["hot-booking"])[0]
        self.assertEqual((result.passed_runs, result.runs), (2, 3))
        self.assertTrue(result.passed)

    def test_unknown_case_id_is_an_error(self):
        with self.assertRaises(accept.RunnerError) as caught:
            accept.run(load(self.toml), only=["emergency", "typo"])
        self.assertIn("typo", str(caught.exception))

    def test_crash_and_timeout(self):
        (self.dir / "boom.py").write_text("import sys\nsys.exit('model quota exceeded')\n", encoding="utf-8")
        self.edit('command = ["{python}", "fake_workflow.py"]', 'command = ["{python}", "boom.py"]')
        self.edit("runs = 3", "runs = 1")
        result = accept.run(load(self.toml), only=["emergency"])[0]
        self.assertFalse(result.passed)
        self.assertIn("quota", result.problems[0])

    def test_report_has_fingerprint(self):
        engagement = load(self.toml)
        data = accept.report_data(engagement, accept.run(engagement))
        self.assertTrue(data["passed"])
        self.assertEqual(len(data["workflow_fingerprint"]), 12)
        md, js = accept.write(engagement, data, self.dir)
        self.assertIn("5 of 5 checks passed.", md.read_text(encoding="utf-8"))
        self.assertTrue(json.loads(js.read_text(encoding="utf-8"))["passed"])

    def test_fingerprint_ignores_volatile_fields(self):
        path = self.dir / "workflow.json"
        before = accept.fingerprint(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["updatedAt"] = "2027-01-01"
        data["active"] = False
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(before, accept.fingerprint(path))
        data["nodes"][0]["parameters"]["path"] = "other"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertNotEqual(before, accept.fingerprint(path))


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.headers.get("X-Api-Key") != "secret-key":
            self.send_response(401)
            self.end_headers()
            return
        label = "hot" if "pain" in body["message"] else "warm"
        out = json.dumps([{"label": label}]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


class HttpRunnerTest(TempProject):
    def setUp(self):
        super().setUp()
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        super().tearDown()

    def test_webhook(self):
        import os

        url = f"http://127.0.0.1:{self.server.server_port}/webhook/leads"
        self.edit('runner = "command"', 'runner = "http"')
        self.edit('# url_env = "CLIENTREADY_WEBHOOK_URL"', 'url_env = "CR_TEST_URL"')
        self.edit('# header_env = { "X-Api-Key" = "CLIENTREADY_WEBHOOK_KEY" }', 'header_env = { "X-Api-Key" = "CR_TEST_KEY" }')
        self.edit("runs = 3", "runs = 1")
        self.edit('expect = { label = "warm", draft_created = false }', 'expect = { label = "warm" }')
        os.environ["CR_TEST_URL"] = url
        try:
            os.environ["CR_TEST_KEY"] = "wrong"
            first = accept.run(load(self.toml), only=["emergency"])[0]
            self.assertIn("HTTP 401", first.problems[0])
            os.environ["CR_TEST_KEY"] = "secret-key"
            results = {r.id: r for r in accept.run(load(self.toml), only=["emergency", "warm-prices"])}
        finally:
            os.environ.pop("CR_TEST_URL")
            os.environ.pop("CR_TEST_KEY")
        self.assertTrue(results["warm-prices"].passed)
        self.assertFalse(results["emergency"].passed)  # draft_created missing
        self.assertEqual(results["emergency"].output, [{"label": "hot"}])

    def test_missing_url(self):
        self.edit('runner = "command"', 'runner = "http"')
        self.edit('# url_env = "CLIENTREADY_WEBHOOK_URL"', 'url_env = "CR_UNSET_URL"')
        result = accept.run(load(self.toml), only=["emergency"])[0]
        self.assertIn("CR_UNSET_URL", result.problems[0])


if __name__ == "__main__":
    unittest.main()
