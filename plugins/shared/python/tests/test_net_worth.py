import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import support  # noqa: F401 - sets the import path

from builders import DEPOT, DOLLAR, EURO, booking, dollars, security

from calculate import Currencies, DailyRates, NetWorth, calculate_net_worth, days_of, latest_on
from calculate.days import MOST_DAYS, sums_on
from parse import Money, TransactionKind, Unit, UnitKind

Kind = TransactionKind


def result_of(transactions, rates=()) -> NetWorth:
    days, _ = days_of(transactions)
    currencies = Currencies("EUR", rates)
    return calculate_net_worth(transactions, days, currencies, DailyRates(currencies, days))


def net_worth_of(transactions, rates=()):
    """The net worth of each day as text."""
    return [str(value) for value in result_of(transactions, rates).values]


def costs(fee: str, tax: str, currency: str = "EUR"):
    return (Unit(UnitKind.FEE, Money(D(fee), currency)), Unit(UnitKind.TAX, Money(D(tax), currency)))


class DaysTest(unittest.TestCase):
    def test_every_day_from_the_first_to_the_last_transaction(self):
        days, left_out_since = days_of(
            [booking(Kind.DEPOSIT, "2024-03-01T18:00:00", "1", EURO), booking(Kind.DEPOSIT, "2024-02-28", "1", EURO)]
        )

        self.assertEqual(days, (date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1)))
        self.assertIsNone(left_out_since)

    def test_no_transaction_no_day(self):
        self.assertEqual(days_of([]), ((), None))

    def test_a_mistyped_year_does_not_make_a_chart_of_centuries(self):
        days, left_out_since = days_of(
            [booking(Kind.DEPOSIT, "0024-03-01", "1", EURO), booking(Kind.DEPOSIT, "2024-03-01", "1", EURO)]
        )

        self.assertEqual((len(days), days[-1]), (MOST_DAYS, date(2024, 3, 1)))
        self.assertEqual(left_out_since, date(24, 3, 1))

    def test_a_day_without_a_value_has_the_one_before(self):
        days = [date(2024, 1, day) for day in range(1, 6)]
        values = [(date(2024, 1, 2), D(5)), (date(2024, 1, 4), D(7)), (date(2024, 1, 4), D(8))]

        self.assertEqual(latest_on(values, days), [None, D(5), D(5), D(8), D(8)])

    def test_changes_before_the_first_day_count_from_the_start(self):
        days = [date(2024, 1, 2), date(2024, 1, 3)]

        self.assertEqual(sums_on([(date(2024, 1, 3), D(-1)), (date(2023, 5, 1), D(4))], days), [D(4), D(3)])
        self.assertEqual(sums_on([(date(2024, 1, 3), D(2))], days), [D(0), D(2)])


class CashTest(unittest.TestCase):
    def test_what_comes_in_and_what_goes_out(self):
        for kind in (Kind.DEPOSIT, Kind.INTEREST, Kind.DIVIDEND, Kind.FEE_REFUND, Kind.TAX_REFUND):
            self.assertEqual(net_worth_of([booking(kind, "2024-01-01", "5", EURO)]), ["5.00"], kind)

        for kind in (Kind.REMOVAL, Kind.INTEREST_CHARGE, Kind.FEE, Kind.TAX):
            self.assertEqual(net_worth_of([booking(kind, "2024-01-01", "5", EURO)]), ["-5.00"], kind)

    def test_a_transfer_between_two_currencies(self):
        # 100 EUR become 120 USD, while one EUR costs 1.25 USD
        transactions = [
            booking(Kind.DEPOSIT, "2024-01-01", "300", EURO),
            booking(
                Kind.CASH_TRANSFER, "2024-01-02", "100", EURO, target_account=DOLLAR, target_amount=Money(D(120), "USD")
            ),
        ]

        self.assertEqual(net_worth_of(transactions, dollars(("2024-01-01", "1.25"))), ["300.00", "296.00"])

    def test_a_transfer_within_a_currency_changes_nothing(self):
        other = replace(EURO, uuid="C", name="Savings")
        transactions = [
            booking(Kind.DEPOSIT, "2024-01-01", "300", EURO),
            booking(Kind.CASH_TRANSFER, "2024-01-02", "100", EURO, target_account=other),
        ]

        self.assertEqual(net_worth_of(transactions), ["300.00", "300.00"])

    def test_with_the_exchange_rate_of_each_day(self):
        transactions = [
            booking(Kind.DEPOSIT, "2024-01-01", "100", DOLLAR),
            booking(Kind.DEPOSIT, "2024-01-03", "100", DOLLAR),
        ]

        # the 1st is before the first rate, which counts for it as well
        rates = dollars(("2024-01-02", "1.25"), ("2024-01-03", "1.6"))
        self.assertEqual(net_worth_of(transactions, rates), ["80.00", "80.00", "125.00"])

    def test_without_an_exchange_rate_it_is_named_and_not_counted(self):
        fund = security(("2024-01-01", "10"), name="Dollar Fund", currency="USD")
        result = result_of(
            [
                booking(Kind.DEPOSIT, "2024-01-01", "100", DOLLAR),
                booking(Kind.DEPOSIT, "2024-01-01", "7", EURO),
                booking(Kind.INBOUND_DELIVERY, "2024-01-01", "10", shares="1", of=fund),
            ]
        )

        self.assertEqual(result.values, (D("7.00"),))
        self.assertEqual(result.not_counted, ("Cash USD", "Dollar Fund"))


class SecuritiesTest(unittest.TestCase):
    def test_shares_at_the_price_of_each_day(self):
        fund = security(("2024-01-02", "11"), ("2024-01-04", "20"))
        transactions = [
            booking(Kind.DEPOSIT, "2024-01-01", "100", EURO),
            # 2 shares for 22, 1 of the fee
            booking(Kind.PURCHASE, "2024-01-02", "23", EURO, "2", fund, units=costs("1", "0")),
            booking(Kind.SALE, "2024-01-05", "20", EURO, "1", fund),
        ]

        self.assertEqual(net_worth_of(transactions), ["100.00", "99.00", "99.00", "117.00", "117.00"])

    def test_before_the_first_price_that_one_counts(self):
        fund = security(("2024-01-03", "10"))
        transactions = [
            booking(Kind.INBOUND_DELIVERY, "2024-01-01", "8", shares="1", of=fund),
            booking(Kind.DEPOSIT, "2024-01-03", "1", EURO),
        ]

        self.assertEqual(net_worth_of(transactions), ["10.00", "10.00", "11.00"])

    def test_the_price_fetched_last_counts_from_its_day_on(self):
        fund = security(("2024-01-01", "10"), latest=("2024-01-02", "12"))
        older = security(("2024-01-02", "10"), latest=("2024-01-01", "12"))
        only = security(latest=("2024-01-02", "12"))

        for of, expected in ((fund, ["10.00", "12.00"]), (older, ["10.00", "10.00"]), (only, ["12.00", "12.00"])):
            transactions = [
                booking(Kind.INBOUND_DELIVERY, "2024-01-01", "9", shares="1", of=of),
                booking(Kind.DEPOSIT, "2024-01-02", "0", EURO),
            ]
            self.assertEqual(net_worth_of(transactions), expected)

    def test_without_a_price_what_was_paid_for_a_share_counts(self):
        # 100 and 99 without costs, for 10 and 9 shares; 60 for 5 shares of the 14 that were left
        loan = security(name="Loan")
        transactions = [
            booking(Kind.INBOUND_DELIVERY, "2024-01-01", "103", shares="10", of=loan, units=costs("1", "2")),
            booking(Kind.INBOUND_DELIVERY, "2024-01-02", "99", shares="9", of=loan),
            booking(Kind.OUTBOUND_DELIVERY, "2024-01-03", "57", shares="5", of=loan, units=costs("1", "2")),
        ]

        self.assertEqual(net_worth_of(transactions), ["100.00", "209.00", "168.00"])

    def test_what_was_paid_in_another_currency(self):
        # 100 USD for 10 shares are 8 EUR for a share
        loan = security(name="Loan")
        delivery = booking(Kind.INBOUND_DELIVERY, "2024-01-01", "100", shares="10", of=loan, currency="USD")

        self.assertEqual(net_worth_of([delivery], dollars(("2024-01-01", "1.25"))), ["80.00"])
        self.assertEqual(net_worth_of([delivery]), ["0.00"])

    def test_a_transfer_between_securities_accounts_changes_nothing(self):
        fund = security(("2024-01-01", "10"))
        transactions = [
            booking(Kind.INBOUND_DELIVERY, "2024-01-01", "40", shares="4", of=fund),
            booking(
                Kind.SECURITY_TRANSFER, "2024-01-02", "30", shares="3", of=fund,
                target_portfolio=replace(DEPOT, uuid="Q"),
            ),
        ]

        self.assertEqual(net_worth_of(transactions), ["40.00", "40.00"])


if __name__ == "__main__":
    unittest.main()
