import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from support import NEW, OLD, buy, document, example, load_document, move, sell, transfer

from builders import dollars, security
from calculating import calculate
from parse import TransactionKind

FUND = security(("2022-06-01", "10"), name="Fund")


def results(*transactions, **others):
    return calculate(document(*transactions, **others))


def held(found):
    """(day, securities account, security, shares) of every block."""
    return [
        (entry.day, found.accounts[entry.account], found.securities[entry.security], entry.shares)
        for entry in found.holdings
    ]


def flows(found, day=None):
    """(securities account before, the one after, shares) of every band, of one of the days."""

    def name(place):
        return None if place is None else found.accounts[place]

    return sorted(
        ((name(flow.source), name(flow.target), flow.shares) for flow in found.flows if day in (None, flow.day)),
        key=lambda band: (band[0] or "", band[1] or ""),
    )


class DaysTest(unittest.TestCase):
    def test_the_end_of_each_year_from_the_first_transaction_on_and_today(self):
        found = results(buy("2022-03-01", "1", "10", FUND), today="2024-06-30")

        self.assertEqual(found.days, (date(2022, 12, 31), date(2023, 12, 31), date(2024, 6, 30)))

    def test_the_last_day_of_a_year_is_not_there_twice(self):
        found = results(buy("2023-03-01", "1", "10", FUND), today="2024-12-31")

        self.assertEqual(found.days, (date(2023, 12, 31), date(2024, 12, 31)))

    def test_only_today_for_a_first_transaction_of_this_year(self):
        found = results(buy("2024-03-01", "1", "10", FUND))

        self.assertEqual(found.days, (date(2024, 6, 30),))
        self.assertEqual(flows(found), [(None, "Old Bank", 1)])

    def test_without_shares_there_is_no_day(self):
        found = results()

        self.assertEqual((found.days, found.holdings, found.flows, found.passed), ((), (), (), ()))

    def test_what_is_dated_after_today_is_left_out(self):
        found = results(buy("2024-03-01", "1", "10", FUND), buy("2024-07-01", "1", "10", FUND))

        self.assertEqual(held(found), [(0, "Old Bank", "Fund", 1)])

        # and has no column of its own
        self.assertEqual(results(buy("2024-07-01", "1", "10", FUND)).days, ())

    def test_the_last_day_of_a_year_belongs_to_it(self):
        found = results(buy("2022-12-31T18:00", "1", "10", FUND), buy("2023-01-01", "1", "10", FUND))

        self.assertEqual([entry.shares for entry in found.holdings], [1, 2, 2])

    def test_no_more_than_the_last_hundred_years(self):
        found = results(buy("0202-03-01", "1", "10", FUND), today="2024-06-30")

        self.assertEqual((len(found.days), found.days[0], found.left_out_since), (100, date(1925, 12, 31), 202))
        self.assertEqual(held(found)[0], (0, "Old Bank", "Fund", 1))

        self.assertIsNone(results(buy("1925-03-01", "1", "10", FUND)).left_out_since)


class SharesTest(unittest.TestCase):
    def test_shares_that_stay(self):
        found = results(buy("2023-03-01", "5", "50", FUND))

        self.assertEqual(held(found), [(0, "Old Bank", "Fund", 5), (1, "Old Bank", "Fund", 5)])
        self.assertEqual(flows(found, 0), [(None, "Old Bank", 5)])
        self.assertEqual(flows(found, 1), [("Old Bank", "Old Bank", 5)])

    def test_shares_that_are_moved_keep_what_was_paid(self):
        found = results(
            buy("2023-03-01", "10", "50", FUND), transfer("2024-02-01", "4", "999", FUND)
        )

        self.assertEqual(flows(found, 1), [("Old Bank", "New Bank", 4), ("Old Bank", "Old Bank", 6)])
        self.assertEqual({entry.shares: entry.paid for entry in found.holdings if entry.day == 1}, {4: 20, 6: 30})

    def test_a_sale_takes_the_shares_that_were_there_before_those_of_the_year(self):
        found = results(
            buy("2023-03-01", "10", "50", FUND),
            buy("2024-02-01", "10", "80", FUND),
            sell("2024-03-01", "12", "120", FUND),
        )

        self.assertEqual(flows(found, 1), [(None, "Old Bank", 8), ("Old Bank", None, 10)])
        (left,) = [flow for flow in found.flows if flow.target is None]
        self.assertEqual((left.paid, left.received), (50, 100))
        (passed,) = found.passed
        self.assertEqual((passed.shares, passed.paid, passed.received), (2, 16, 20))

    def test_shares_that_were_moved_and_then_sold_left_the_account_of_the_day_before(self):
        found = results(
            buy("2023-03-01", "10", "50", FUND),
            transfer("2024-02-01", "10", "50", FUND),
            sell("2024-03-01", "10", "70", FUND, NEW),
        )

        self.assertEqual(flows(found, 1), [("Old Bank", None, 10)])

    def test_bought_and_sold_within_a_year_is_listed_and_in_no_column(self):
        found = results(
            buy("2022-03-01", "10", "50", FUND),
            sell("2022-09-01", "10", "45", FUND),
            buy("2023-03-01", "3", "30", FUND, NEW),
            sell("2023-04-01", "3", "33", FUND, NEW),
        )

        self.assertEqual((found.holdings, found.flows), ((), ()))
        self.assertEqual(
            [(found.days[p.day].year, found.accounts[p.account], p.shares, p.paid, p.received) for p in found.passed],
            [(2023, "New Bank", 3, 30, 33), (2022, "Old Bank", 10, 50, 45)],
        )

    def test_what_is_listed_is_rounded_to_cents(self):
        found = results(buy("2023-03-01", "3", "10", FUND), sell("2023-04-01", "1", "3.33", FUND))

        # a third of 10, and not a difference of a third of a cent
        self.assertEqual((found.passed[0].paid, found.passed[0].received), (D("3.33"), D("3.33")))

        found = results(
            buy("2022-03-01", "1", "10", FUND), buy("2023-03-01", "2", "10", FUND), sell("2023-04-01", "3", "10", FUND)
        )
        # two of the three shares that were sold
        self.assertEqual(found.passed[0].received, D("6.67"))

    def test_the_bands_at_a_block_add_up_to_it(self):
        for found in (calculate(example()), calculate(load_document())):
            for block in found.holdings:
                place = (block.account, block.security)
                before = [f for f in found.flows if f.day == block.day and (f.target, f.security) == place]
                after = [f for f in found.flows if f.day == block.day + 1 and (f.source, f.security) == place]

                self.assertEqual(sum(flow.shares for flow in before), block.shares)
                self.assertEqual(sum(flow.value_after for flow in before), block.value)
                self.assertEqual(sum(flow.paid for flow in before), block.paid)
                if block.day < len(found.days) - 1:
                    self.assertEqual(sum(flow.value_before for flow in after), block.value)

    def test_deliveries_are_marked(self):
        found = results(
            move(TransactionKind.INBOUND_DELIVERY, "2023-03-01", "5", "50", FUND),
            buy("2023-03-02", "5", "50", FUND, NEW),
            move(TransactionKind.OUTBOUND_DELIVERY, "2024-03-01", "5", "60", FUND),
            sell("2024-03-02", "5", "60", FUND, NEW),
        )

        marked = {(flow.source, flow.target): flow.has_deliveries for flow in found.flows}
        old, new = found.accounts.index("Old Bank"), found.accounts.index("New Bank")
        self.assertEqual(
            marked, {(None, old): True, (None, new): False, (old, None): True, (new, None): False}
        )

    def test_more_shares_leave_than_were_there(self):
        found = results(
            buy("2023-03-01", "5", "50", FUND),
            sell("2023-04-01", "8", "80", FUND),
            buy("2023-05-01", "10", "100", FUND),
            buy("2023-06-01", "1", "10", FUND),
        )

        self.assertEqual(found.short, ("Fund",))
        # as Portfolio Performance counts them: 5 - 8 + 10 + 1
        self.assertEqual(held(found)[0], (0, "Old Bank", "Fund", 8))

    def test_a_transfer_brings_also_the_shares_that_were_not_there(self):
        found = results(buy("2023-03-01", "5", "50", FUND), transfer("2023-04-01", "8", "80", FUND))

        self.assertEqual(held(found)[0], (0, "New Bank", "Fund", 8))
        self.assertEqual(found.holdings[0].paid, 50 + 30)
        self.assertEqual(found.short, ("Fund",))

    def test_a_purchase_and_a_sale_of_one_day(self):
        # the sale has an earlier time
        found = results(buy("2024-03-01T12:00", "5", "50", FUND), sell("2024-03-01T09:00", "5", "50", FUND))

        self.assertEqual((found.short, len(found.passed)), ((), 1))


class AmountsTest(unittest.TestCase):
    def test_the_price_of_the_day_or_the_last_one_before(self):
        fund = security(("2023-03-01", "10"), ("2023-12-29", "12"), ("2024-01-02", "99"), name="Fund")
        found = results(buy("2023-03-01", "5", "50", fund), today="2024-01-01")

        self.assertEqual([(entry.price, entry.value) for entry in found.holdings], [(12, 60), (12, 60)])

    def test_without_a_price_what_was_paid_for_a_share(self):
        found = results(buy("2023-03-01", "5", "50", security(name="Fund")))

        self.assertEqual(found.holdings[0].value, 50)

    def test_amounts_in_the_currency_of_the_file_at_the_rate_of_their_day(self):
        fund = security(("2023-03-01", "10"), name="Fund", currency="USD")
        found = results(
            buy("2023-03-01", "4", "40", fund, currency="USD"),
            sell("2024-03-01", "4", "80", fund, currency="USD"),
            rates=dollars(("2023-03-01", "1.25"), ("2023-12-31", "1.6"), ("2024-03-01", "2")),
        )

        (block,) = found.holdings
        self.assertEqual((block.paid, block.price, block.value), (32, D("6.25"), 25))
        self.assertEqual([flow.received for flow in found.flows if flow.target is None], [40])

    def test_a_security_without_an_exchange_rate_is_left_out_and_named(self):
        unknown = security(("2023-03-01", "10"), name="Unknown", currency="USD")
        found = results(buy("2022-03-01", "4", "40", unknown, currency="USD"), buy("2023-03-01", "1", "9", FUND))

        self.assertEqual((found.not_counted, found.securities), (("Unknown",), ("Fund",)))
        self.assertEqual(found.days[0], date(2023, 12, 31))

    def test_the_order_of_accounts_and_securities(self):
        small = security(("2023-03-01", "1"), name="A small one")
        found = results(buy("2023-03-01", "5", "50", small), buy("2023-03-02", "5", "50", FUND, NEW))

        self.assertEqual(found.accounts, ("New Bank", "Old Bank"))
        self.assertEqual(found.securities, ("Fund", "A small one"))

    def test_two_securities_accounts_of_the_same_name_stay_apart(self):
        twin = replace(OLD, uuid="other")
        found = results(buy("2023-03-01", "5", "50", FUND), buy("2023-03-02", "3", "50", FUND, twin))

        self.assertEqual(sorted(entry.shares for entry in found.holdings if entry.day == 0), [3, 5])


class ExampleTest(unittest.TestCase):
    """docs/sankey-over-time.md, "An example"."""

    def test_the_blocks(self):
        found = calculate(example())
        blocks = [
            (b.day, found.accounts[b.account], found.securities[b.security], b.shares, b.value, b.paid)
            for b in found.holdings
        ]

        self.assertEqual(
            blocks,
            [
                (0, "Old Bank", "Example Fund", 100, 1000, 900),
                (0, "Old Bank", "Example AG", 10, 200, 180),
                (1, "New Bank", "Example Fund", 40, 480, 360),
                (1, "Old Bank", "Example Fund", 80, 960, 760),
                (2, "New Bank", "Example Fund", 40, 600, 360),
                (2, "Old Bank", "Example Fund", 10, 150, 110),
            ],
        )

    def test_the_bands(self):
        found = calculate(example())
        fund = found.securities.index("Example Fund")
        new, old = 0, 1
        bands = {
            (f.day, f.source, f.target): (f.shares, f.value_before, f.value_after, f.paid, f.received)
            for f in found.flows
            if f.security == fund
        }

        self.assertEqual(
            bands,
            {
                (0, None, old): (100, None, 1000, 900, None),
                (1, old, old): (60, 600, 720, 540, None),
                (1, old, new): (40, 400, 480, 360, None),
                (1, None, old): (20, None, 240, 220, None),
                (2, new, new): (40, 480, 600, 360, None),
                (2, old, old): (10, 120, 150, 110, None),
                (2, old, None): (70, 840, None, 650, 980),
            },
        )

    def test_what_no_column_has(self):
        found = calculate(example())

        (passed,) = found.passed
        self.assertEqual((found.days[passed.day].year, found.securities[passed.security]), (2024, "Example AG"))
        self.assertEqual((passed.shares, passed.paid, passed.received), (5, 150, 170))


if __name__ == "__main__":
    unittest.main()
