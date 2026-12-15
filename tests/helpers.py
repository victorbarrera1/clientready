import shutil
import tempfile
import unittest
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parents[1] / "clientready" / "examples" / "lead_triage"


class TempProject(unittest.TestCase):
    """Each test gets its own copy of the example project."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        for item in EXAMPLE.iterdir():
            if item.is_file():
                shutil.copy(item, self.dir / item.name)
        self.toml = self.dir / "engagement.toml"

    def tearDown(self):
        self._tmp.cleanup()

    def edit(self, old, new):
        text = self.toml.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.toml.write_text(text.replace(old, new, 1), encoding="utf-8")
