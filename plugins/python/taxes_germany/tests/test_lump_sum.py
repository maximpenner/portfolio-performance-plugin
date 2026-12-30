import unittest
from datetime import date
from decimal import Decimal as D

from support import (
    BUY,
    DELIVERY_IN,
    SELL,
    TRANSFER,
    account,
    booking,
    day,
    document,
    load_document,
    portfolio,
    security,
    without_base_rates,
)

from builders import quotes
from calculate import Currencies
from parse import ExchangeRates
from parse import TransactionKind as Kind

from calculating import calculate
from calculating.lump_sum import Reason, SharesByMonths, rules
from calculating.lump_sum.distributions import calculate_distributions
from calculating.lump_sum.lump_sum import lump_sum_per_share
from calculating.lump_sum.prices import first_price_of_year, last_price_of_year
from parsing import Arrangements

EUR_ONLY = Currencies("EUR", [])
WITH_DOLLARS = Currencies("EUR", [ExchangeRates("EUR", "USD", quotes(("2023-01-02", "1.25")))])


class RulesTest(unittest.TestCase):
    def test_base_rate_of_a_year(self):
        # as the ministry published them, in percent
        published = ("0.87", "0.52", "0.07", "-0.45", "-0.05", "2.55", "2.29", "2.53", "3.20")
        for year, percent in enumerate(published, start=2018):
            self.assertEqual(rules.base_rate(year, {}), D(percent) / 100, year)
        self.assertIsNone(rules.base_rate(2017, {}))
        self.assertIsNone(rules.base_rate(2099, {}))

    def test_a_base_rate_that_is_entered(self):
        entered = {2025: D("0.01"), 2099: D("0.031")}
        self.assertEqual(rules.base_rate(2099, entered), D("0.031"))
        # it is in rules.py by now: that one counts
        self.assertEqual(rules.base_rate(2025, entered), D("0.0253"))

    def test_the_years_whose_base_rate_can_be_entered(self):
        with without_base_rates(2024, 2025):
            self.assertEqual(rules.years_without_base_rate(2025), (2024, 2025))
            self.assertEqual(rules.years_without_base_rate(2024), (2024,))
            self.assertEqual(rules.years_without_base_rate(2023), ())

    def test_a_twelfth_less_for_each_full_month_before_the_purchase(self):
        self.assertEqual(rules.months_counted(day("2024-01-31"), 2024), 12)
        self.assertEqual(rules.months_counted(day("2024-03-01"), 2024), 10)
        self.assertEqual(rules.months_counted(day("2024-12-30"), 2024), 1)
        self.assertEqual(rules.months_counted(day("2023-12-30"), 2024), 12)
        self.assertEqual(rules.share_of_year(10), D(10) / 12)

    def test_received_on_the_first_working_day_of_the_next_year(self):
        self.assertEqual(rules.received_on(2023), date(2024, 1, 2))
        # 2 January 2027 is a Saturday
        self.assertEqual(rules.received_on(2026), date(2027, 1, 4))
        # 2 January 2022 is a Sunday
        self.assertEqual(rules.received_on(2021), date(2022, 1, 3))
        # the day the ministry names for 2020, after a Saturday
        self.assertEqual(rules.received_on(2020), date(2021, 1, 4))

    def test_without_a_bank_that_takes_it_the_tax_is_paid_two_years_later(self):
        # the base rate of 2023, a virtual gain in 2024, and the tax return for 2024 that is made in 2025
        self.assertEqual((rules.received_on(2023).year, rules.return_paid_in(2023)), (2024, 2025))

    def test_a_security_counts_as_an_equity_fund_by_default(self):
        self.assertIs(rules.DEFAULT_FUND_TYPE, rules.FundType.EQUITY)
        self.assertEqual(rules.PARTIAL_EXEMPTIONS[rules.DEFAULT_FUND_TYPE], D("0.30"))

    def test_the_tax_rates(self):
        # 25 % and 5.5 % of it
        self.assertEqual(rules.TAX_RATE, D("0.25") * D("1.055"))
        # section 32d (1) of the Income Tax Act: 25 % is divided by 1 + a quarter of the church tax, which comes on top
        for church, rate in ((D("0.08"), rules.TAX_RATE_CHURCH_8), (D("0.09"), rules.TAX_RATE_CHURCH_9)):
            income_tax = 1 / (4 + church)
            self.assertEqual(rate, round(income_tax * (1 + D("0.055") + church), 6))


class PricesTest(unittest.TestCase):
    def test_first_price_is_the_first_one_in_january(self):
        etf = security(prices=quotes(("2023-12-29", "99"), ("2024-01-02", "100"), ("2024-01-03", "101")))
        self.assertEqual(first_price_of_year(etf, 2024).value, D(100))

    def test_without_a_price_in_january_the_last_one_of_december_counts(self):
        etf = security(prices=quotes(("2023-11-30", "98"), ("2023-12-29", "99"), ("2024-02-01", "101")))
        self.assertEqual(first_price_of_year(etf, 2024).value, D(99))

    def test_no_first_price_if_both_are_missing(self):
        etf = security(prices=quotes(("2023-11-30", "98"), ("2024-02-01", "101")))
        self.assertIsNone(first_price_of_year(etf, 2024))
        self.assertIsNone(first_price_of_year(security(), 2024))

    def test_last_price_is_the_last_one_in_december(self):
        etf = security(prices=quotes(("2024-11-29", "108"), ("2024-12-30", "110"), ("2025-01-02", "111")))
        today = day("2025-06-01")

        self.assertEqual(last_price_of_year(etf, 2024, today).value, D(110))
        self.assertIsNone(last_price_of_year(security(prices=etf.prices[:1]), 2024, today))

    def test_in_the_running_year_the_latest_price_counts(self):
        etf = security(prices=quotes(("2024-12-30", "110"), ("2025-05-30", "120")))
        self.assertEqual(last_price_of_year(etf, 2025, day("2025-06-01")).value, D(120))
        self.assertIsNone(last_price_of_year(security(prices=etf.prices[:1]), 2025, day("2025-06-01")))

    def test_the_price_fetched_last_counts_although_it_is_not_in_the_history(self):
        history = quotes(("2024-12-30", "110"), ("2025-05-30", "120"))
        (newer, older) = quotes(("2025-06-01", "125"), ("2025-05-02", "115"))
        today = day("2025-06-01")

        self.assertEqual(last_price_of_year(security(prices=history, latest=newer), 2025, today), newer)
        self.assertEqual(last_price_of_year(security(prices=history[:1], latest=newer), 2025, today), newer)
        # the history is newer
        self.assertEqual(last_price_of_year(security(prices=history, latest=older), 2025, today), history[1])
        # it is none of a year before
        self.assertEqual(last_price_of_year(security(prices=history, latest=newer), 2024, today), history[0])
        self.assertEqual(first_price_of_year(security(prices=history, latest=newer), 2025), history[0])


class DistributionsTest(unittest.TestCase):
    def setUp(self):
        self.etf = security()

    def test_per_share_before_taxes(self):
        transactions = [
            booking(Kind.DIVIDEND, "2023-06-01", "10", self.etf, amount="7", tax="2.5", fee="0.5"),
            booking(Kind.DIVIDEND, "2023-12-01", "20", self.etf, amount="10"),
            booking(Kind.DIVIDEND, "2024-06-01", "20", self.etf, amount="30"),
        ]
        result = calculate_distributions(transactions, EUR_ONLY)

        self.assertEqual(result.of("S", 2023), D("1.5"))
        self.assertEqual(result.of("S", 2024), D("1.5"))
        self.assertEqual(result.of("S", 2025), D(0))
        self.assertEqual(result.incomplete, frozenset())

    def test_one_payment_on_two_accounts_counts_once(self):
        transactions = [
            booking(Kind.DIVIDEND, "2023-06-01", "10", self.etf, amount="10"),
            booking(Kind.DIVIDEND, "2023-06-01", "30", self.etf, amount="30"),
        ]
        self.assertEqual(calculate_distributions(transactions, EUR_ONLY).of("S", 2023), D(1))

    def test_banks_that_book_one_payment_on_different_days(self):
        def per_share(*bookings):
            transactions = [
                booking(Kind.DIVIDEND, when, "10", self.etf, amount=amount, account=account(bank))
                for when, bank, amount in bookings
            ]
            result = calculate_distributions(transactions, EUR_ONLY)
            return result.of("S", 2023), result.of("S", 2024)

        # ten days are one payment, eleven are two
        self.assertEqual(per_share(("2023-06-01", "A", "10"), ("2023-06-11", "B", "10")), (D(1), D(0)))
        self.assertEqual(per_share(("2023-06-01", "A", "10"), ("2023-06-12", "B", "10")), (D(2), D(0)))
        # it belongs to the year in which the first bank booked it
        self.assertEqual(per_share(("2023-12-29", "A", "10"), ("2024-01-03", "B", "10")), (D(1), D(0)))

        # an account gets a payment once: what A gets a week later is the next one, and so is what B gets after that
        one = ("2023-06-01", "A", "10"), ("2023-06-03", "B", "10")
        next_one = ("2023-06-08", "A", "5"), ("2023-06-10", "B", "5")
        self.assertEqual(per_share(*one, *next_one), (D("1.5"), D(0)))

    def test_other_currencies_are_converted(self):
        transactions = [booking(Kind.DIVIDEND, "2023-06-01", "10", self.etf, amount="25", currency="USD")]

        self.assertEqual(calculate_distributions(transactions, WITH_DOLLARS).of("S", 2023), D(2))

    def test_payments_that_cannot_be_counted_are_named(self):
        transactions = [
            booking(Kind.DIVIDEND, "2023-06-01", "0", self.etf, amount="10"),
            booking(Kind.DIVIDEND, "2024-06-01", "10", self.etf, amount="10", currency="USD"),
        ]
        result = calculate_distributions(transactions, EUR_ONLY)

        self.assertEqual(result.incomplete, frozenset({("S", 2023), ("S", 2024)}))
        self.assertEqual(result.of("S", 2023), D(0))

    def test_only_dividends_of_a_security_count(self):
        transactions = [
            booking(Kind.DIVIDEND, "2023-06-01", "10", None, amount="10"),
            booking(Kind.INTEREST, "2023-06-01", "10", self.etf, amount="10"),
        ]
        self.assertEqual(calculate_distributions(transactions, EUR_ONLY).per_share, {})


class LumpSumPerShareTest(unittest.TestCase):
    RATE = D("0.0255")

    def test_base_income_if_the_gain_is_higher(self):
        result = lump_sum_per_share(D(100), D(110), D(0), self.RATE)

        self.assertEqual(result.base_income, D("1.785"))
        self.assertEqual(result.gain, D(10))
        self.assertEqual(result.lump_sum, D("1.785"))
        self.assertIs(result.reason, Reason.NONE)

    def test_at_most_the_gain(self):
        result = lump_sum_per_share(D(100), D(101), D(0), self.RATE)
        self.assertEqual(result.lump_sum, D(1))

    def test_distributions_are_part_of_the_gain_and_are_taken_off(self):
        # gain 0.5 + 0.5 = 1, below the base income of 1.785
        self.assertEqual(lump_sum_per_share(D(100), D("100.5"), D("0.5"), self.RATE).lump_sum, D("0.5"))
        # base income 1.785 below the gain
        self.assertEqual(lump_sum_per_share(D(100), D(110), D("0.5"), self.RATE).lump_sum, D("1.285"))

    def test_nothing_if_the_distributions_are_higher(self):
        # or as high as the base income
        for distributions in (D(2), D("1.785")):
            result = lump_sum_per_share(D(100), D(110), distributions, self.RATE)
            self.assertEqual(result.lump_sum, D(0))
            self.assertIs(result.reason, Reason.COVERED_BY_DISTRIBUTIONS)

    def test_nothing_without_a_gain(self):
        for last_price in (D(98), D(99)):
            result = lump_sum_per_share(D(100), last_price, D(1), self.RATE)
            self.assertEqual(result.lump_sum, D(0))
            self.assertIs(result.reason, Reason.NO_GAIN)

    def test_nothing_if_the_base_rate_is_not_above_zero(self):
        for rate in (D("-0.0045"), D(0)):
            result = lump_sum_per_share(None, None, D(0), rate)
            self.assertEqual(result.lump_sum, D(0))
            self.assertIs(result.reason, Reason.NEGATIVE_BASE_RATE)

    def test_unknown_without_base_rate_or_prices(self):
        self.assertIs(lump_sum_per_share(D(100), D(110), D(0), None).reason, Reason.NO_BASE_RATE)
        self.assertIs(lump_sum_per_share(None, D(110), D(0), self.RATE).reason, Reason.NO_FIRST_PRICE)

        no_last = lump_sum_per_share(D(100), None, D(0), self.RATE)
        self.assertIs(no_last.reason, Reason.NO_LAST_PRICE)
        self.assertIsNone(no_last.lump_sum)
        self.assertEqual(no_last.base_income, D("1.785"))


class PublishedExamplesTest(unittest.TestCase):
    """What others calculated. docs/vorabpauschale.md names the sources."""

    def lump_sum(self, first_price, last_price, distributions="0", rate="0.0255"):
        return lump_sum_per_share(D(first_price), D(last_price), D(distributions), D(rate)).lump_sum

    def test_the_letter_of_the_ministry(self):
        # no. 18.3
        whole_year = self.lump_sum("100", "100.50", "0.10", rate="0.01")
        self.assertEqual(whole_year, D("0.50"))
        # no. 18.11: bought on 10 July
        july = rules.share_of_year(rules.months_counted(day("2024-07-10"), 2024))
        self.assertEqual(whole_year * july, D("0.25"))

    def test_the_guide_of_a_fund_company(self):
        for last_price, distributions, expected in (
            ("103", "0", "1.785"),
            ("100.01", "0", "0.01"),
            ("100.50", "2", "0"),
            ("102", "1", "0.785"),
        ):
            self.assertEqual(self.lump_sum("100", last_price, distributions), D(expected), last_price)

        # bought on 5 March: 1.4875, where the guide writes 1.487
        march = rules.share_of_year(rules.months_counted(day("2023-03-05"), 2023))
        self.assertAlmostEqual(self.lump_sum("100", "108") * march, D("1.4875"), places=20)

    def test_a_bill_of_a_fund_company(self):
        lump_sum = round(self.lump_sum("372.67", "500") * D("225.265"), 2)
        self.assertEqual(lump_sum, D("1498.50"))
        taxable = lump_sum * (1 - rules.PARTIAL_EXEMPTIONS[rules.FundType.EQUITY])
        self.assertEqual(taxable, D("1048.95"))
        # 262.24 and the solidarity surcharge of 14.42
        self.assertEqual(round(taxable * rules.TAX_RATE, 2), D("276.66"))

    def test_the_leaflets_of_two_other_companies(self):
        # 1.79 - 0.20 = 1.59 there, with the base income rounded first
        self.assertEqual(self.lump_sum("100", "102", "0.20"), D("1.585"))
        # at most the gain
        self.assertEqual(self.lump_sum("100", "100.50"), D("0.50"))


class SampleTest(unittest.TestCase):
    """10 shares bought in January 2023 and sold in 2024, 1.5 shares delivered in August 2024."""

    def setUp(self):
        self.lump_sum = calculate(load_document()).lump_sum

    def test_one_row_per_year_securities_account_and_security(self):
        self.assertEqual([row.id for row in self.lump_sum.rows], ["2023/P1/S1", "2024/P1/S1"])

    def test_year_with_a_distribution_above_the_base_income(self):
        row = self.lump_sum.rows[0]

        self.assertEqual(row.shares, D(10))
        self.assertEqual(row.per_share.first_price, D(50))
        self.assertEqual(row.per_share.last_price, D(58))
        # 7.50 arrived and 2.50 of taxes were withheld, for 10 shares
        self.assertEqual(row.per_share.distributions, D(1))
        self.assertEqual(row.per_share.base_income, D("0.8925"))
        self.assertEqual(row.lump_sum, D(0))
        self.assertIs(row.per_share.reason, Reason.COVERED_BY_DISTRIBUTIONS)
        self.assertEqual((row.is_preliminary, row.has_incomplete_distributions), (False, False))

    def test_year_of_the_purchase_counts_by_twelfths(self):
        row = self.lump_sum.rows[1]

        self.assertEqual(row.shares, D("1.5"))
        self.assertEqual(row.per_share.lump_sum, D("58.5") * D("0.7") * D("0.0229"))
        # delivered in August: 5 of 12 months
        self.assertAlmostEqual(row.lump_sum, D("58.5") * D("0.7") * D("0.0229") * D("1.5") * 5 / 12, places=20)
        self.assertEqual(row.by_months, (SharesByMonths(shares=D("1.5"), months=5),))
        self.assertTrue(row.is_reduced)
        # the sample was made on 31 December 2024
        self.assertTrue(row.is_preliminary)

    def test_a_year_knows_what_is_fixed_for_it(self):
        first, second = self.lump_sum.years

        self.assertEqual((first.year, first.base_rate, first.received_on), (2023, D("0.0255"), date(2024, 1, 2)))
        self.assertEqual((second.year, second.received_on), (2024, date(2025, 1, 2)))
        self.assertEqual((first.return_paid_in, second.return_paid_in), (2025, 2026))
        self.assertEqual((first.is_preliminary, second.is_preliminary), (False, True))


class RowsTest(unittest.TestCase):
    ETF = security(
        prices=quotes(("2023-01-02", "100"), ("2023-12-29", "120"), ("2024-01-02", "120"), ("2024-12-30", "140"))
    )
    P = portfolio("P")
    Q = portfolio("Q")

    def rows(self, transactions, today="2025-06-01", **others):
        return {row.id: row for row in calculate(document(transactions, today, **others)).lump_sum.rows}

    def test_every_tranche_counts_by_how_long_it_was_held_in_the_year(self):
        rows = self.rows(
            [
                booking(BUY, "2020-05-04", "10", self.ETF, self.P),
                booking(BUY, "2022-03-01", "5", self.ETF, self.P),
                booking(BUY, "2023-04-03", "4", self.ETF, self.P),
                # all shares of 2020 and two of 2022
                booking(SELL, "2023-09-01", "12", self.ETF, self.P),
                booking(BUY, "2023-11-02", "6", self.ETF, self.P),
            ]
        )

        # held at the start and the end of the year, however old; bought in April; bought in November
        self.assertEqual(
            rows["2023/P/S"].by_months,
            (SharesByMonths(D(3), 12), SharesByMonths(D(4), 9), SharesByMonths(D(6), 2)),
        )
        # per share 100 x 70 % x 2.55 % = 1.785, for 3 + 3 + 1 shares held for a whole year
        self.assertEqual((rows["2023/P/S"].shares, rows["2023/P/S"].counted_shares), (D(13), D(7)))
        self.assertTrue(rows["2023/P/S"].is_reduced)
        self.assertAlmostEqual(rows["2023/P/S"].lump_sum, D("12.495"), places=10)

        # a year later all of them were held from start to end: 120 x 70 % x 2.29 % x 13
        self.assertEqual(rows["2024/P/S"].by_months, (SharesByMonths(D(13), 12),))
        self.assertFalse(rows["2024/P/S"].is_reduced)
        self.assertAlmostEqual(rows["2024/P/S"].lump_sum, D("25.0068"), places=10)

    def test_the_securities_account_that_held_the_shares_at_the_end_of_the_year(self):
        results = calculate(
            document(
                [
                    booking(BUY, "2022-03-01", "10", self.ETF, self.P),
                    booking(TRANSFER, "2024-06-01", "10", self.ETF, self.P, to=self.Q),
                ],
                "2025-06-01",
            )
        )
        years = results.lump_sum.years

        self.assertEqual([year.year for year in years], [2022, 2023, 2024, 2025])
        self.assertEqual(
            [[p.portfolio.uuid for p in year.portfolios] for year in years], [["P"], ["P"], ["Q"], ["Q"]]
        )
        (row,) = years[2].portfolios[0].rows
        self.assertEqual(row.id, "2024/Q/S")
        # moved, not bought: the whole year counts
        self.assertEqual(row.by_months, (SharesByMonths(D(10), 12),))

    def test_nothing_for_what_was_sold_during_the_year(self):
        rows = self.rows(
            [
                booking(DELIVERY_IN, "2023-02-01", "10", self.ETF, self.P),
                booking(SELL, "2024-06-01", "10", self.ETF, self.P),
            ]
        )
        self.assertEqual(list(rows), ["2023/P/S"])

    def test_a_fund_that_was_moved_in_part_has_a_row_in_both_accounts(self):
        rows = self.rows(
            [
                booking(BUY, "2022-03-01", "10", self.ETF, self.P),
                booking(TRANSFER, "2023-06-01", "4", self.ETF, self.P, to=self.Q),
            ],
            today="2023-12-30",
        )
        self.assertEqual(
            {name: row.shares for name, row in rows.items()}, {"2022/P/S": D(10), "2023/P/S": D(6), "2023/Q/S": D(4)}
        )

    def test_the_vorabpauschale_exists_since_2018(self):
        rows = self.rows([booking(BUY, "2015-03-01", "10", self.ETF, self.P)], today="2019-06-01")
        self.assertEqual(list(rows), ["2018/P/S", "2019/P/S"])

    def test_a_year_whose_base_rate_is_entered(self):
        file = document([booking(BUY, "2022-03-01", "10", self.ETF, self.P)], "2025-06-01")

        def second(**entered):
            with without_base_rates(2024):
                results = calculate(file, Arrangements(**entered))
            row = results.lump_sum.years[2].portfolios[0].rows[0]
            return results.base_rates[2024], results.lump_sum.years[2].base_rate, row.lump_sum, row.per_share.reason

        self.assertEqual(second(), (None, None, None, Reason.NO_BASE_RATE))
        # 120 x 70 % x 3 % x 10
        self.assertEqual(second(base_rates={2024: D("0.03")}), (D("0.03"), D("0.03"), D("25.2"), Reason.NONE))
        self.assertEqual(second(base_rates={2024: D(-1)}), (D(-1), D(-1), D(0), Reason.NEGATIVE_BASE_RATE))

    def test_the_base_rates_of_every_year_since_2018(self):
        # also of those before the first purchase
        results = calculate(document([booking(BUY, "2024-03-01", "10", self.ETF, self.P)], "2025-06-01"))
        self.assertEqual(list(results.base_rates), list(range(2018, 2026)))
        self.assertEqual((results.base_rates[2018], results.base_rates[2025]), (D("0.0087"), D("0.0253")))

    def test_prices_and_distributions_in_the_currency_of_the_file(self):
        etf = security(currency="USD", prices=self.ETF.prices)
        rates = (ExchangeRates("EUR", "USD", quotes(("2023-01-02", "1.25"), ("2023-12-29", "1.20"))),)
        transactions = [
            booking(BUY, "2022-03-01", "10", etf, self.P),
            booking(Kind.DIVIDEND, "2023-05-02", "10", etf, amount="5", currency="USD"),
        ]

        per_share = self.rows(transactions, exchange_rates=rates)["2023/P/S"].per_share
        self.assertEqual((per_share.first_price, per_share.last_price), (D(80), D(100)))
        # 80 x 70 % x 2.55 % = 1.428, less a distribution of 0.50 USD
        self.assertEqual((per_share.distributions, per_share.lump_sum), (D("0.4"), D("1.028")))

        # without a rate neither is known
        row = self.rows(transactions)["2023/P/S"]
        self.assertIs(row.per_share.reason, Reason.NO_FIRST_PRICE)
        self.assertIsNone(row.lump_sum)
        self.assertTrue(row.has_incomplete_distributions)


if __name__ == "__main__":
    unittest.main()
