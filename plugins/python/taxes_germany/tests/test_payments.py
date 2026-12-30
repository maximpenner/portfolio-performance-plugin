import unittest
from decimal import Decimal as D

from support import BUY, TRANSFER, account, booking, document, portfolio, security

from builders import quotes
from calculate import Currencies
from parse import ExchangeRates
from parse import TransactionKind as Kind

from calculating import calculate
from calculating.payments import Obstacle, assign, payments_of

ETF = security(
    prices=quotes(("2023-01-02", "100"), ("2023-12-29", "110"), ("2024-01-02", "110"), ("2024-12-30", "130"))
)
CASH = account("A")
OTHER_CASH = account("B")
P = portfolio("P", CASH)
Q = portfolio("Q", OTHER_CASH)
# uses the same cash account as P
R = portfolio("R", CASH)


def tax(when: str = "2025-01-17", note=None, kind=Kind.TAX, at=CASH, of=ETF, source=None, **others):
    return booking(kind, when, None, of, amount="20", account=at, note=note, source=source, uuid="tax", **others)


def lump_sum_of(*bookings, today="2025-06-01"):
    return calculate(document(bookings, today)).lump_sum


class AssignmentTest(unittest.TestCase):
    """What a tax transaction says itself about the Vorabpauschale it was paid for."""

    HELD = lump_sum_of(booking(BUY, "2022-03-01", "10", ETF, P, amount="1000"))

    def rows(self, transaction, lump_sum=None):
        found = assign(transaction, lump_sum or self.HELD)
        return [row.id for row in found.rows]

    def test_named_by_its_note(self):
        found = assign(tax(note="Vorabpauschale 2024"), self.HELD)

        self.assertEqual((found.is_named, found.year, found.is_in_time, found.obstacle), (True, 2024, True, None))
        self.assertEqual([row.id for row in found.rows], ["2024/P/S"])

    def test_as_the_banks_write_it(self):
        # what the importers of Portfolio Performance put into the note, with made-up numbers
        for note in (
            "Vorabpauschale | Ref. no.: 12AB3456CD",
            "Vorabpauschale 12,34 EUR",
            "Vorabpauschale 2018,40 EUR",
            "Vorabpauschale 1.234,56 EUR",
            "Vorabpauschale for ISIN LU0000000001",
            "Ref. no.: 20231231 | Vorabpauschale as of 31.12.2024",
            "VORABPAUSCH. 2024",
            "Tax on Vorabpauschale (2024)",
        ):
            with self.subTest(note):
                found = assign(tax(note=note), self.HELD)
                self.assertEqual((found.is_named, [row.id for row in found.rows]), (True, ["2024/P/S"]))

    def test_the_year_that_is_written_counts(self):
        # booked late, or for a year long ago
        self.assertEqual(self.rows(tax(note="Vorabpauschale 2023")), ["2023/P/S"])
        self.assertEqual(self.rows(tax("2024-02-01", "Vorabpauschale as of 31.12.2022")), ["2022/P/S"])
        self.assertEqual(self.rows(tax(note="1.1.2022: Vorabpauschale 2024")), ["2024/P/S"])
        self.assertEqual(self.rows(tax(note="2023 Vorabpauschale")), ["2023/P/S"])
        # the first one there was
        self.assertEqual(assign(tax("2020-02-01", "Vorabpauschale 2018"), self.HELD).year, 2018)

    def test_a_year_that_cannot_be_meant_does_not_count(self):
        # taxed in the year after it at the earliest: the day of the booking
        self.assertEqual(self.rows(tax(note="Vorabpauschale of 17.01.2025")), ["2024/P/S"])
        # there was none
        self.assertEqual(self.rows(tax(note="Vorabpauschale 2015")), ["2024/P/S"])

    def test_named_by_the_file_it_was_imported_from(self):
        found = assign(tax(note="No. 1", source="Vorabpauschale_2023_Example_Bank.pdf"), self.HELD)
        self.assertEqual((found.is_named, [row.id for row in found.rows]), (True, ["2023/P/S"]))

    def test_without_the_word_it_is_a_guess(self):
        for note in (None, "Statement no. 7788", "No.: 1 | Period: 01.01.2023 - 31.12.2023"):
            found = assign(tax(note=note), self.HELD)
            self.assertEqual((found.is_named, found.year), (False, 2024), note)

        in_time = {when: assign(tax(when), self.HELD).is_in_time for when in ("2025-01-02", "2025-04-30", "2025-05-01")}
        self.assertEqual(in_time, {"2025-01-02": True, "2025-04-30": True, "2025-05-01": False})

    def test_for_a_bank_abroad_it_is_a_year_earlier(self):
        """The tax return for the year of the virtual gain is paid in the next one."""
        found = assign(tax("2025-08-14", "Vorabpauschale"), self.HELD, is_abroad=True)
        self.assertEqual((found.year, [row.id for row in found.rows], found.is_in_time), (2023, ["2023/P/S"], False))

        # a year that is written counts, whatever the bank
        written = tax("2025-08-14", "Vorabpauschale 2024")
        self.assertEqual(assign(written, self.HELD, is_abroad=True), assign(written, self.HELD))

    def test_a_refund_too_but_nothing_else(self):
        self.assertEqual(self.rows(tax(note="Vorabpauschale", kind=Kind.TAX_REFUND)), ["2024/P/S"])
        for kind in (Kind.REMOVAL, Kind.DEPOSIT, Kind.FEE, Kind.DIVIDEND):
            self.assertIsNone(assign(tax(note="Vorabpauschale", kind=kind), self.HELD), kind)

    def test_the_securities_account_whose_cash_account_was_booked(self):
        held = lump_sum_of(
            booking(BUY, "2022-03-01", "10", ETF, P), booking(BUY, "2022-03-01", "5", ETF, Q)
        )
        self.assertEqual(self.rows(tax(note="Vorabpauschale", at=CASH), held), ["2024/P/S"])
        self.assertEqual(self.rows(tax(note="Vorabpauschale", at=OTHER_CASH), held), ["2024/Q/S"])

        # booked in a third one
        found = assign(tax(note="Vorabpauschale", at=account("C")), held)
        self.assertEqual((found.rows, found.obstacle), ((), Obstacle.SEVERAL_ACCOUNTS))

    def test_the_only_securities_account_whatever_was_booked(self):
        self.assertEqual(self.rows(tax(note="Vorabpauschale", at=account("C"))), ["2024/P/S"])
        self.assertEqual(self.rows(tax(note="Vorabpauschale", at=None)), ["2024/P/S"])

    def test_two_securities_accounts_with_one_cash_account(self):
        held = lump_sum_of(
            booking(BUY, "2022-03-01", "10", ETF, P), booking(BUY, "2022-03-01", "5", ETF, R)
        )
        self.assertEqual(self.rows(tax(note="Vorabpauschale"), held), ["2024/P/S", "2024/R/S"])

    def test_where_the_shares_were_at_the_end_of_the_year(self):
        # moved in 2024: the tax for 2023 was taken by the first bank, the one for 2024 by the second
        held = lump_sum_of(
            booking(BUY, "2022-03-01", "10", ETF, P), booking(TRANSFER, "2024-06-01", "10", ETF, P, to=Q)
        )
        self.assertEqual(self.rows(tax("2024-01-15", "Vorabpauschale", at=CASH), held), ["2023/P/S"])
        self.assertEqual(self.rows(tax("2025-01-15", "Vorabpauschale", at=OTHER_CASH), held), ["2024/Q/S"])

    def test_why_it_is_not_known(self):
        found = assign(tax(note="Vorabpauschale 2023", of=None), self.HELD)
        self.assertEqual((found.is_named, found.year, found.obstacle), (True, 2023, Obstacle.NO_SECURITY))
        # any other tax, for example income tax
        self.assertIsNone(assign(tax(note="Income tax 2023", of=None), self.HELD))

        found = assign(tax(note="Vorabpauschale", of=security("T")), self.HELD)
        self.assertEqual((found.rows, found.obstacle), ((), Obstacle.NOT_HELD))
        self.assertIs(assign(tax("2021-01-10", "Vorabpauschale"), self.HELD).obstacle, Obstacle.NOT_HELD)


class PaymentsTest(unittest.TestCase):
    PURCHASE = booking(BUY, "2022-03-01", "10", ETF, P, uuid="3f9a2c71-bbbb")

    def payments(self, *bookings, currencies=Currencies("EUR", [])):
        return payments_of(bookings, lump_sum_of(self.PURCHASE), currencies)

    def test_taxes_and_refunds_and_what_can_have_been_a_tax_return(self):
        kinds = (Kind.TAX, Kind.TAX_REFUND, Kind.REMOVAL, Kind.DEPOSIT)
        payments = self.payments(*(booking(kind, "2025-01-02", None, amount="20", uuid=kind.value) for kind in Kind))

        # what comes back counts below zero
        self.assertEqual(
            {payment.transaction.kind: (payment.amount, payment.is_tax) for payment in payments},
            dict(zip(kinds, ((D(20), True), (D(-20), True), (D(20), False), (D(-20), False)))),
        )

    def test_the_reference_is_told_apart_from_all_transactions_of_the_file(self):
        paid = booking(Kind.TAX, "2025-01-02", None, ETF, uuid="3f9a2c71-aaaa")

        self.assertEqual([payment.reference for payment in self.payments(paid)], ["ppta-3f9a2c71"])
        self.assertEqual([payment.reference for payment in self.payments(self.PURCHASE, paid)], ["ppta-3f9a2c71a"])

    def test_in_the_currency_of_the_file(self):
        paid = booking(Kind.TAX, "2025-01-02", None, ETF, amount="20", currency="USD", fee="2", tax="3")
        dollars = Currencies("EUR", [ExchangeRates("EUR", "USD", quotes(("2025-01-01", "1.25")))])

        (payment,) = self.payments(paid, currencies=dollars)
        self.assertEqual((payment.amount, payment.fees, payment.taxes), (D(16), D(2), D(3)))
        self.assertIsNone(self.payments(paid)[0].amount)

    def test_with_what_the_transaction_says_itself(self):
        named, income_tax = self.payments(tax(note="Vorabpauschale"), tax(note="Income tax", of=None))

        self.assertEqual([row.id for row in named.assignment.rows], ["2024/P/S"])
        self.assertIsNone(income_tax.assignment)


if __name__ == "__main__":
    unittest.main()
