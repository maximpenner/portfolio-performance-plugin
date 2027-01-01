"""Dividends and interest: which bank they belong to, and how much of them is set off against losses."""

import unittest
from decimal import Decimal as D

from support import BUY, SELL, account, booking, document, portfolio, security

from calculating import calculate
from parse import TransactionKind as Kind

FUND = security("S")
OTHER = security("T", "Other ETF")
CASH = account("A")
P = portfolio("P", CASH)


def paid(kind, when, amount, of=None, at=CASH, **others):
    return booking(kind, when, None, of, amount=amount, account=at, **others)


def income(*bookings):
    """Of each: its day, the securities account and the amount."""
    results = calculate(document(bookings, "2025-06-01"))
    return [(str(one.transaction.date), one.portfolio.uuid, one.amount) for one in results.income]


class IncomeTest(unittest.TestCase):
    def test_belongs_to_the_securities_account_that_uses_the_cash_account(self):
        q = portfolio("Q", account("B"))
        found = income(
            booking(BUY, "2024-01-10", "1", FUND, P),
            booking(BUY, "2024-01-10", "9", FUND, q),
            paid(Kind.INTEREST, "2024-12-31", "3"),
            paid(Kind.DIVIDEND, "2024-05-02", "7", FUND),
        )
        # by day
        self.assertEqual(found, [("2024-05-02", "P", D(7)), ("2024-12-31", "P", D(3))])

    def test_before_fees_and_taxes(self):
        dividend = paid(Kind.DIVIDEND, "2024-05-02", "7", FUND, fee="1", tax="2")
        self.assertEqual(income(booking(BUY, "2024-01-10", "1", FUND, P), dividend), [("2024-05-02", "P", D(10))])

    def test_the_tax_that_was_booked_with_it(self):
        bought = booking(BUY, "2024-01-10", "1", FUND, P)
        dividend = paid(Kind.DIVIDEND, "2024-05-02", "7", FUND, fee="1", tax="2")
        interest = paid(Kind.INTEREST, "2024-12-31", "3")
        foreign = paid(Kind.DIVIDEND, "2024-05-03", "7", FUND, tax="2", currency="CHF")

        found = calculate(document([bought, dividend, interest, foreign], "2025-06-01")).income
        # without an exchange rate it is not known
        self.assertEqual([one.taxes for one in found], [D(2), None, D(0)])

    def test_of_several_accounts_it_is_the_one_that_held_most_on_that_day(self):
        q = portfolio("Q", CASH)
        found = income(
            booking(BUY, "2024-01-10", "5", FUND, P),
            booking(BUY, "2024-01-11", "3", FUND, q),
            booking(BUY, "2024-01-12", "9", OTHER, q),
            paid(Kind.DIVIDEND, "2024-05-02", "1", FUND),
            booking(SELL, "2024-06-03", "4", FUND, P),
            paid(Kind.DIVIDEND, "2024-07-02", "2", FUND),
        )
        self.assertEqual(found, [("2024-05-02", "P", D(1)), ("2024-07-02", "Q", D(2))])

    def test_a_cash_account_that_no_securities_account_uses(self):
        elsewhere = account("X")
        found = income(
            booking(BUY, "2024-01-10", "5", FUND, P),
            paid(Kind.DIVIDEND, "2024-05-02", "1", FUND, elsewhere),
            # nobody holds it, and interest can be from any bank
            paid(Kind.DIVIDEND, "2024-05-03", "1", OTHER, elsewhere),
            paid(Kind.INTEREST, "2024-05-04", "1", at=elsewhere),
        )
        self.assertEqual(found, [("2024-05-02", "P", D(1))])

    def test_interest_that_is_charged_is_no_loss(self):
        charged = paid(Kind.INTEREST_CHARGE, "2024-12-31", "3")
        self.assertEqual(income(booking(BUY, "2024-01-10", "1", FUND, P), charged), [])

    def test_without_an_exchange_rate_the_amount_is_not_known(self):
        dividend = paid(Kind.DIVIDEND, "2024-05-02", "7", FUND, currency="CHF")
        self.assertEqual(income(booking(BUY, "2024-01-10", "1", FUND, P), dividend), [("2024-05-02", "P", None)])


if __name__ == "__main__":
    unittest.main()
