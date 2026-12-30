"""What is calculated in the page: ``extremes.js`` and ``exponential.js``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import PLUGIN

from page_scripts import needs_engine, run_scripts

SCRIPTS = [PLUGIN / "calculating" / "extremes.js", PLUGIN / "calculating" / "exponential.js"]


def extremes_of(*values):
    return run_scripts(SCRIPTS, [("progressionExtremes", "of", (values,))])[0]


def curve_of(values, start=0):
    return run_scripts(SCRIPTS, [("progressionExponential", "of", (values, start))])[0]


def days_in(*periods):
    """Of ten days, the 27th of February to the 7th of March 2024.

    :param periods: each its two ends
    :return: for each the first day and the one after the last
    """
    calls = [
        ("progressionExtremes", "daysIn", ("2024-02-27", 10, {"from": start, "to": end})) for start, end in periods
    ]
    return [(days["start"], days["end"]) for days in run_scripts(SCRIPTS, calls)]


@needs_engine
class PeriodTest(unittest.TestCase):
    def test_the_day_after_a_number_of_days(self):
        # with the 29th of February and the end of a year
        calls = [("progressionExtremes", "dayAt", ("2024-02-27", days)) for days in (0, 2, 3, 308, 309)]

        self.assertEqual(
            run_scripts(SCRIPTS, calls), ["2024-02-27", "2024-02-29", "2024-03-01", "2024-12-31", "2025-01-01"]
        )

    def test_a_day_that_is_shown_is_in_the_period_with_it(self):
        self.assertEqual(days_in(("2024-02-29T00:00", "2024-02-29T23:59")), [(2, 3)])

    def test_from_the_first_to_the_last_day(self):
        # with the 29th of February, and beyond both ends
        self.assertEqual(
            days_in(
                ("2024-02-27T00:00", "2024-03-07T23:59"),
                ("2024-02-28T00:00", "2024-03-01T23:59"),
                ("2020-01-01T00:00", "2030-01-01T23:59"),
            ),
            [(0, 10), (1, 4), (0, 10)],
        )

    def test_an_end_without_a_limit(self):
        self.assertEqual(
            days_in(("", ""), ("2024-03-01T00:00", ""), ("", "2024-03-01T23:59")), [(0, 10), (3, 10), (0, 4)]
        )

    def test_a_day_counts_if_its_end_is_in_the_period(self):
        self.assertEqual(
            days_in(("2024-02-28T18:30", "2024-03-01T23:59"), ("2024-02-28T00:00", "2024-03-01T23:58")),
            [(1, 4), (1, 3)],
        )

    def test_no_day(self):
        for start, end in days_in(
            ("2024-03-08T00:00", ""),
            ("", "2024-02-26T23:59"),
            ("2024-03-02T00:00", "2024-03-01T23:59"),
            ("2024-03-02T10:00", "2024-03-02T09:00"),
        ):
            self.assertEqual(start, end)


@needs_engine
class ExtremesTest(unittest.TestCase):
    def test_the_example_of_the_document(self):
        found = extremes_of(1000, 1200, 900, 1100, 1250, 1240, 1230, 1245)

        self.assertEqual((found["highest"], found["lowest"]), (4, 2))
        self.assertEqual(found["drawdown"], {"top": 1, "bottom": 2, "share": 0.25, "amount": 300})
        self.assertEqual(found["recovery"], {"top": 1, "again": 4, "days": 3})
        # three days as well, which is not longer
        self.assertIsNone(found["open"])

    def test_of_several_alike_the_first(self):
        found = extremes_of(5, 9, 2, 9, 2, 9)

        self.assertEqual((found["highest"], found["lowest"]), (1, 2))
        self.assertEqual(found["drawdown"]["bottom"], 2)
        self.assertEqual(found["recovery"], {"top": 1, "again": 3, "days": 2})

    def test_the_drawdown_is_the_largest_in_percent_not_in_money(self):
        # 50 of 100, and later 90 of 1000
        found = extremes_of(100, 50, 1000, 910, 1000)

        self.assertEqual(found["drawdown"], {"top": 0, "bottom": 1, "share": 0.5, "amount": 50})

    def test_a_drawdown_goes_on_until_the_top_is_reached_again(self):
        # the rise in between does not end it
        self.assertEqual(extremes_of(100, 80, 95, 60, 100)["drawdown"], {
            "top": 0, "bottom": 3, "share": 0.4, "amount": 40,
        })

    def test_the_time_counts_from_the_last_day_at_the_top(self):
        found = extremes_of(100, 100, 100, 90, 95, 100)

        self.assertEqual(found["recovery"], {"top": 2, "again": 5, "days": 3})
        self.assertEqual(found["drawdown"]["top"], 2)

    def test_a_top_is_reached_again_also_by_passing_it(self):
        self.assertEqual(extremes_of(100, 90, 130)["recovery"], {"top": 0, "again": 2, "days": 2})

    def test_a_top_that_was_not_reached_again(self):
        self.assertEqual(extremes_of(100, 90, 100, 90, 90, 90)["open"], {"top": 2, "days": 3})
        self.assertEqual(extremes_of(100, 90, 100, 90, 90, 90)["recovery"]["days"], 2)
        self.assertEqual(extremes_of(100, 90)["open"], {"top": 0, "days": 1})
        self.assertIsNone(extremes_of(100, 90)["recovery"])

    def test_without_a_fall_there_is_nothing_but_the_two_points(self):
        for values, highest in (((5,), 0), ((5, 5, 5), 0), ((1, 2, 2, 3), 3)):
            found = extremes_of(*values)

            self.assertEqual((found["highest"], found["lowest"]), (highest, 0))
            self.assertEqual((found["drawdown"], found["recovery"], found["open"]), (None, None, None))

    def test_a_top_that_is_not_above_zero_has_no_percent(self):
        # more debts than assets
        found = extremes_of(-10, -20, -5, 0, -8)
        self.assertIsNone(found["drawdown"])
        self.assertEqual(found["recovery"], {"top": 0, "again": 2, "days": 2})

        # a fall below zero is more than all of it
        self.assertEqual(extremes_of(100, -20)["drawdown"]["share"], 1.2)


@needs_engine
class CurveTest(unittest.TestCase):
    def assert_curve(self, curve, per_year, values):
        self.assertAlmostEqual(curve["perYear"], per_year, places=5)
        self.assertEqual(len(curve["values"]), len(values))
        for value, expected in zip(curve["values"], values):
            self.assertAlmostEqual(value, expected, places=2)

    def test_a_net_worth_that_is_such_a_curve_is_found_again(self):
        # a year has 365 days; also a loss, and a short period
        for per_year, count in ((0.08, 1500), (-0.3, 700), (2.5, 40)):
            values = [1000 * (1 + per_year) ** (day / 365) for day in range(count)]
            self.assert_curve(curve_of(values), per_year, values)

    def test_a_level_net_worth_gains_nothing(self):
        self.assert_curve(curve_of([500] * 400), 0, [500] * 400)

    def test_the_example_of_the_document(self):
        curve = curve_of([1000, 1001, 1003])

        self.assertEqual([round(value, 2) for value in curve["values"]], [999.83, 1001.33, 1002.83])
        self.assertEqual(round(curve["perYear"], 3), 0.728)

    def test_no_other_curve_is_closer(self):
        values = [1000 + 3 * day + (200 if day % 90 < 45 else -200) for day in range(900)]
        curve = curve_of(values)

        def distance(height, per_year):
            factor = (1 + per_year) ** (1 / 365)
            return sum((value - height * factor**day) ** 2 for day, value in enumerate(values))

        height, per_year = curve["values"][0], curve["perYear"]
        least = distance(height, per_year)
        for change in (0.999, 1.001):
            self.assertGreater(distance(height * change, per_year), least)
            self.assertGreater(distance(height, per_year * change), least)

    def test_what_is_before_time_0_does_not_count(self):
        values = [1000 * 1.05 ** (day / 365) for day in range(400)]
        curve = curve_of([9, 99999, 0] + values, 3)

        self.assertEqual(curve["values"][:3], [None, None, None])
        self.assertAlmostEqual(curve["values"][3], 1000, places=2)
        self.assertAlmostEqual(curve["perYear"], 0.05, places=6)

    def test_no_curve(self):
        for values in (
            # through two days there is always one
            [100, 101],
            [0] * 50,
            [-100] * 50,
            # a jump, not a curve
            [0] * 99 + [100],
            [100] + [0] * 99,
        ):
            self.assertIsNone(curve_of(values), values)
        # too few days are left
        self.assertIsNone(curve_of([100] * 50, 48))
        self.assertIsNotNone(curve_of([100] * 50, 47))

    def test_a_gain_of_more_than_100000_percent_per_year_is_none(self):
        def rising(per_year):
            return [1000 * (1 + per_year) ** (day / 365) for day in range(50)]

        self.assertAlmostEqual(curve_of(rising(990))["perYear"], 990, places=1)
        self.assertIsNone(curve_of(rising(1010)))

    def test_time_0_is_the_first_day_of_the_period_with_a_transaction(self):
        booked = [0, 4, 7, 20]
        periods = ((0, 21), (4, 21), (5, 21), (8, 20), (20, 21))

        starts = run_scripts(SCRIPTS, [
            ("progressionExponential", "startIn", (booked, {"start": start, "end": end})) for start, end in periods
        ])
        self.assertEqual(starts, [0, 0, 2, None, 0])


if __name__ == "__main__":
    unittest.main()
