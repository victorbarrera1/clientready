import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from clientready import ai, n8n
from tests.test_n8n import example


class Fake(BaseHTTPRequestHandler):
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Fake.seen.append((self.path, self.headers.get("Authorization"), body))
        if self.path.endswith("/chat/completions"):
            answer = {"choices": [{"message": {"content": " It sorts your leads. "}}]}
        else:
            answer = {"response": "Ordena sus contactos."}
        data = json.dumps(answer).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class AITest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.prompt = ai.payload(n8n.analyze(example()), "Sort leads", "es")
        self.saved = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved)
        self.server.shutdown()
        self.server.server_close()

    def test_payload_has_no_settings_or_secrets(self):
        self.assertIn("in Spanish", self.prompt)
        self.assertIn("Classify lead", self.prompt)
        self.assertNotIn("xoxb", self.prompt)
        self.assertNotIn("test@example.com", self.prompt)  # pinned data stays home

    def test_openai_compatible(self):
        os.environ.update(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base + "/v1")
        text, model = ai.summarize("openai", self.prompt, model="tiny")
        self.assertEqual((text, model), ("It sorts your leads.", "tiny"))
        path, auth, body = Fake.seen[-1]
        self.assertEqual((path, auth, body["model"]), ("/v1/chat/completions", "Bearer k", "tiny"))

    def test_ollama(self):
        os.environ["OLLAMA_HOST"] = self.base
        text, model = ai.summarize("ollama", self.prompt, model="llama3.1:8b")
        self.assertEqual(text, "Ordena sus contactos.")
        self.assertEqual(model, "Ollama llama3.1:8b")

    def test_errors(self):
        os.environ.pop("OPENAI_API_KEY", None)
        with self.assertRaises(ai.AIError):
            ai.summarize("openai", self.prompt)
        with self.assertRaises(ai.AIError):
            ai.summarize("nope", self.prompt)
        os.environ["OLLAMA_HOST"] = "http://127.0.0.1:9"
        with self.assertRaises(ai.AIError):
            ai.summarize("ollama", self.prompt, timeout=2)


if __name__ == "__main__":
    unittest.main()
