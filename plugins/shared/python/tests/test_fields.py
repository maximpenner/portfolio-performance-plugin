"""How a page writes its figures: ``pp-fields.js`` of ``plugins/shared/web``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest
from decimal import Decimal
from pathlib import Path

from support import SHARED

from page_scripts import needs_engine, run_scripts
from parse import Format
from render import Formatter

SCRIPTS = [SHARED / "web" / "pp-fields.js", Path(__file__).resolve().parent / "fields.js"]
ENGLISH = {"decimalSeparator": ".", "groupingSeparator": ","}


def written(*figures):
    """:param figures: each with its decimals and, if it can have one, whether it has a plus sign"""
    return run_scripts(SCRIPTS, [("ppFieldsCalls", "format", (ENGLISH, figures))])[0]


@needs_engine
class FormatTest(unittest.TestCase):
    def test_signs_and_groups(self):
        self.assertEqual(
            written([1234567.5, 2], [-1234.5, 2], [3, 2, True], [1234, 0]),
            ["1,234,567.50", "\u22121,234.50", "+3.00", "1,234"],
        )

    def test_what_is_written_as_zero_has_no_sign(self):
        self.assertEqual(written([-0.001, 2], [0.001, 2, True], [0, 0]), ["0.00", "0.00", "0"])

    def test_half_of_the_last_place_is_rounded_up(self):
        # 180 x 0.26375 is 47.475, but a little less in the memory of a computer
        tax = 180 * 0.26375
        self.assertEqual(written([tax, 2], [-tax, 2], [1.005, 2], [0.125, 2]), ["47.48", "\u221247.48", "1.01", "0.13"])
        self.assertEqual(written([47.4749, 2], [0.12345678, 8], [0.123456784, 8]), ["47.47"] + ["0.12345678"] * 2)

    def test_the_same_as_python_writes(self):
        formatter = Formatter(Format(".", ",", "yyyy-MM-dd"))
        taxable = range(1, 400)
        self.assertEqual(
            written(*([amount * 0.26375, 2] for amount in taxable)),
            [formatter.number(amount * Decimal("0.26375"), 2) for amount in taxable],
        )


if __name__ == "__main__":
    unittest.main()
