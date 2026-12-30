import unittest
from decimal import Decimal as D

from support import BUY, DELIVERY_IN, DELIVERY_OUT, SELL, TRANSFER, booking, day, portfolio, security

from builders import quotes
from calculate import Currencies
from parse import ExchangeRates

from calculating.lots import YearHeld, lots_of
from calculating.sales import past_sales_of
from calculating.tranches import book
from parsing import Acquisition, Arrangements

S = security()
P = portfolio("P")
Q = portfolio("Q")
R = portfolio("R")

EUR_ONLY = Currencies("EUR", [])
# one euro costs 1.25 dollars in 2022 and 2 dollars from 2024 on
WITH_DOLLARS = Currencies("EUR", [ExchangeRates("EUR", "USD", quotes(("2022-01-01", "1.25"), ("2024-01-01", "2")))])


def lots(bookings, at=P, before=2026, arrangements=Arrangements(), currencies=EUR_ONLY, running=None):
    """What is held at last in a securities account."""
    (position,) = [p for p in book(bookings, arrangements).positions if p.portfolio == at]
    return lots_of(position.tranches, before, currencies, arrangements.acquired, running)


def years(lot):
    return [(held.year, held.portfolio, held.months) for held in lot.years]


class LotsTest(unittest.TestCase):
    """What the shares of a tranche bring along."""

    PURCHASE = booking(BUY, "2023-03-10", "10", S, P, amount="1010", fee="10")

    def test_the_years_at_whose_end_the_shares_were_held(self):
        (lot,) = lots([self.PURCHASE])

        self.assertEqual((lot.shares, lot.cost), (D(10), D(101)))
        # bought in March: ten months of the first year
        self.assertEqual(lot.years, (YearHeld(2023, P, 10), YearHeld(2024, P, 12), YearHeld(2025, P, 12)))
        self.assertEqual((lot.years_under_way, lot.earlier_lump_sums, lot.is_from_before_2018), ((), D(0), False))

    def test_only_years_that_are_over(self):
        self.assertEqual([held.year for held in lots([self.PURCHASE], before=2024)[0].years], [2023])
        self.assertEqual(lots([self.PURCHASE], before=2023)[0].years, ())

    def test_the_running_year_does_not_count_with_the_others(self):
        (lot,) = lots([self.PURCHASE], before=2024, running=2024)
        self.assertEqual((years(lot), lot.running), ([(2023, P, 10)], YearHeld(2024, P, 12)))
        # bought in it
        (lot,) = lots([self.PURCHASE], before=2023, running=2023)
        self.assertEqual((years(lot), lot.running), ([], YearHeld(2023, P, 10)))
        # nothing is expected for shares that are sold, or that are only bought in a later year
        self.assertIsNone(lots([self.PURCHASE])[0].running)
        self.assertIsNone(lots([self.PURCHASE], before=2022, running=2022)[0].running)

    def test_the_running_year_belongs_to_the_account_the_shares_are_in_at_its_end(self):
        moved = [self.PURCHASE, booking(TRANSFER, "2025-02-03", "10", S, P, to=Q)]
        for running, holder in ((2024, P), (2025, Q)):
            self.assertEqual(lots(moved, Q, running, running=running)[0].running, YearHeld(running, holder, 12))

    def test_shares_that_were_moved_keep_what_they_had(self):
        moved = [self.PURCHASE, booking(TRANSFER, "2024-06-01", "4", S, P, to=Q)]
        (stayed,), (gone,) = lots(moved, P), lots(moved, Q)

        self.assertEqual((stayed.shares, gone.shares), (D(6), D(4)))
        self.assertEqual((stayed.cost, gone.cost), (D(101), D(101)))
        self.assertEqual(years(stayed), [(2023, P, 10), (2024, P, 12), (2025, P, 12)])
        # each year belongs to the securities account the shares were in at its end
        self.assertEqual(years(gone), [(2023, P, 10), (2024, Q, 12), (2025, Q, 12)])

    def test_halves_of_a_tranche_that_went_different_ways_are_two_lots(self):
        moved = [
            self.PURCHASE,
            booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
            booking(TRANSFER, "2025-06-01", "6", S, P, to=Q),
        ]
        first, second = lots(moved, Q)

        self.assertEqual((first.shares, second.shares), (D(4), D(6)))
        self.assertEqual(years(first)[1:], [(2024, Q, 12), (2025, Q, 12)])
        self.assertEqual(years(second)[1:], [(2024, P, 12), (2025, Q, 12)])

    def test_the_tranche_that_is_sold_first_comes_first(self):
        found = lots([booking(BUY, "2024-02-01", "4", S, P, amount="480"), self.PURCHASE])
        self.assertEqual([lot.tranche.acquired.year for lot in found], [2023, 2024])

    def test_a_year_at_whose_end_the_shares_were_under_way(self):
        found = lots(
            [
                self.PURCHASE,
                booking(DELIVERY_OUT, "2024-12-20", "10", S, P, uuid="out"),
                booking(DELIVERY_IN, "2025-01-08", "10", S, Q, uuid="in"),
            ],
            at=Q,
            arrangements=Arrangements(arrivals={"in": "out"}),
        )
        self.assertEqual(
            [(years(lot), lot.years_under_way) for lot in found], [([(2023, P, 10), (2025, Q, 12)], (2024,))]
        )

    def test_shares_bought_before_they_were_delivered(self):
        delivery = booking(DELIVERY_IN, "2024-03-01", "10", S, P, amount="1500", uuid="gift")
        known = Arrangements(acquired={"gift": Acquisition(day("2016-05-06"), D(80), "EUR", D("1.5"))})
        (lot,) = lots([delivery], arrangements=known)

        self.assertEqual((lot.cost, lot.earlier_lump_sums, lot.is_from_before_2018), (D(80), D("1.5"), True))
        # the years in the file count, and of these each month: they were bought long before
        self.assertEqual(years(lot), [(2024, P, 12), (2025, P, 12)])
        # without the entry
        (lot,) = lots([delivery])
        self.assertEqual((lot.cost, years(lot)[0], lot.is_from_before_2018), (D(150), (2024, P, 10), False))

    def test_no_vorabpauschale_before_2018(self):
        (lot,) = lots([booking(BUY, "2016-03-01", "10", S, P, amount="1000")], before=2020)

        self.assertEqual(years(lot), [(2018, P, 12), (2019, P, 12)])
        self.assertTrue(lot.is_from_before_2018)

        (lot,) = lots([booking(BUY, "2018-01-02", "10", S, P, amount="1000")], before=2020)
        self.assertFalse(lot.is_from_before_2018)

    def test_the_cost_with_the_exchange_rate_of_the_purchase(self):
        purchase = booking(BUY, "2023-03-10", "10", S, P, amount="1000", currency="USD")

        self.assertEqual(lots([purchase], currencies=WITH_DOLLARS)[0].cost, D(80))
        self.assertIsNone(lots([purchase])[0].cost)
        # nobody knows what these cost
        unknown = [booking(TRANSFER, "2024-06-01", "4", S, P, to=Q)]
        self.assertIsNone(lots(unknown, Q)[0].cost)


class PastSalesTest(unittest.TestCase):
    PURCHASES = [
        booking(BUY, "2022-03-01", "10", S, P, amount="1000"),
        booking(BUY, "2023-03-10", "10", S, P, amount="1200"),
    ]

    def sales(self, *bookings, year=2026, currencies=EUR_ONLY):
        return past_sales_of(book(self.PURCHASES + list(bookings)), year, currencies, {})

    def test_the_shares_it_took_and_what_it_brought(self):
        sale = booking(SELL, "2024-08-01", "12", S, P, amount="1560", fee="12", tax="48")
        (found,) = self.sales(sale)

        self.assertEqual(found.transaction, sale)
        self.assertEqual([(lot.shares, lot.cost) for lot in found.lots], [(D(10), D(100)), (D(2), D(120))])
        # 1560 arrived after a fee of 12 and taxes of 48: the taxes belong to what was brought in
        self.assertEqual(found.proceeds, D(134))
        self.assertTrue(found.is_covered)

    def test_no_vorabpauschale_for_the_year_of_the_sale(self):
        first, second = self.sales(
            booking(SELL, "2024-12-30", "1", S, P, amount="100"), booking(SELL, "2025-01-02", "1", S, P, amount="100")
        )

        self.assertEqual([held.year for held in first.lots[0].years], [2022, 2023])
        # held at the end of 2024: this one counts too, a day later
        self.assertEqual([held.year for held in second.lots[0].years], [2022, 2023, 2024])

    def test_a_sale_that_is_dated_later_than_today(self):
        (found,) = self.sales(booking(SELL, "2029-08-01", "1", S, P, amount="100"), year=2024)
        self.assertEqual([held.year for held in found.lots[0].years], [2022, 2023, 2024])

    def test_in_the_currency_of_the_file_with_the_rate_of_the_day(self):
        sale = booking(SELL, "2024-08-01", "10", S, P, amount="2600", tax="40", currency="USD")

        (found,) = self.sales(sale, currencies=WITH_DOLLARS)
        self.assertEqual(found.proceeds, D(132))
        (found,) = self.sales(sale)
        self.assertIsNone(found.proceeds)

    def test_more_was_sold_than_was_held(self):
        (found,) = self.sales(booking(SELL, "2024-08-01", "21", S, P, amount="2100"))
        self.assertFalse(found.is_covered)

    def test_only_sales(self):
        self.assertEqual(
            self.sales(
                booking(DELIVERY_OUT, "2024-08-01", "1", S, P), booking(TRANSFER, "2024-08-01", "1", S, P, to=Q)
            ),
            (),
        )


if __name__ == "__main__":
    unittest.main()
