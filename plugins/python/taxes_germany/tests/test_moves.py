import unittest
from decimal import Decimal as D

from support import BUY, DELIVERY_IN, DELIVERY_OUT, SELL, TRANSFER, booking, day, portfolio, security

from calculating.tranches import Choice, arrivals_of, book, departures_of
from parsing import Arrangements

S = security()
P = portfolio("P")
Q = portfolio("Q")

OLD = booking(BUY, "2022-01-10", "10", S, P, uuid="old")
YOUNG = booking(BUY, "2024-02-01", "4", S, P, uuid="young")


class ArrivalsTest(unittest.TestCase):
    """Where the shares of an inbound delivery can have come from."""

    def arrival(self, *others, when="2024-07-08"):
        delivery = booking(DELIVERY_IN, when, "2", S, Q, uuid="in")
        (found,) = arrivals_of(book([OLD, delivery, *others]))
        self.assertEqual(found.transaction, delivery)
        return found

    def test_every_outbound_delivery_of_the_security_until_then(self):
        first = booking(DELIVERY_OUT, "2023-07-01", "3", S, P, uuid="first")
        second = booking(DELIVERY_OUT, "2024-07-08", "1", S, P, uuid="second")
        later = booking(DELIVERY_OUT, "2024-07-09", "2", S, P, uuid="later")
        other = booking(DELIVERY_OUT, "2024-07-01", "2", security("T"), P, uuid="other")

        found = self.arrival(first, second, later, other)
        self.assertEqual(found.sources, (first, second))
        # neither has the same number of shares
        self.assertIsNone(found.likely_source)

    def test_likely_if_as_many_shares_left_not_long_before(self):
        def out(when, shares="2"):
            return booking(DELIVERY_OUT, when, shares, S, P, uuid=when)

        self.assertEqual(self.arrival(out("2024-06-01"), out("2024-07-01")).likely_source.uuid, "2024-07-01")
        self.assertEqual(self.arrival(out("2024-04-09")).likely_source.uuid, "2024-04-09")
        # 91 days
        self.assertIsNone(self.arrival(out("2024-04-08")).likely_source)
        self.assertIsNone(self.arrival(out("2024-07-01", "1.9")).likely_source)
        self.assertIsNone(self.arrival().likely_source)

    def test_only_inbound_deliveries(self):
        self.assertEqual(arrivals_of(book([OLD, booking(TRANSFER, "2024-06-01", "5", S, P, to=Q)])), ())


class DeparturesTest(unittest.TestCase):
    """The transfers and outbound deliveries that could have taken other shares than they did."""

    def departures(self, *others, arrangements=Arrangements()):
        return departures_of(book([OLD, YOUNG, *others], arrangements))

    def test_says_which_shares_were_there_and_which_were_taken(self):
        transfer = booking(TRANSFER, "2024-06-01", "11", S, P, to=Q, uuid="moved")
        (found,) = self.departures(transfer)

        self.assertEqual(found.transaction, transfer)
        self.assertEqual(
            found.choices,
            (Choice(OLD, day("2022-01-10"), D(10), D(10)), Choice(YOUNG, day("2024-02-01"), D(4), D(1))),
        )

        (found,) = self.departures(transfer, arrangements=Arrangements(chosen={"moved": {"young": D(4)}}))
        self.assertEqual([choice.taken for choice in found.choices], [D(7), D(4)])

    def test_shares_of_one_purchase_that_went_different_ways_are_one_choice(self):
        away = booking(TRANSFER, "2023-06-01", "4", S, P, to=Q)
        back = booking(TRANSFER, "2023-09-01", "4", S, Q, to=P)
        (found,) = self.departures(away, back, booking(TRANSFER, "2024-06-01", "8", S, P, to=Q, uuid="moved"))

        self.assertEqual([(choice.held, choice.taken) for choice in found.choices], [(D(10), D(8)), (D(4), D(0))])

    def test_an_outbound_delivery_too_but_no_sale(self):
        delivery = booking(DELIVERY_OUT, "2024-06-01", "3", S, P)
        sale = booking(SELL, "2024-07-01", "3", S, P)

        self.assertEqual([found.transaction for found in self.departures(delivery, sale)], [delivery])

    def test_nothing_to_choose(self):
        # everything was taken
        self.assertEqual(self.departures(booking(TRANSFER, "2024-06-01", "14", S, P, to=Q)), ())
        # all shares came with one purchase
        self.assertEqual(self.departures(booking(TRANSFER, "2023-06-01", "3", S, P, to=Q)), ())


if __name__ == "__main__":
    unittest.main()
