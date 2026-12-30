import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from support import load_document

from builders import EURO, booking, dollars, security

from parse import Money, TransactionKind, Unit, UnitKind

from calculating import calculate

Kind = TransactionKind
FEE = (Unit(UnitKind.FEE, Money(D(5), "EUR")),)


def results_of(transactions, securities=(), rates=()):
    document = replace(
        load_document(),
        transactions=tuple(transactions),
        securities=tuple(securities),
        exchange_rates=tuple(rates),
    )
    return calculate(document)


class AssetsTest(unittest.TestCase):
    # ten days: the 1st to the 10th of January 2024
    DEPOSITS = (booking(Kind.DEPOSIT, "2024-01-01", "1", EURO), booking(Kind.DEPOSIT, "2024-01-10", "1", EURO))

    def assets(self, *securities, rates=()):
        return results_of(self.DEPOSITS, securities, rates)

    def test_only_from_the_first_to_the_last_price(self):
        (asset,) = self.assets(security(("2024-01-03", "10"), ("2024-01-05", "12"))).assets

        self.assertEqual((asset.start, asset.prices), (2, (D(10), D(10), D(12))))
        self.assertEqual((asset.first_price, asset.last_price), (date(2024, 1, 3), date(2024, 1, 5)))

    def test_prices_before_and_after_the_chart(self):
        (asset,) = self.assets(security(("2023-06-01", "10"), ("2024-01-09", "12"), ("2024-02-01", "15"))).assets

        self.assertEqual((asset.start, asset.prices), (0, (D(10),) * 8 + (D(12),) * 2))

    def test_the_price_fetched_last_is_one_as_well(self):
        (asset,) = self.assets(security(("2024-01-01", "10"), latest=("2024-01-02", "12"))).assets

        self.assertEqual((asset.start, asset.prices), (0, (D(10), D(12))))

    def test_in_the_currency_of_the_file(self):
        rates = dollars(("2024-01-01", "1.25"), ("2024-01-02", "1.6"))
        fund = security(("2024-01-01", "10"), ("2024-01-02", "10"), currency="USD")
        (asset,) = self.assets(fund, rates=rates).assets

        self.assertEqual(asset.prices, (D(8), D("6.25")))

        # one that has its first price later gets the rate of that day as well
        (asset,) = self.assets(security(("2024-01-02", "10"), currency="USD"), rates=rates).assets
        self.assertEqual((asset.start, asset.prices), (1, (D("6.25"),)))

    def test_what_has_no_price_in_the_time_of_the_chart_cannot_be_chosen(self):
        results = self.assets(
            security(name="b never"),
            security(("2023-12-31", "10"), name="A before"),
            security(("2024-01-11", "10"), name="C after"),
            security(("2024-01-05", "0"), name="D zero"),
            security(("2024-01-05", "10"), name="E no currency", currency=None),
            security(("2024-01-10", "10"), name="z last day"),
            security(("2024-01-01", "10"), name="Y first day"),
        )

        self.assertEqual(results.without_price, ("A before", "b never", "C after", "D zero", "E no currency"))
        self.assertEqual(
            [(asset.name, asset.start, len(asset.prices)) for asset in results.assets],
            [("Y first day", 0, 1), ("z last day", 9, 1)],
        )


class CalculateTest(unittest.TestCase):
    def test_sample_document(self):
        results = calculate(load_document())

        self.assertEqual(results.currency, "EUR")
        self.assertEqual((results.days[0], results.days[-1]), (date(2023, 1, 2), date(2024, 8, 1)))
        self.assertEqual(len(results.net_worth.values), len(results.days))
        self.assertEqual([asset.name for asset in results.assets], ["Example <AG>"])

        by_day = dict(zip(results.days, results.net_worth.values))
        # 1000 - 505 in cash and 10 shares at 50
        self.assertEqual(by_day[date(2023, 1, 10)], D("995.00"))
        # 993 EUR and 108 USD at 1.08 in cash, 1.5 shares at 58.50
        self.assertEqual(by_day[date(2024, 8, 1)], D("993.00") + D("100.00") + D("87.75"))

    def test_the_example_of_the_document(self):
        fund = security(("2024-01-02", "50"), ("2024-01-03", "52"))
        gold = security(("2024-01-02", "2000"), ("2024-01-03", "2040"), name="Gold", currency="USD")
        results = results_of(
            [
                booking(Kind.DEPOSIT, "2024-01-01", "1000", EURO),
                booking(Kind.PURCHASE, "2024-01-02", "505", EURO, "10", fund, units=FEE),
                booking(Kind.DEPOSIT, "2024-01-03", "5", EURO),
            ],
            [fund, gold],
            dollars(("2024-01-01", "1.25")),
        )

        self.assertEqual(results.net_worth.values, (D("1000.00"), D("995.00"), D("1020.00")))
        self.assertEqual((results.assets[1].start, results.assets[1].prices), (1, (D(1600), D(1632))))

    def test_a_file_without_transactions(self):
        results = results_of([], [security(("2024-01-01", "10"))])

        self.assertEqual((results.days, results.net_worth.values, results.assets), ((), (), ()))


if __name__ == "__main__":
    unittest.main()
