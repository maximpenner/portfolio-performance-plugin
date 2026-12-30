"""What is calculated in the page: ``conversion.js``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import PLUGIN

from page_scripts import needs_engine, run_scripts

SCRIPTS = [PLUGIN / "calculating" / "conversion.js"]


def units_of(net_worth, start, prices):
    call = ("nwInFiatAndAssetsConversion", "unitsOf", (net_worth, {"start": start, "prices": prices}))
    return run_scripts(SCRIPTS, [call])[0]


@needs_engine
class ConversionTest(unittest.TestCase):
    def test_net_worth_divided_by_the_price_of_the_day(self):
        self.assertEqual(units_of([1000, 1200, -50], 0, [500, 400, 500]), [2, 3, -0.1])

    def test_nothing_where_the_asset_has_no_price(self):
        self.assertEqual(units_of([10, 20, 30, 40], 1, [10, 5]), [None, 2, 6, None])

    def test_the_example_of_the_document(self):
        before, second, third = units_of([1000, 995, 1020], 1, [1600, 1632])

        self.assertIsNone(before)
        self.assertAlmostEqual(second, 0.621875)
        self.assertAlmostEqual(third, 0.625)


if __name__ == "__main__":
    unittest.main()
