"""What the page calculates: ``calculating/savings.js``.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import itertools
import unittest

from support import PLUGIN, entries_of

from page_scripts import needs_engine, run_scripts

SCRIPTS = (PLUGIN / "calculating" / "savings.js",)
CALCULATION = "ppSavingSensitivity"

MONTHS = {"monthly": 1, "quarterly": 3, "yearly": 12}


def plans_of(*entries) -> list:
    return run_scripts(SCRIPTS, [[CALCULATION, "planOf", [entry]] for entry in entries])


def plan_of(**changes) -> dict:
    return plans_of(entries_of(**changes))[0]


def sum_of(entries: dict) -> float:
    """The final sum calculated another way: every payment alone, from its day to the last one.

    A payment earns simple interest until interest is credited for the first time, and compound interest for
    every whole period after that.
    """
    every = MONTHS[entries["savingInterval"]]
    period = MONTHS[entries["interestInterval"]]
    monthly = entries["interest"] / 100 / 12
    last = int(entries["years"]) * 12

    def grown(amount: float, month: int) -> float:
        """:param month: how many months had passed when it was paid"""
        first = -month % period
        return amount * (1 + monthly * first) * (1 + monthly * period) ** ((last - month - first) // period)

    total = grown(entries["initial"], 0)
    for start in range(0, last, every):
        amount = entries["saving"] * (1 + entries["increase"] / 100) ** (start // 12)
        total += grown(amount, start if entries["timing"] == "advance" else start + every)
    return total


@needs_engine
class ExampleTest(unittest.TestCase):
    """The example of the document, figure by figure."""

    @classmethod
    def setUpClass(cls):
        cls.plan = plan_of()

    def test_the_key_figures(self):
        figures = self.plan["figures"]
        expected = {
            "initial": 10000,
            "payments": 240,
            "lastSaving": 500,
            "savings": 120000,
            "paidIn": 130000,
            "interest": 102643.24,
            "finalSum": 232643.24,
        }

        for name, value in expected.items():
            self.assertAlmostEqual(figures[name], value, places=2, msg=name)
        self.assertAlmostEqual(figures["interestShare"], 102643.24 / 232643.24, places=6)
        self.assertAlmostEqual(figures["interestPerPeriod"], 0.05 / 12)
        self.assertAlmostEqual(figures["effectiveRate"], (1 + 0.05 / 12) ** 12 - 1)

    def test_the_years_lead_to_the_final_sum(self):
        years = self.plan["tables"]["years"]

        self.assertEqual([year["year"] for year in years], list(range(1, 21)))
        before = 10000
        for year in years:
            self.assertAlmostEqual(year["sum"], before + year["savings"] + year["interest"], places=6)
            before = year["sum"]
        self.assertAlmostEqual(before, self.plan["figures"]["finalSum"])
        self.assertAlmostEqual(self.plan["sums"]["savings"], 120000)
        self.assertAlmostEqual(self.plan["sums"]["interest"], self.plan["figures"]["interest"])


@needs_engine
class FinalSumTest(unittest.TestCase):
    def test_every_combination_is_the_sum_of_its_payments(self):
        cases = [
            entries_of(savingInterval=saving, interestInterval=interest, timing=timing, increase=increase, years=7)
            for saving, interest, timing, increase in itertools.product(MONTHS, MONTHS, ("advance", "arrears"), (0, 3))
        ]

        for entries, plan in zip(cases, plans_of(*cases)):
            with self.subTest(**entries):
                self.assertAlmostEqual(plan["figures"]["finalSum"], sum_of(entries), places=5)

    def test_monthly_savings_with_yearly_interest_earn_simple_interest_within_the_year(self):
        common = dict(initial=0, saving=100, interest=12, interestInterval="yearly", years=1)
        arrears, advance = plans_of(entries_of(**common), entries_of(timing="advance", **common))

        # 1 % per month on what was paid in: 11 + 10 + ... + 0 months, or 12 + 11 + ... + 1
        self.assertAlmostEqual(arrears["figures"]["finalSum"], 1200 + 66)
        self.assertAlmostEqual(advance["figures"]["finalSum"], 1200 + 78)

    def test_without_interest_it_is_what_was_paid_in(self):
        figures = plan_of(interest=0)["figures"]

        self.assertEqual(figures["finalSum"], 130000)
        self.assertEqual((figures["interest"], figures["effectiveRate"]), (0, 0))

    def test_the_saving_rate_rises_after_each_year(self):
        years = plan_of(increase=10, years=3)["tables"]["years"]

        for year, saving in zip(years, (500, 550, 605)):
            self.assertAlmostEqual(year["saving"], saving)
            self.assertAlmostEqual(year["savings"], 12 * saving)

    def test_nothing_paid_in_has_no_share_of_interest(self):
        figures = plan_of(initial=0, saving=0)["figures"]

        self.assertEqual(figures["finalSum"], 0)
        self.assertIsNone(figures["interestShare"])


@needs_engine
class VariationTest(unittest.TestCase):
    """One entry is varied."""

    NAMES = ("saving", "interest", "initial", "years", "increase")

    def ranges_of(self, **changes) -> dict:
        charts = plan_of(**changes)["charts"]
        return {name: (charts[name]["categories"], charts[name]["mark"]) for name in self.NAMES}

    def assert_range(self, found, first, last, count, mark):
        values, at = found
        self.assertAlmostEqual(values[0], first)
        self.assertAlmostEqual(values[-1], last)
        self.assertEqual((len(values), at), (count, mark))

    def test_how_far_each_entry_is_varied(self):
        ranges = self.ranges_of()

        self.assert_range(ranges["saving"], 0, 1000, 21, 10)
        self.assert_range(ranges["interest"], 0, 10, 21, 10)
        self.assert_range(ranges["initial"], 0, 20000, 21, 10)
        self.assert_range(ranges["years"], 10, 30, 21, 10)
        self.assert_range(ranges["increase"], 0, 5, 11, 0)

    def test_a_range_ends_where_no_entry_can_be(self):
        ranges = self.ranges_of(interest=1.2, years=3, increase=99, saving=0, initial=0)

        self.assert_range(ranges["interest"], 0.2, 6.2, 13, 2)
        self.assert_range(ranges["years"], 1, 13, 13, 2)
        self.assert_range(ranges["increase"], 94, 100, 13, 10)
        # nothing to double
        self.assert_range(ranges["saving"], 0, 1000, 21, 0)
        self.assert_range(ranges["initial"], 0, 20000, 21, 0)

    def test_each_point_is_the_final_sum_of_that_entry(self):
        charts = plan_of(increase=2)["charts"]

        for name in self.NAMES:
            sums, paid = charts[name]["series"]
            for value, found, paid_in in zip(charts[name]["categories"], sums, paid):
                with self.subTest(name=name, value=value):
                    entries = entries_of(**{"increase": 2, name: value})
                    self.assertAlmostEqual(found, sum_of(entries), places=4)
                    self.assertAlmostEqual(paid_in, sum_of(dict(entries, interest=0)), places=4)

    def test_the_mark_is_at_what_is_entered(self):
        plan = plan_of(interest=1.2, years=3)

        for name in self.NAMES:
            chart = plan["charts"][name]
            self.assertAlmostEqual(chart["series"][0][chart["mark"]], plan["figures"]["finalSum"], msg=name)


@needs_engine
class OtherTimesTest(unittest.TestCase):
    def test_other_times_of_payment_have_the_same_amount_per_year(self):
        advance, arrears = plan_of(increase=2)["charts"]["timing"]["series"]
        entry = sum_of(entries_of(increase=2))

        for timing, found in (("advance", advance), ("arrears", arrears)):
            for interval, value in zip(MONTHS, found):
                other = entries_of(increase=2, saving=500 * MONTHS[interval], savingInterval=interval, timing=timing)
                self.assertAlmostEqual(value, sum_of(other) - entry, places=4)
        # what is entered, compared with itself
        self.assertEqual(arrears[0], 0)

    def test_interest_credited_less_often(self):
        (found,) = plan_of()["charts"]["crediting"]["series"]
        entry = sum_of(entries_of())

        for interval, value in zip(MONTHS, found):
            self.assertAlmostEqual(value, sum_of(entries_of(interestInterval=interval)) - entry, places=4)

    def test_how_the_sum_grows(self):
        plan = plan_of()
        growth = plan["charts"]["growth"]

        self.assertEqual(growth["categories"], list(range(21)))
        self.assertEqual([series[0] for series in growth["series"]], [10000, 0, 0])
        for year in plan["tables"]["years"]:
            self.assertAlmostEqual(sum(series[year["year"]] for series in growth["series"]), year["sum"])


if __name__ == "__main__":
    unittest.main()
