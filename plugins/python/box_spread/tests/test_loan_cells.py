"""What the script of the page writes into its cells.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import re
import unittest

from support import PLUGIN, SHARED

from page_scripts import needs_engine, run_scripts
from test_rendering import GERMAN, content_of, data_of, render

SCRIPTS = (
    SHARED / "web" / "pp-fields.js",
    PLUGIN / "calculating" / "loan.js",
    PLUGIN / "tests" / "page.js",
)


def rows_of(html: str) -> dict:
    """The texts of each row, by the names of their figures."""
    content = content_of(html)
    fields = re.findall(r'<input [^>]*data-loan-(figure|text|day)="([^"]*)"', content)
    cells = re.findall(r'<span data-loan-row="([^"]*)" data-loan="([^"]*)">', content)
    script = (PLUGIN / "rendering" / "loan_cells.js").read_text(encoding="utf-8")

    (texts,) = run_scripts(SCRIPTS, [["ppBoxSpreadPage", "textsOf", [script, data_of(html), fields, cells]]])

    rows = {}
    for (row, figure), text in zip(cells, texts):
        rows.setdefault(row, {})[figure] = text
    return rows


@needs_engine
class LoanCellsTest(unittest.TestCase):
    def test_the_example_of_the_document(self):
        self.assertEqual(
            rows_of(render())["as-entered"],
            {
                "days": "154",
                "fillPrice": "987.50",
                "proceeds": "9,869.00 EUR",
                "faceValue": "10,000.00 EUR",
                "interest": "131.00 EUR",
                "rate": "3.175 %",
            },
        )

    def test_a_fill_price_keeps_its_decimals(self):
        rows = rows_of(render())
        self.assertEqual([rows[row]["fillPrice"] for row in ("step-down", "step-up")], ["987.40", "987.60"])

        rows = rows_of(render(number_format=GERMAN))
        self.assertEqual([rows[row]["fillPrice"] for row in ("step-down", "step-up")], ["987,40", "987,60"])


if __name__ == "__main__":
    unittest.main()
