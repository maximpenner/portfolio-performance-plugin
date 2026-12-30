import re
import sys
import unittest
from pathlib import Path

# plugins/python/show_input/tests -> plugins/python/show_input
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from show_input import render_page, shorten  # noqa: E402


def content_of(html: str) -> str:
    """What the plugin put into the page, without the styles before it and the scripts of the elements after it."""
    return html[html.index("<body>") : html.index("<script>")]


class PageTest(unittest.TestCase):
    def setUp(self):
        self.html = content_of(render_page('{"file":{"name":"<b>"},"prices":[1,2],"timingsMillis":{"file":7}}'))

    def test_every_section_of_the_input_has_a_row(self):
        number = '<td class="pp-number">%s</td>'
        self.assertIn("<tr><td>file</td><td>object</td>" + number % 1 + number % 14 + number % "7 ms", self.html)
        self.assertIn("<tr><td>prices</td><td>list</td>" + number % 2 + number % 5 + number % "", self.html)

    def test_every_section_of_the_input_can_be_opened_and_is_closed_at_first(self):
        # the same element as in every other plugin
        self.assertEqual(
            re.findall(r"<details([^>]*)><summary>(\w+)", self.html),
            [(' class="pp-section"', name) for name in ("file", "prices", "timingsMillis")],
        )
        self.assertIn("&lt;b&gt;", self.html)
        self.assertNotIn("<b>", self.html)


class ShortenTest(unittest.TestCase):
    def test_long_lists_and_texts_say_what_is_left_out(self):
        self.assertEqual(shorten({"a": [1, 2, 3, 4, 5]}), {"a": [1, 2, 3, "... 2 more entries"]})
        self.assertEqual(shorten([1, 2, 3]), [1, 2, 3])
        self.assertEqual(shorten("x" * 201), "x" * 200 + "... (201 characters)")


if __name__ == "__main__":
    unittest.main()
