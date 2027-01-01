import re
import unittest

import support

from rendering import render_page
from rendering.example import SOURCE

TABS = [
    "Text",
    "Tiles",
    "Key and values",
    "Notices",
    "Panel and button",
    "Input, select and slider",
    "Table",
    "Tabs",
    "Dialog",
    "Timeline",
    "Charts",
    "Sankey diagram",
]


class GalleryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = render_page(support.sample_gui())

    def test_one_tab_per_element(self):
        # the tab "Tabs" shows tabs of its own, with other labels
        labels = re.findall(r'<pp-tab label="([^"]*)"', self.html)
        self.assertEqual(TABS, [label for label in labels if label in TABS])

    def test_every_example_comes_with_its_html(self):
        # two of the headings are shown as elements: one in "Text", one inside the panel
        examples = self.html.count("<h3>") - 2
        self.assertGreater(examples, len(TABS))
        self.assertEqual(examples, self.html.count("<summary>%s</summary>" % SOURCE))

    def test_the_field_for_a_long_text_is_shown_with_a_text_of_two_lines(self):
        field = r'<pp-long-text heading="[^"]+"><textarea class="pp-input" rows="1">(.*?)</textarea>'
        self.assertEqual(re.search(field, self.html, re.DOTALL).group(1).count("\n"), 1)

    def test_every_kind_of_chart_is_shown(self):
        for kind in ("line", "bar", "pie", "doughnut"):
            self.assertIn('{"type":"%s"' % kind, self.html)

    def test_page_brings_the_files_of_its_elements(self):
        for name in ("pp-timeline", "pp-chart", "pp-sankey", "pp-period"):
            self.assertIn("customElements.define('%s'" % name, self.html)


if __name__ == "__main__":
    unittest.main()
