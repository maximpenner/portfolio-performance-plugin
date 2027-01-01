"""What is calculated in the page: ``statistics.js``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import PLUGIN

from page_scripts import needs_engine, run_scripts

SCRIPTS = [PLUGIN / "calculating" / "statistics.js"]

# the example of docs/transaction-statistics.md
EXAMPLE = [
    ("2024-01-31", -300), ("2024-02-29", -300), ("2024-03-28", -500), ("2024-03-28", -40), ("2025-01-31", -360),
]


def bookings(*entries):
    """:param entries: each a day, with or without a time, and an amount"""
    return [{"at": day if "T" in day else day + "T00:00", "amount": amount} for day, amount in entries]


def call(function, *arguments):
    return run_scripts(SCRIPTS, [("transactionStatistics", function, arguments)])[0]


def bars(found):
    return [(bar["from"], bar["to"], bar["count"]) for bar in found]


def sizes(*amounts):
    return bars(call("sizes", bookings(*(("2024-01-01", amount) for amount in amounts))))


@needs_engine
class ChosenTest(unittest.TestCase):
    def chosen(self, groups=("a",), account=None, start="", end=""):
        entries = [
            {"at": "2024-01-01T00:00", "group": "a", "account": 0, "amount": 1},
            {"at": "2024-01-02T09:30", "group": "a", "account": 1, "amount": 2},
            {"at": "2024-01-03T00:00", "group": "b", "account": 0, "amount": 3},
        ]
        choice = {"groups": list(groups), "account": account, "from": start, "to": end}
        return [entry["amount"] for entry in call("chosen", entries, choice)]

    def test_by_group_and_account(self):
        self.assertEqual(self.chosen(), [1, 2])
        self.assertEqual(self.chosen(("a", "b")), [1, 2, 3])
        self.assertEqual(self.chosen(("a", "b"), account=0), [1, 3])

    def test_both_minutes_belong_to_the_period(self):
        self.assertEqual(self.chosen(start="2024-01-02T09:30"), [2])
        self.assertEqual(self.chosen(start="2024-01-02T09:31"), [])
        self.assertEqual(self.chosen(end="2024-01-02T09:30"), [1, 2])
        self.assertEqual(self.chosen(end="2024-01-02T09:29"), [1])


@needs_engine
class SummaryTest(unittest.TestCase):
    def test_sizes_have_no_sign_and_the_total_has_one(self):
        found = call("summary", bookings(("2024-01-01", -10), ("2024-01-01", 4), ("2024-01-01", -1)))

        self.assertEqual(found, {"count": 3, "total": -7, "average": 5, "median": 4, "largest": 10})

    def test_the_median_of_an_even_number_is_between_the_two_in_the_middle(self):
        self.assertEqual(call("summary", bookings(*(("2024-01-01", n) for n in (9, 1, 3, 4))))["median"], 3.5)

    def test_nothing(self):
        self.assertIsNone(call("summary", []))


@needs_engine
class PeriodsTest(unittest.TestCase):
    def periods(self, entries, length, start, end, most=100):
        return call("perPeriod", bookings(*entries), length, start + "T00:00", end + "T23:59", most)

    def test_every_month_is_there_also_without_a_booking(self):
        entries = [("2023-12-31", 5), ("2024-02-01", -3), ("2024-02-29", 1)]
        found = self.periods(entries, "month", "2023-12-05", "2024-03-01")

        self.assertEqual([(time["year"], time["part"]) for time in found["periods"]],
                         [(2023, 11), (2024, 0), (2024, 1), (2024, 2)])
        self.assertEqual([time["incoming"] for time in found["periods"]], [5, 0, 1, 0])
        self.assertEqual([time["outgoing"] for time in found["periods"]], [0, 0, -3, 0])
        self.assertEqual([time["total"] for time in found["periods"]], [5, 5, 3, 3])
        self.assertFalse(found["isCut"])

    def test_quarters_and_years(self):
        entries = [("2023-03-31", 1), ("2023-04-01", 2), ("2024-12-31", 4)]

        quarters = self.periods(entries, "quarter", "2023-03-31", "2024-12-31")["periods"]
        self.assertEqual([(time["year"], time["part"]) for time in quarters[:2] + quarters[-1:]],
                         [(2023, 0), (2023, 1), (2024, 3)])
        self.assertEqual([time["incoming"] for time in quarters], [1, 2, 0, 0, 0, 0, 0, 4])

        years = self.periods(entries, "year", "2023-03-31", "2024-12-31")["periods"]
        self.assertEqual(
            [(time["year"], time["incoming"], time["total"]) for time in years], [(2023, 3, 3), (2024, 4, 7)]
        )

    def test_of_too_many_the_last_ones_with_the_right_total(self):
        found = self.periods([("0202-01-01", 5), ("2024-01-01", 1)], "year", "0202-01-01", "2024-01-01", most=2)

        self.assertTrue(found["isCut"])
        self.assertEqual([(time["year"], time["total"]) for time in found["periods"]], [(2023, 5), (2024, 6)])


@needs_engine
class HistogramTest(unittest.TestCase):
    def test_bars_of_equal_width_from_zero_on(self):
        # an amount at a limit is in the upper bar
        self.assertEqual(sizes(-60, 10, 5, 9.99, 35), [
            (0, 10, 2), (10, 20, 1), (20, 30, 0), (30, 40, 1), (40, 50, 0), (50, 60, 0), (60, 70, 1),
        ])

    def test_widths_are_round_numbers(self):
        widths = ((6, 1), (11.9, 1), (12, 2), (29, 2), (30, 5), (59, 5), (600, 100), (0.06, 0.01), (1, 0.1))
        for largest, width in widths:
            first = sizes(largest)[0]
            self.assertEqual(first[:2], (0, width), largest)

    def test_amounts_far_apart_get_wider_bars(self):
        self.assertEqual(sizes(200, 300, 450, 500, 2600), [
            (0, 200, 0), (200, 400, 2), (400, 600, 2), (600, 800, 0), (800, 1000, 0), (1000, 1200, 0), (1200, 1400, 0),
            (1400, 1600, 0), (1600, 1800, 0), (1800, 2000, 0), (2000, 2200, 0), (2200, 2400, 0), (2400, 2600, 0),
            (2600, 2800, 1),
        ])
        self.assertEqual(sizes(200, 300, 450, 500, 5000), [
            (200, 500, 3), (500, 1000, 1), (1000, 2000, 0), (2000, 5000, 0), (5000, 10000, 1),
        ])
        # exactly ten times the median is not far
        self.assertEqual(sizes(1, 1, 10)[0][0], 0)
        self.assertEqual([bar[0] for bar in sizes(0.03, 0.03, 0.5)], [0.02, 0.05, 0.1, 0.2, 0.5])

    def test_every_amount_is_in_one_bar(self):
        amounts = [0.01, 0.1, 0.3, 0.7, 1, 2, 5, 10, 19.99, 20, 50, 99, 100, 1000, 123456]
        for some in (amounts, amounts[6:12], amounts[:4]):
            self.assertEqual(sum(bar[2] for bar in sizes(*some)), len(some))

    def test_pauses_count_days_once_and_are_whole(self):
        found = call("pauses", bookings(
            ("2024-03-02", 1), ("2024-02-28T09:30", 1), ("2024-02-28T18:00", 1), ("2024-03-01", 1),
        ))

        # from the 28th of February to the 1st of March are two days in this year
        self.assertEqual(bars(found), [(1, 2, 1), (2, 3, 1)])

    def test_pauses_of_about_a_month(self):
        days = ["2024-01-15", "2024-02-15", "2024-03-15", "2024-04-15"]

        self.assertEqual(bars(call("pauses", bookings(*((day, 1) for day in days))))[-2:], [(25, 30, 1), (30, 35, 2)])

    def test_one_booking_has_no_pause(self):
        self.assertEqual(call("pauses", bookings(("2024-03-02", 1))), [])


@needs_engine
class CalendarTest(unittest.TestCase):
    def test_rhythm_by_number_and_by_amount(self):
        # a Sunday and a Monday
        entries = bookings(("2024-03-31T23:30", -5), ("2024-04-01", 2), ("2023-04-01", 1))

        number = call("rhythm", entries, False)
        self.assertEqual((number["months"][2], number["months"][3]), (1, 2))
        self.assertEqual((number["days"][0], number["days"][30]), (2, 1))
        self.assertEqual(number["weekdays"], [1, 0, 0, 0, 0, 1, 1])

        amount = call("rhythm", entries, True)
        self.assertEqual((amount["months"][2], amount["months"][3], amount["weekdays"][6]), (5, 3, 5))

    def test_the_latest_year_first_and_nothing_for_a_month_without_a_booking(self):
        latest, before = call("calendar", bookings(("2022-01-01", 4), ("2024-12-31", -5), ("2024-12-01", 5)))

        self.assertEqual((latest["year"], latest["total"], before["year"]), (2024, 0, 2022))
        # in and out is zero, which is not nothing
        self.assertEqual(latest["months"], [None] * 11 + [0])
        self.assertEqual(before["months"], [4] + [None] * 11)

    def test_the_largest_whatever_their_sign(self):
        entries = bookings(("2024-01-01", 5), ("2024-01-02", -9), ("2024-01-03", 5), ("2024-01-04", 1))

        found = call("largest", entries, 3)
        self.assertEqual([(entry["at"][:10], entry["amount"]) for entry in found],
                         [("2024-01-02", -9), ("2024-01-03", 5), ("2024-01-01", 5)])


@needs_engine
class ExampleTest(unittest.TestCase):
    """docs/transaction-statistics.md, "An example"."""

    def test_the_figures(self):
        entries = bookings(*EXAMPLE)

        self.assertEqual(
            call("summary", entries), {"count": 5, "total": -1500, "average": 300, "median": 300, "largest": 500}
        )
        years = call("perPeriod", entries, "year", "2024-01-31T00:00", "2025-01-31T23:59", 100)["periods"]
        self.assertEqual([(time["outgoing"], time["total"]) for time in years], [(-1140, -1140), (-360, -1500)])
        self.assertEqual(
            bars(call("sizes", entries)),
            [(0, 50, 1), (50, 100, 0), (100, 150, 0), (150, 200, 0), (200, 250, 0), (250, 300, 0), (300, 350, 2),
             (350, 400, 1), (400, 450, 0), (450, 500, 0), (500, 550, 1)],
        )
        self.assertEqual(bars(call("pauses", entries)), [(20, 50, 2), (50, 100, 0), (100, 200, 0), (200, 500, 1)])
        self.assertEqual(call("rhythm", entries, False)["days"][27:31], [2, 1, 0, 2])
        self.assertEqual(call("calendar", entries)[1]["months"][:4], [-300, -300, -540, None])


if __name__ == "__main__":
    unittest.main()
