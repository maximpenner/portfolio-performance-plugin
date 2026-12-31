"""Checks what verify.py looks for in the page of a plugin, without Portfolio Performance."""

import sys
import unittest
from pathlib import Path

# testfiles_pp/tests/test_verify.py
TESTFILES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTFILES))

from verify import PAGES, PLUGINS  # noqa: E402


class PagesTest(unittest.TestCase):
    def test_the_plugins_still_write_what_is_looked_for(self):
        for plugin, verdict in PAGES.items():
            labels = PLUGINS / "python" / plugin / "rendering" / "labels.py"
            self.assertIn(verdict, labels.read_text(encoding="utf-8"), plugin)


if __name__ == "__main__":
    unittest.main()
