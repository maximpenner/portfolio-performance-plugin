"""Checks what verify.py looks for in the page of a plugin, without Portfolio Performance."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# testfiles_pp/tests/test_verify.py
TESTFILES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTFILES))

from verify import PAGES, PLUGINS, check_pages, verify  # noqa: E402

# a page that says that nothing is wrong, and one that says that something is
RIGHT = "<!DOCTYPE html>No problems found"
WRONG = "<!DOCTYPE html>The tranches do not add up"


class PagesTest(unittest.TestCase):
    def test_the_plugins_still_write_what_is_looked_for(self):
        for plugin, (verdict, _) in PAGES.items():
            labels = PLUGINS / "python" / plugin / "rendering" / "labels.py"
            self.assertIn(verdict, labels.read_text(encoding="utf-8"), plugin)

    def problems(self, page, failing):
        """What is found if every plugin writes this page for a story with so many steps that fail."""
        finished = subprocess.CompletedProcess([], 0, stdout=page.encode("utf-8"), stderr=b"")
        with mock.patch("verify.subprocess.run", return_value=finished):
            return check_pages(Path(__file__), {"failing_steps": failing, "failing_comparisons": 0})

    def test_a_page_that_says_what_the_story_expects(self):
        self.assertEqual(self.problems(RIGHT, failing=0), [])
        self.assertEqual(self.problems(WRONG, failing=1), [])

    def test_a_page_that_says_something_else(self):
        self.assertEqual(
            self.problems(WRONG, failing=0),
            [
                'taxes_germany: the page says "The tranches do not add up"',
                'sanity_check: the page does not say "No problems found"',
            ],
        )
        self.assertEqual(
            self.problems(RIGHT, failing=1),
            [
                'taxes_germany: the page does not say "The tranches do not add up"',
                'sanity_check: the page says "No problems found"',
            ],
        )


class UnreadableInputTest(unittest.TestCase):
    def test_an_input_that_cannot_be_read_is_a_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            inputs = {"no_json": "{", "other_version": '{"apiVersion": "99.0.0"}', "missing": None}
            for name, text in inputs.items():
                file = Path(folder) / name
                if text is not None:
                    file.write_text(text, encoding="utf-8")
                printed = io.StringIO()
                with self.subTest(name), contextlib.redirect_stdout(printed):
                    self.assertFalse(verify(file))
                self.assertIn("FAILED cannot be read: ", printed.getvalue(), name)


if __name__ == "__main__":
    unittest.main()
