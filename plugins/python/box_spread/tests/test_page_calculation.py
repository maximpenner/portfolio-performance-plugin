"""What is calculated in the page: ``loan.js``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import PLUGIN

from page_scripts import needs_engine, run_scripts

CONDITIONS = {"upperStrike": 5200, "lowerStrike": 4200, "multiplier": 10, "fees": 6, "days": 154}


def rates_of(*loans):
    """For the rate of each loan, in percent, the rates of the chart."""
    calls = [("ppBoxSpreadLoan", "curveOf", (CONDITIONS, rate / 100)) for rate in loans]
    curves = run_scripts([PLUGIN / "calculating" / "loan.js"], calls)
    return [[round(point["rate"] * 100, 6) for point in curve] for curve in curves]


@needs_engine
class CurveTest(unittest.TestCase):
    def test_from_zero_to_three_percent_in_steps_of_a_fiftieth(self):
        (rates,) = rates_of(2.5)
        self.assertEqual((rates[:2], rates[-1], len(rates)), ([0, 0.02], 3, 151))

    def test_the_range_is_widened_to_the_next_whole_percent(self):
        above, below = rates_of(3.175, -0.4)
        self.assertEqual((above[0], above[-1]), (0, 4))
        self.assertEqual((below[0], below[-1]), (-1, 3))

    def test_wider_steps_only_for_a_range_above_ten_percent(self):
        ten, eleven = rates_of(9.5, 10.5)
        self.assertEqual((ten[1], ten[-1]), (0.02, 10))
        self.assertEqual((eleven[1], eleven[-1]), (0.04, 11))


if __name__ == "__main__":
    unittest.main()
