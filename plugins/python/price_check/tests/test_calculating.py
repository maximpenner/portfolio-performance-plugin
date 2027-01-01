import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from support import buy, document_with, example_of_the_document, load_document, priced, sell, transfer

from calculating import LONG_GAP_DAYS, MOST_GAPS, Gap, Missing, calculate
from calculating.holdings import Holding, Period, holdings_of

TODAY = date(2024, 12, 31)
TOMORROW = date(2025, 1, 1)
ETF = priced(name="Example ETF")


def day(text: str) -> date:
    return date.fromisoformat(text)


def holding_of(*transactions, today: date = TODAY) -> Holding:
    return holdings_of(transactions, today)[ETF.uuid]


def coverage_of(security, *transactions, today: str = "2024-12-31"):
    """What is calculated for one security that is alone in the file."""
    return calculate(document_with([security], transactions, today)).securities[0]


class HoldingsTest(unittest.TestCase):
    def test_shares_are_held_from_the_first_purchase_until_the_last_ones_are_sold(self):
        holding = holding_of(buy("2024-01-10", "10", ETF), sell("2024-03-01", "4", ETF), sell("2024-06-01", "6", ETF))

        self.assertEqual(holding, Holding(D(0), (Period(day("2024-01-10"), day("2024-06-01")),)))
        self.assertEqual(holding.first_day, day("2024-01-10"))
        self.assertEqual(holding.sold_out, day("2024-06-01"))
        # the day of the sale ends without shares
        self.assertEqual(holding.last_day, day("2024-05-31"))

    def test_shares_that_are_still_there(self):
        holding = holding_of(buy("2024-01-10", "10", ETF), buy("2024-02-10", "2.5", ETF), sell("2024-03-01", "4", ETF))

        self.assertEqual(holding, Holding(D("8.5"), (Period(day("2024-01-10"), TOMORROW),)))
        self.assertIsNone(holding.sold_out)
        self.assertEqual(holding.last_day, TODAY)

    def test_shares_that_are_bought_again_start_a_new_period(self):
        holding = holding_of(buy("2023-01-10", "10", ETF), sell("2023-06-01", "10", ETF), buy("2024-02-01", "3", ETF))

        again = Period(day("2024-02-01"), TOMORROW)
        self.assertEqual(holding.periods, (Period(day("2023-01-10"), day("2023-06-01")), again))
        self.assertEqual(holding.shares, D(3))
        self.assertEqual(holding.first_day, day("2023-01-10"))

    def test_a_security_without_shares_has_no_days(self):
        holding = Holding()

        self.assertIsNone(holding.first_day)
        self.assertIsNone(holding.sold_out)
        self.assertIsNone(holding.last_day)
        self.assertEqual(holding.days_with_shares(date.min, date.max), 0)

    def test_a_day_counts_if_it_ends_with_shares(self):
        holding = holding_of(buy("2024-01-10", "10", ETF), sell("2024-06-01", "10", ETF))

        self.assertEqual(holding.days_with_shares(day("2024-01-01"), day("2024-01-09")), 0)
        self.assertEqual(holding.days_with_shares(day("2024-01-01"), day("2024-01-10")), 1)
        self.assertEqual(holding.days_with_shares(day("2024-01-01"), day("2024-01-31")), 22)
        self.assertEqual(holding.days_with_shares(day("2024-05-31"), day("2024-12-31")), 1)
        self.assertEqual(holding.days_with_shares(day("2024-06-01"), day("2024-12-31")), 0)
        self.assertEqual(holding.days_with_shares(day("2024-03-01"), day("2024-03-01")), 1)
        # from the tenth of January to the end of May
        self.assertEqual(holding.days_with_shares(date.min, date.max), 22 + 29 + 31 + 30 + 31)

    def test_the_days_of_all_periods_are_added_up(self):
        holding = holding_of(
            buy("2024-01-10", "10", ETF),
            sell("2024-01-14", "10", ETF),
            buy("2024-02-01", "10", ETF),
            sell("2024-02-03", "10", ETF),
        )

        self.assertEqual(holding.days_with_shares(day("2024-01-01"), day("2024-12-31")), 4 + 2)
        self.assertEqual(holding.days_with_shares(day("2024-01-12"), day("2024-02-01")), 2 + 1)

    def test_shares_that_are_still_there_are_held_until_today(self):
        holding = holding_of(buy("2024-12-22", "10", ETF))

        self.assertEqual(holding.days_with_shares(day("2024-01-01"), day("2025-12-31")), 10)

    def test_no_day_is_between_a_day_and_one_before_it(self):
        holding = holding_of(buy("2024-01-10", "10", ETF))

        self.assertEqual(holding.days_with_shares(day("2024-03-02"), day("2024-03-01")), 0)
        self.assertEqual(holding.days_with_shares(day("2024-03-09"), day("2024-03-01")), 0)

    def test_a_transfer_to_another_securities_account_changes_nothing(self):
        holding = holding_of(buy("2024-01-10", "10", ETF), transfer("2024-03-01", "10", ETF))

        self.assertEqual(holding, Holding(D(10), (Period(day("2024-01-10"), TOMORROW),)))

    def test_shares_that_leave_on_the_day_they_came_were_never_held(self):
        holding = holding_of(sell("2024-01-10", "10", ETF), buy("2024-01-10", "10", ETF))

        self.assertEqual(holding, Holding())

    def test_a_purchase_of_the_day_of_the_sale_keeps_the_period(self):
        holding = holding_of(buy("2024-01-10", "10", ETF), sell("2024-03-01", "10", ETF), buy("2024-03-01", "1", ETF))

        self.assertEqual(holding, Holding(D(1), (Period(day("2024-01-10"), TOMORROW),)))

    def test_a_transaction_after_today_is_left_out(self):
        self.assertEqual(holdings_of([buy("2025-01-01", "10", ETF)], TODAY), {})
        self.assertEqual(
            holding_of(buy("2024-01-10", "10", ETF), sell("2025-01-01", "10", ETF)),
            Holding(D(10), (Period(day("2024-01-10"), TOMORROW),)),
        )
        self.assertEqual(holding_of(buy("2024-12-31", "10", ETF)).shares, D(10))

    def test_more_shares_sold_than_there_are_end_the_period(self):
        holding = holding_of(buy("2024-01-10", "5", ETF), sell("2024-02-01", "8", ETF))
        self.assertEqual(holding, Holding(D(0), (Period(day("2024-01-10"), day("2024-02-01")),)))

        # the shares that were missing are taken from the next purchase
        again = holding_of(buy("2024-01-10", "5", ETF), sell("2024-02-01", "8", ETF), buy("2024-03-01", "2", ETF))
        self.assertEqual(again, holding)
        later = holding_of(buy("2024-01-10", "5", ETF), sell("2024-02-01", "8", ETF), buy("2024-03-01", "10", ETF))
        self.assertEqual(later.shares, D(7))
        self.assertEqual(later.periods[-1], Period(day("2024-03-01"), TOMORROW))

    def test_every_security_has_its_own_holding(self):
        other = priced(name="Other ETF")
        holdings = holdings_of([buy("2024-01-10", "10", ETF), buy("2024-02-10", "3", other)], TODAY)

        self.assertEqual(set(holdings), {ETF.uuid, other.uuid})
        self.assertEqual(holdings[other.uuid], Holding(D(3), (Period(day("2024-02-10"), TOMORROW),)))


class PricesTest(unittest.TestCase):
    def test_a_security_without_prices(self):
        coverage = coverage_of(priced())

        self.assertEqual(coverage.prices, 0)
        self.assertIsNone(coverage.first_price)
        self.assertIsNone(coverage.last_price)
        self.assertIsNone(coverage.days_since_last_price)
        self.assertEqual(coverage.prices_per_year, {})
        self.assertIsNone(coverage.average_per_year)
        self.assertIsNone(coverage.largest_gap)
        self.assertEqual((coverage.long_gaps, coverage.long_gaps_with_shares, coverage.longest_gaps), (0, 0, ()))

    def test_the_days_with_a_price(self):
        coverage = coverage_of(priced("2023-12-28", "2023-12-29", "2024-01-02", "2024-12-20"))

        self.assertEqual(coverage.prices, 4)
        self.assertEqual(coverage.first_price, day("2023-12-28"))
        self.assertEqual(coverage.last_price, day("2024-12-20"))
        self.assertEqual(coverage.days_since_last_price, 11)
        self.assertEqual(coverage.prices_per_year, {2023: 2, 2024: 2})

    def test_the_price_fetched_last_counts_for_its_day(self):
        newer = coverage_of(priced("2024-12-19", "2024-12-20", latest="2024-12-30"))
        self.assertEqual((newer.prices, newer.last_price, newer.days_since_last_price), (3, day("2024-12-30"), 1))

        same = coverage_of(priced("2024-12-19", "2024-12-20", latest="2024-12-20"))
        self.assertEqual((same.prices, same.last_price), (2, day("2024-12-20")))

        alone = coverage_of(priced(latest="2024-12-30"))
        self.assertEqual((alone.prices, alone.first_price, alone.prices_per_year), (1, day("2024-12-30"), {2024: 1}))

        older = coverage_of(priced("2024-12-19", "2024-12-20", latest="2023-06-01"))
        self.assertEqual((older.prices, older.first_price), (3, day("2023-06-01")))

    def test_a_price_dated_after_today_is_no_days_old(self):
        self.assertEqual(coverage_of(priced("2024-12-30", "2025-01-02")).days_since_last_price, 0)
        self.assertEqual(coverage_of(priced("2024-12-31")).days_since_last_price, 0)


class AveragePerYearTest(unittest.TestCase):
    def test_it_is_the_days_of_a_year_divided_by_the_average_gap(self):
        # four gaps of seven days
        weekly = coverage_of(priced("2024-01-01", "2024-01-08", "2024-01-15", "2024-01-22", "2024-01-29"))

        self.assertEqual(weekly.average_per_year, D("365.25") / 7)

    def test_a_price_on_every_day_is_the_most(self):
        self.assertEqual(coverage_of(priced("2024-01-01", "2024-01-02", "2024-01-03")).average_per_year, D("365.25"))

    def test_it_counts_from_the_first_price_to_the_last_wherever_the_others_are(self):
        # two gaps in the hundred days from the first of January to the tenth of April
        coverage = coverage_of(priced("2024-01-01", "2024-01-02", "2024-04-10"))

        self.assertEqual(coverage.average_per_year, D("7.305"))

    def test_the_price_fetched_last_counts(self):
        self.assertEqual(coverage_of(priced("2024-01-01", latest="2024-01-11")).average_per_year, D("36.525"))

    def test_fewer_than_two_prices_have_no_average(self):
        self.assertIsNone(coverage_of(priced("2024-01-01")).average_per_year)
        self.assertIsNone(coverage_of(priced("2024-01-01", latest="2024-01-01")).average_per_year)


class GapsTest(unittest.TestCase):
    def test_a_gap_is_the_time_from_one_price_to_the_next(self):
        self.assertEqual(Gap(day("2024-03-01"), day("2024-03-04"), held=False).days, 3)
        self.assertEqual(Gap(day("2024-03-01"), day("2024-03-02"), held=False).days, 1)

    def test_the_largest_gap(self):
        coverage = coverage_of(priced("2024-03-01", "2024-03-04", "2024-03-05", "2024-03-11", "2024-03-12"))

        self.assertEqual(coverage.largest_gap, Gap(day("2024-03-05"), day("2024-03-11"), held=False))
        self.assertEqual(coverage.largest_gap.days, 6)
        # not long
        self.assertEqual((coverage.long_gaps, coverage.longest_gaps), (0, ()))

    def test_of_equally_large_gaps_the_latest_is_the_largest(self):
        coverage = coverage_of(priced("2024-03-01", "2024-03-04", "2024-03-05", "2024-03-08"))

        self.assertEqual(coverage.largest_gap, Gap(day("2024-03-05"), day("2024-03-08"), held=False))

    def test_one_price_has_no_gap(self):
        self.assertIsNone(coverage_of(priced("2024-03-01")).largest_gap)

    def test_a_gap_of_more_than_seven_days_is_long(self):
        self.assertEqual(LONG_GAP_DAYS, 7)
        coverage = coverage_of(priced("2024-03-01", "2024-03-08", "2024-03-16", "2024-04-16"))

        month = Gap(day("2024-03-16"), day("2024-04-16"), held=False)
        eight_days = Gap(day("2024-03-08"), day("2024-03-16"), held=False)
        self.assertEqual(coverage.long_gaps, 2)
        # the longest first
        self.assertEqual(coverage.longest_gaps, (month, eight_days))
        self.assertEqual(coverage.largest_gap, month)

    def test_of_many_long_gaps_the_longest_are_listed(self):
        self.assertEqual(MOST_GAPS, 10)
        # 13 prices, each gap a day longer than the one before: 8, 9, ... 19 days
        days = [day("2020-01-01")]
        for length in range(8, 20):
            days.append(days[-1] + timedelta(days=length))
        coverage = coverage_of(priced(*(each.isoformat() for each in days)))

        self.assertEqual(coverage.long_gaps, 12)
        self.assertEqual([gap.days for gap in coverage.longest_gaps], list(range(19, 9, -1)))

    def test_of_equally_long_gaps_the_latest_is_listed_first(self):
        coverage = coverage_of(priced("2024-03-01", "2024-03-11", "2024-03-21"))

        self.assertEqual([gap.start for gap in coverage.longest_gaps], [day("2024-03-11"), day("2024-03-01")])

    def test_a_gap_has_shares_if_a_day_between_the_two_prices_ends_with_them(self):
        security = priced("2024-03-01", "2024-03-21")

        def held(*transactions) -> bool:
            coverage = coverage_of(security, *transactions)
            self.assertEqual(coverage.longest_gaps[0].held, coverage.largest_gap.held)
            self.assertEqual(coverage.long_gaps_with_shares, 1 if coverage.largest_gap.held else 0)
            return coverage.largest_gap.held

        self.assertFalse(held())
        self.assertTrue(held(buy("2024-01-10", "10", security)))
        # sold on the day of the price before the gap, and on the day after it
        self.assertFalse(held(buy("2024-01-10", "10", security), sell("2024-03-01", "10", security)))
        self.assertFalse(held(buy("2024-01-10", "10", security), sell("2024-03-02", "10", security)))
        self.assertTrue(held(buy("2024-01-10", "10", security), sell("2024-03-03", "10", security)))
        # bought on the last day without a price, and on the day of the next price
        self.assertTrue(held(buy("2024-03-20", "10", security)))
        self.assertFalse(held(buy("2024-03-21", "10", security)))
        self.assertTrue(held(buy("2024-03-10", "10", security), sell("2024-03-11", "10", security)))

    def test_no_day_is_between_two_days_in_a_row(self):
        security = priced("2024-03-01", "2024-03-02")

        self.assertFalse(coverage_of(security, buy("2024-01-10", "10", security)).largest_gap.held)


class MissingTest(unittest.TestCase):
    def test_a_security_without_prices_has_all_of_them_missing(self):
        security = priced()

        self.assertEqual(coverage_of(security).missing, (Missing.ALL,))
        self.assertEqual(coverage_of(security, buy("2024-01-10", "10", security)).missing, (Missing.ALL,))

    def test_without_shares_nothing_else_is_missing(self):
        coverage = coverage_of(priced("2020-03-01", "2021-03-21"))

        self.assertEqual(coverage.long_gaps, 1)
        self.assertEqual(coverage.days_since_last_price, 1381)
        self.assertEqual(coverage.missing, ())
        self.assertEqual((coverage.shares, coverage.held_from, coverage.held_until), (D(0), None, None))
        self.assertEqual(coverage.years_without_prices, frozenset())

    def test_shares_more_than_seven_days_before_the_first_price(self):
        security = priced("2024-03-10", "2024-12-31")
        seven = coverage_of(security, buy("2024-03-03", "10", security), sell("2024-03-11", "10", security))
        eight = coverage_of(security, buy("2024-03-02", "10", security), sell("2024-03-11", "10", security))

        self.assertEqual(seven.missing, ())
        self.assertEqual(eight.missing, (Missing.AT_THE_START,))
        self.assertEqual((eight.held_from, eight.held_until), (day("2024-03-02"), day("2024-03-11")))
        self.assertEqual(eight.shares, D(0))

    def test_shares_in_a_long_gap(self):
        security = priced("2024-03-01", "2024-03-21", "2024-03-22")

        def missing(bought: str) -> tuple:
            return coverage_of(security, buy(bought, "10", security), today="2024-03-22").missing

        self.assertEqual(missing("2024-03-21"), ())
        self.assertEqual(missing("2024-03-20"), (Missing.IN_BETWEEN,))

    def test_shares_more_than_seven_days_after_the_last_price(self):
        security = priced("2024-12-22", "2024-12-23")
        purchase = buy("2024-12-22", "10", security)

        self.assertEqual(coverage_of(security, purchase, today="2024-12-30").missing, ())
        held = coverage_of(security, purchase, today="2024-12-31")
        self.assertEqual(held.missing, (Missing.AT_THE_END,))
        self.assertEqual((held.shares, held.held_until), (D(10), None))

        # sold on the eighth day: the seventh day is the last one that ends with shares
        in_time = coverage_of(security, purchase, sell("2024-12-31", "10", security), today="2025-06-30")
        self.assertEqual(in_time.missing, ())
        sold = coverage_of(security, purchase, sell("2025-01-01", "10", security), today="2025-06-30")
        self.assertEqual(sold.missing, (Missing.AT_THE_END,))
        self.assertEqual((sold.shares, sold.held_until), (D(0), day("2025-01-01")))

    def test_several_places_are_named_in_their_order(self):
        security = priced("2022-03-01", "2022-06-01", "2023-03-01")
        coverage = coverage_of(security, buy("2021-01-10", "10", security))

        self.assertEqual(coverage.missing, (Missing.AT_THE_START, Missing.IN_BETWEEN, Missing.AT_THE_END))
        self.assertEqual(list(Missing), [Missing.ALL, *coverage.missing])
        self.assertEqual((coverage.long_gaps, coverage.long_gaps_with_shares), (2, 2))

    def test_only_the_long_gaps_with_shares_are_counted_as_such(self):
        security = priced("2022-03-01", "2022-06-01", "2023-03-01", "2024-12-31")
        coverage = coverage_of(security, buy("2022-07-01", "10", security))

        self.assertEqual((coverage.long_gaps, coverage.long_gaps_with_shares), (3, 2))
        self.assertEqual([gap.held for gap in coverage.longest_gaps], [True, True, False])


class YearsWithoutPricesTest(unittest.TestCase):
    def years(self, security, *transactions, today: str = "2024-12-31") -> set:
        return set(coverage_of(security, *transactions, today=today).years_without_prices)

    def test_a_year_without_a_price_and_with_shares_on_more_than_seven_days(self):
        security = priced("2024-12-31")

        # seven days of 2022, all of 2023, and no day of 2024
        seven = [buy("2022-12-25", "10", security), sell("2024-01-01", "10", security)]
        self.assertEqual(self.years(security, *seven), {2023})
        eight = [buy("2022-12-24", "10", security), sell("2024-01-01", "10", security)]
        self.assertEqual(self.years(security, *eight), {2022, 2023})

    def test_a_year_with_a_price_is_none(self):
        security = priced("2022-06-01", "2024-12-31")

        self.assertEqual(self.years(security, buy("2021-01-01", "10", security)), {2021, 2023})

    def test_without_shares_no_year_is_one(self):
        self.assertEqual(self.years(priced("2020-06-01", "2024-12-31")), set())
        self.assertEqual(self.years(priced()), set())

    def test_the_days_of_a_year_are_added_up(self):
        security = priced("2024-12-31")
        twice_four = [
            buy("2020-05-01", "1", security),
            sell("2020-05-05", "1", security),
            buy("2020-08-01", "1", security),
            sell("2020-08-05", "1", security),
        ]

        self.assertEqual(self.years(security, *twice_four), {2020})
        self.assertEqual(self.years(security, *twice_four[:2]), set())

    def test_the_running_year_counts_its_days_up_to_today(self):
        security = priced("2023-06-01")
        purchase = buy("2023-05-01", "10", security)

        self.assertEqual(self.years(security, purchase, today="2024-01-07"), set())
        self.assertEqual(self.years(security, purchase, today="2024-01-08"), {2024})

    def test_a_security_without_prices_has_every_year_of_its_shares(self):
        security = priced()
        transactions = [buy("2021-03-01", "10", security), sell("2023-03-01", "10", security)]

        self.assertEqual(self.years(security, *transactions), {2021, 2022, 2023})


class ExampleOfTheDocumentTest(unittest.TestCase):
    """docs/price-check.md, "An example"."""

    def setUp(self):
        self.results = calculate(example_of_the_document())
        self.coverage = self.results.securities[0]

    def test_the_prices(self):
        coverage = self.coverage

        self.assertEqual((coverage.prices, coverage.prices_per_year), (6, {2024: 6}))
        self.assertEqual((coverage.first_price, coverage.last_price), (day("2024-01-02"), day("2024-06-21")))
        self.assertEqual(coverage.days_since_last_price, 9)
        # five gaps in the 171 days from the first price to the last
        self.assertEqual(coverage.average_per_year, D("365.25") * 5 / 171)
        self.assertEqual(round(coverage.average_per_year, 1), D("10.7"))

    def test_the_gaps(self):
        coverage = self.coverage

        self.assertEqual(coverage.largest_gap, Gap(day("2024-03-28"), day("2024-06-21"), held=True))
        self.assertEqual((coverage.long_gaps, coverage.long_gaps_with_shares), (3, 2))
        self.assertEqual(
            [(gap.start.isoformat(), gap.days, gap.held) for gap in coverage.longest_gaps],
            [("2024-03-28", 85, True), ("2024-01-19", 69, False), ("2024-01-05", 14, True)],
        )

    def test_the_shares(self):
        coverage = self.coverage

        self.assertEqual((coverage.shares, coverage.held_from, coverage.held_until), (D(4), day("2023-12-20"), None))
        # twelve days of 2023 ended with shares
        self.assertEqual(coverage.years_without_prices, frozenset({2023}))

    def test_what_is_missing(self):
        self.assertEqual(self.coverage.missing, (Missing.AT_THE_START, Missing.IN_BETWEEN, Missing.AT_THE_END))
        self.assertEqual(self.results.with_missing_prices, 1)
        self.assertEqual(self.results.years, (2024, 2023))


class ResultsTest(unittest.TestCase):
    def test_the_example_document(self):
        results = calculate(load_document())

        self.assertEqual(results.today, TODAY)
        self.assertEqual((len(results.securities), results.prices, results.with_missing_prices), (1, 4, 1))
        self.assertEqual(results.years, (2024, 2023))

        coverage = results.securities[0]
        self.assertEqual(coverage.security.name, "Example <AG>")
        self.assertEqual(coverage.shares, D("1.5"))
        self.assertEqual((coverage.first_price, coverage.last_price), (day("2023-01-02"), day("2024-12-30")))
        self.assertEqual(coverage.prices_per_year, {2023: 2, 2024: 2})
        self.assertEqual(coverage.largest_gap, Gap(day("2024-01-02"), day("2024-12-30"), held=True))
        self.assertEqual(coverage.missing, (Missing.IN_BETWEEN,))

    def test_a_file_without_securities(self):
        results = calculate(document_with([]))

        self.assertEqual((results.securities, results.prices, results.with_missing_prices), ((), 0, 0))
        self.assertEqual((results.years, results.longest_gaps), ((), ()))

    def test_the_securities_are_in_the_order_of_their_names(self):
        names = ["beta", "Alpha", "gamma", "Beta"]
        results = calculate(document_with([priced(name=name) for name in names]))

        in_order = [coverage.security.name for coverage in results.securities]
        self.assertEqual(in_order, ["Alpha", "Beta", "beta", "gamma"])

    def test_the_figures_of_all_securities(self):
        one = priced("2024-03-01", "2024-03-04", name="One")
        two = priced("2024-03-01", name="Two")
        none = priced(name="None")
        results = calculate(document_with([one, two, none], [buy("2024-03-01", "1", two)]))

        self.assertEqual(results.prices, 3)
        # "None" has no price, and "Two" none after the day its shares came
        self.assertEqual(results.with_missing_prices, 2)

    def test_the_years_reach_from_the_first_with_a_price_or_with_shares_that_miss_it_to_the_last(self):
        old = priced("2019-03-01", name="Old")
        new = priced("2023-03-01", name="New")

        self.assertEqual(calculate(document_with([old, new])).years, (2023, 2022, 2021, 2020, 2019))
        held = calculate(document_with([old, new], [buy("2017-03-01", "1", new)], today="2024-06-30"))
        self.assertEqual(held.years, (2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017))

    def test_the_long_gaps_of_all_securities_the_longest_first(self):
        one = priced("2024-03-01", "2024-03-11", "2024-04-11", name="One")
        two = priced("2024-01-01", "2024-01-21", "2024-03-11", name="Two")
        results = calculate(document_with([two, one]))

        listed = [(coverage.security.name, gap.start.isoformat(), gap.days) for coverage, gap in results.longest_gaps]
        self.assertEqual(
            listed,
            [
                ("Two", "2024-01-21", 50),
                ("One", "2024-03-11", 31),
                ("Two", "2024-01-01", 20),
                ("One", "2024-03-01", 10),
            ],
        )

    def test_gaps_that_are_the_same_stay_in_the_order_of_the_securities(self):
        results = calculate(document_with([priced("2024-03-01", "2024-03-11", name=name) for name in ("B", "A", "C")]))

        self.assertEqual([coverage.security.name for coverage, _ in results.longest_gaps], ["A", "B", "C"])


if __name__ == "__main__":
    unittest.main()
