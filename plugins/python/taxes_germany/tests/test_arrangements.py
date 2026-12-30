import unittest
from dataclasses import replace
from decimal import Decimal as D

from support import (
    BUY,
    DELIVERY_IN,
    DELIVERY_OUT,
    SELL,
    TRANSFER,
    booking,
    day,
    document,
    portfolio,
    security,
    with_entries,
)

from parsing import Acquisition, Arrangements, file_key, read_arrangements

S = security()
P = portfolio("P")
Q = portfolio("Q")

BOOKINGS = (
    booking(BUY, "2022-01-10", "10", S, P, uuid="old"),
    booking(TRANSFER, "2024-06-01", "5", S, P, to=Q, uuid="moved"),
    booking(DELIVERY_OUT, "2024-07-01", "2", S, P, uuid="out"),
    booking(DELIVERY_IN, "2024-07-08", "2", S, Q, uuid="in"),
    booking(SELL, "2024-08-01", "1", S, P, uuid="sold"),
)


def file(bookings=BOOKINGS, state=None, **entered):
    """The file with what was entered for it."""
    made = document(bookings, "2025-06-01")
    return with_entries(made, **entered) if state is None else replace(made, plugin_state=state)


def read(**entered) -> Arrangements:
    return read_arrangements(file(**entered))


class ArrangementsTest(unittest.TestCase):
    def test_nothing_is_entered(self):
        self.assertEqual(read_arrangements(replace(file(), plugin_state=None)), Arrangements())
        self.assertEqual(read(), Arrangements())

    def test_what_is_entered_belongs_to_the_file(self):
        entered = {"transfers": {"moved": {"old": 3}}}
        of_another = {"files": {"/another.xml": entered}}

        self.assertEqual(read_arrangements(file(state=of_another)), Arrangements())
        self.assertEqual(read(**entered).chosen, {"moved": {"old": D(3)}})

    def test_the_file_is_named_by_its_path(self):
        info = file().file
        self.assertEqual(file_key(replace(info, path="/home/a.xml", label="a")), "/home/a.xml")
        # not saved yet
        self.assertEqual(file_key(replace(info, path=None, label="Unnamed")), "Unnamed")

    def test_shares_chosen_for_a_transfer_and_for_an_outbound_delivery(self):
        read_ones = read(transfers={"moved": {"old": D("2.5"), "young": 0}, "out": {"old": 1}})
        self.assertEqual(read_ones.chosen, {"moved": {"old": D("2.5")}, "out": {"old": D(1)}})

    def test_a_delivery_that_came_from_another_one(self):
        found = read(deliveries={"in": {"from": "out"}})
        self.assertEqual((found.arrivals, found.acquired), ({"in": "out"}, {}))

    def test_a_delivery_that_was_bought_earlier(self):
        found = read(deliveries={"in": {"on": "2019-05-06", "cost": D("80.5"), "lumpSums": D("1.2")}})
        self.assertEqual(found.arrivals, {})
        # the amounts are entered in the currency of the file
        self.assertEqual(found.acquired, {"in": Acquisition(day("2019-05-06"), D("80.5"), "EUR", D("1.2"))})

        # nothing was paid, and it was delivered on the day of the purchase
        self.assertEqual(
            read(deliveries={"in": {"on": "2024-07-08", "cost": 0, "lumpSums": D("0.5")}}).acquired,
            {"in": Acquisition(day("2024-07-08"), D(0), "EUR", D("0.5"))},
        )

        # only the day is needed
        self.assertEqual(
            read(deliveries={"in": {"on": "2019-05-06"}}).acquired,
            {"in": Acquisition(day("2019-05-06"), None, "EUR", D(0))},
        )

    def test_an_entry_that_does_not_fit_the_file_is_left_out(self):
        for deliveries in (
            {"gone": {"from": "out"}},
            # no inbound delivery
            {"out": {"from": "out"}},
            {"in": {"from": "gone"}},
            # no outbound delivery
            {"in": {"from": "sold"}},
            # bought after it was delivered
            {"in": {"on": "2024-07-09"}},
        ):
            self.assertEqual(read(deliveries=deliveries), Arrangements(), deliveries)

        for transfers in ({"gone": {"old": 1}}, {"sold": {"old": 1}}):
            self.assertEqual(read(transfers=transfers), Arrangements(), transfers)

    def test_a_delivery_does_not_come_from_one_after_it_or_of_another_security(self):
        other = security("T", "Other")
        later = replace(BOOKINGS[2], date_time=BOOKINGS[2].date_time.replace(month=8))
        of_other = replace(BOOKINGS[2], security=other)

        def entered(source):
            return read_arrangements(
                file(BOOKINGS[:2] + (source,) + BOOKINGS[3:], deliveries={"in": {"from": "out"}})
            )

        for source in (later, of_other):
            self.assertEqual(entered(source), Arrangements())
        # on the same day it does
        same_day = replace(BOOKINGS[2], date_time=BOOKINGS[3].date_time)
        self.assertEqual(entered(same_day).arrivals, {"in": "out"})

    def test_base_rates_by_year(self):
        found = read(baseRates={"2027": D("3.1"), "2028": -1, "2029": 0})
        self.assertEqual(found, Arrangements(base_rates={2027: D("0.031"), 2028: D("-0.01"), 2029: D(0)}))

    def test_what_is_no_base_rate_is_left_out(self):
        for rates in (
            {"2027": "3.1"}, {"2027": None}, {"2027": True}, {"2027": 100}, {"2027": -100}, {"next": 3}, {"": 3}, [3], 3
        ):  # fmt: skip
            self.assertEqual(read(baseRates=rates), Arrangements(), rates)

    def test_what_is_no_entry_is_left_out(self):
        for entered in (
            {"transfers": None, "deliveries": []},
            {"transfers": {"moved": "all"}, "deliveries": {"in": "out"}},
            {"transfers": {"moved": {"old": "3"}}, "deliveries": {"in": {"from": ["out"]}}},
            {"transfers": {"moved": {"old": -1}}, "deliveries": {"in": {"on": 20190506}}},
            {"transfers": {"moved": {"old": True}}, "deliveries": {"in": {"on": "yesterday"}}},
        ):
            found = read(**entered)
            self.assertEqual((found.arrivals, found.acquired), ({}, {}), entered)
            self.assertFalse(any(found.chosen.values()), entered)

        for state in ({"files": []}, {"files": {file_key(file().file): 3}}, {}):
            self.assertEqual(read_arrangements(file(state=state)), Arrangements())


if __name__ == "__main__":
    unittest.main()
