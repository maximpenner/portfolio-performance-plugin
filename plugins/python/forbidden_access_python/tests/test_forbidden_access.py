import sys
import unittest
from pathlib import Path

# plugins/python/forbidden_access_python/tests -> plugins/python/forbidden_access_python
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from forbidden_access_python import blocked_by, render_page  # noqa: E402


def fail():
    raise OSError("not possible\nmore about it")


class ForbiddenAccessTest(unittest.TestCase):
    """What is blocked is a matter of Portfolio Performance; here is how the plugin tells it."""

    def test_only_an_attempt_with_an_error_was_blocked(self):
        self.assertEqual(blocked_by(fail), "OSError: not possible")
        self.assertIsNone(blocked_by(lambda: None))

    def test_the_page_says_whether_something_got_through(self):
        blocked = render_page([("First", "OSError: no"), ("Second", "OSError: no")])
        self.assertIn("All 2 attempts were blocked.", blocked)
        self.assertNotIn("NOT", blocked)

        through = render_page([("First", "OSError: no"), ("Second", None)])
        self.assertIn("1 of 2 attempts were NOT blocked.", through)
        self.assertIn("<td>Second</td><td>NOT BLOCKED</td><td></td>", through)

    def test_nothing_is_tried_outside_of_portfolio_performance(self):
        self.assertIn("Nothing was tried", render_page(None))


if __name__ == "__main__":
    unittest.main()
