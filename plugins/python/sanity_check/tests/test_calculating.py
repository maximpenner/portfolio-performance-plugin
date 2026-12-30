import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from support import (
    CASH,
    DEPOT,
    DOLLARS,
    OTHER_DEPOT,
    OTHER_SECURITY,
    SAVINGS,
    SECURITY,
    Kind,
    booking,
    buy,
    dividend,
    fee,
    load_document,
    sell,
    tax,
    transfer,
)

from calculate import References
from parse import Money

from calculating import Check, Part, Results, Severity, calculate
from calculating.duplicates import check_duplicates
from calculating.form import NEEDED, check_form
from calculating.holdings import check_holdings
from calculating.notes import check_references

TODAY = date(2024, 12, 31)


def form(transaction):
    """The findings about one transaction by itself, as (check, parts)."""
    return [(finding.check, finding.parts) for finding in check_form(transaction, TODAY)]


class ChecksTest(unittest.TestCase):
    def test_every_check_is_an_error_or_a_warning(self):
        warnings = [check for check in Check if check.severity is Severity.WARNING]

        self.assertEqual(
            warnings,
            [
                Check.DIVIDEND_WITHOUT_SHARES,
                Check.DUPLICATE,
                Check.IN_THE_FUTURE,
                Check.NOTHING_BOOKED,
                Check.BROKEN_REFERENCE,
            ],
        )
        self.assertEqual(Check.MORE_SHARES_THAN_HELD.severity, Severity.ERROR)

    def test_every_type_of_transaction_has_its_needs(self):
        self.assertEqual(set(NEEDED), set(Kind))


class FormTest(unittest.TestCase):
    def test_a_complete_transaction_has_no_finding(self):
        self.assertEqual(form(buy("2024-01-10", "10")), [])
        self.assertEqual(form(transfer("2024-01-10", "10", DEPOT, OTHER_DEPOT)), [])
        self.assertEqual(form(dividend("2024-01-10")), [])
        self.assertEqual(form(booking(Kind.DEPOSIT, "2024-01-10", account=CASH)), [])
        self.assertEqual(form(booking(Kind.CASH_TRANSFER, "2024-01-10", account=CASH, target_account=SAVINGS)), [])

    def test_a_purchase_needs_security_shares_and_both_accounts(self):
        nothing = booking(Kind.PURCHASE, "2024-01-10")

        self.assertEqual(
            form(nothing), [(Check.MISSING_PART, (Part.SECURITY, Part.SHARES, Part.PORTFOLIO, Part.ACCOUNT))]
        )
        self.assertEqual(form(replace(buy("2024-01-10", "10"), account=None)), [(Check.MISSING_PART, (Part.ACCOUNT,))])

    def test_shares_of_zero_are_missing(self):
        self.assertEqual(form(buy("2024-01-10", "0")), [(Check.MISSING_PART, (Part.SHARES,))])

    def test_a_delivery_needs_no_cash_account(self):
        delivery = booking(Kind.INBOUND_DELIVERY, "2024-01-10", "0", shares=D(1), security=SECURITY, portfolio=DEPOT)

        self.assertEqual(form(delivery), [])

    def test_a_transfer_needs_the_account_it_leads_to(self):
        self.assertEqual(
            form(transfer("2024-01-10", "10", DEPOT, None)), [(Check.MISSING_PART, (Part.TARGET_PORTFOLIO,))]
        )
        self.assertEqual(
            form(booking(Kind.CASH_TRANSFER, "2024-01-10", account=CASH)),
            [(Check.MISSING_PART, (Part.TARGET_ACCOUNT,))],
        )

    def test_a_dividend_needs_a_security_but_a_fee_does_not(self):
        self.assertEqual(form(dividend("2024-01-10", of=None)), [(Check.MISSING_PART, (Part.SECURITY,))])
        self.assertEqual(form(booking(Kind.FEE, "2024-01-10", account=CASH)), [])

    def test_what_is_not_in_the_file_is_unknown_and_not_missing(self):
        deleted = replace(transfer("2024-01-10", "10", DEPOT, None), dangling=("target_portfolio",))

        self.assertEqual(form(deleted), [(Check.UNKNOWN_REFERENCE, (Part.TARGET_PORTFOLIO,))])

        both = replace(booking(Kind.PURCHASE, "2024-01-10", shares=D(1), portfolio=DEPOT), dangling=("security",))
        self.assertEqual(
            form(both), [(Check.UNKNOWN_REFERENCE, (Part.SECURITY,)), (Check.MISSING_PART, (Part.ACCOUNT,))]
        )

    def test_a_transfer_to_the_same_account(self):
        self.assertEqual(form(transfer("2024-01-10", "10", DEPOT, DEPOT)), [(Check.SAME_ACCOUNT, (Part.PORTFOLIO,))])
        self.assertEqual(
            form(booking(Kind.CASH_TRANSFER, "2024-01-10", account=CASH, target_account=CASH)),
            [(Check.SAME_ACCOUNT, (Part.ACCOUNT,))],
        )

    def test_figures_below_zero(self):
        self.assertEqual(form(buy("2024-01-10", "-1")), [(Check.BELOW_ZERO, (Part.SHARES,))])
        self.assertEqual(form(buy("2024-01-10", "1", amount="-0.01")), [(Check.BELOW_ZERO, (Part.AMOUNT,))])
        self.assertEqual(
            form(replace(buy("2024-01-10", "1"), units=(fee("-2"),))), [(Check.BELOW_ZERO, (Part.UNIT,))]
        )

        arrived = booking(
            Kind.CASH_TRANSFER, "2024-01-10", account=CASH, target_account=DOLLARS, target_amount=Money(D(-1), "USD")
        )
        self.assertEqual(form(arrived), [(Check.BELOW_ZERO, (Part.AMOUNT,))])

    def test_the_amount_has_the_currency_of_its_cash_account(self):
        self.assertEqual(
            form(booking(Kind.DEPOSIT, "2024-01-10", currency="USD", account=CASH)),
            [(Check.WRONG_CURRENCY, (Part.ACCOUNT,))],
        )
        self.assertEqual(form(booking(Kind.DEPOSIT, "2024-01-10", currency="USD", account=DOLLARS)), [])

    def test_what_arrives_has_the_currency_of_the_receiving_cash_account(self):
        exchanged = booking(
            Kind.CASH_TRANSFER, "2024-01-10", account=CASH, target_account=DOLLARS, target_amount=Money(D(108), "USD")
        )
        self.assertEqual(form(exchanged), [])

        # without an amount of its own, what arrives is what was sent
        self.assertEqual(
            form(replace(exchanged, target_amount=None)), [(Check.WRONG_CURRENCY, (Part.TARGET_ACCOUNT,))]
        )
        self.assertEqual(
            form(replace(exchanged, target_account=SAVINGS)), [(Check.WRONG_CURRENCY, (Part.TARGET_ACCOUNT,))]
        )

    def test_fees_and_taxes_above_the_amount_of_a_purchase(self):
        purchase = replace(buy("2024-01-10", "1", amount="10"), units=(fee("6"), tax("4.01")))

        (finding,) = check_form(purchase, TODAY)
        self.assertEqual((finding.check, finding.costs), (Check.COSTS_EXCEED_AMOUNT, D("10.01")))

        self.assertEqual(form(replace(purchase, units=(fee("6"), tax("4")))), [])
        # the amount of a sale is what is left after them
        self.assertEqual(form(replace(sell("2024-01-10", "1", amount="10"), units=(fee("60"),))), [])

    def test_a_day_after_today(self):
        self.assertEqual(form(buy("2025-01-01", "1")), [(Check.IN_THE_FUTURE, ())])
        self.assertEqual(form(buy("2024-12-31T23:59:00", "1")), [])

    def test_an_amount_of_zero(self):
        self.assertEqual(form(buy("2024-01-10", "1", amount="0")), [(Check.NOTHING_BOOKED, ())])
        self.assertEqual(form(booking(Kind.INTEREST, "2024-01-10", "0", account=CASH)), [(Check.NOTHING_BOOKED, ())])
        # shares that are only moved cost nothing
        self.assertEqual(form(replace(transfer("2024-01-10", "1", DEPOT, OTHER_DEPOT), amount=Money(D(0), "EUR"))), [])


class HoldingsTest(unittest.TestCase):
    def missing(self, *transactions):
        """(day, shares held before, shares missing) of every transaction that takes more than there is."""
        return [
            (finding.transaction.date.isoformat(), finding.held, finding.missing)
            for finding in check_holdings(transactions)
            if finding.check is Check.MORE_SHARES_THAN_HELD
        ]

    def test_selling_what_is_held_is_fine(self):
        self.assertEqual(self.missing(buy("2024-01-10", "10"), sell("2024-02-01", "4"), sell("2024-03-01", "6")), [])

    def test_selling_more_than_is_held(self):
        self.assertEqual(
            self.missing(buy("2024-01-10", "10"), sell("2024-02-01", "15")), [("2024-02-01", D(10), D(5))]
        )

    def test_selling_without_any_shares(self):
        self.assertEqual(self.missing(sell("2024-02-01", "3")), [("2024-02-01", D(0), D(3))])

    def test_the_count_stays_below_zero_as_portfolio_performance_counts(self):
        found = self.missing(
            buy("2024-01-10", "10"),
            sell("2024-02-01", "15"),
            # booked: -5 + 8 = 3
            buy("2024-03-01", "8"),
            sell("2024-04-01", "2"),
            sell("2024-05-01", "4"),
        )

        self.assertEqual(found, [("2024-02-01", D(10), D(5)), ("2024-05-01", D(1), D(3))])

    def test_while_the_count_is_below_zero_every_share_that_leaves_is_missing(self):
        found = self.missing(sell("2024-02-01", "5"), sell("2024-03-01", "2"))

        self.assertEqual(found, [("2024-02-01", D(0), D(5)), ("2024-03-01", D(0), D(2))])

    def test_shares_are_counted_per_securities_account_and_security(self):
        found = self.missing(
            buy("2024-01-10", "10"),
            sell("2024-02-01", "1", at=OTHER_DEPOT),
            sell("2024-02-02", "1", of=OTHER_SECURITY),
        )

        self.assertEqual([day for day, _, _ in found], ["2024-02-01", "2024-02-02"])

    def test_a_transfer_takes_shares_and_brings_them(self):
        found = self.missing(
            buy("2024-01-10", "10"),
            transfer("2024-02-01", "12", DEPOT, OTHER_DEPOT),
            # all 12 arrived, as Portfolio Performance counts
            sell("2024-03-01", "12", at=OTHER_DEPOT),
        )

        self.assertEqual(found, [("2024-02-01", D(10), D(2))])

    def test_within_a_day_shares_come_before_they_go(self):
        # entered by hand without a time of day, while the purchase has the time of the bank's document
        self.assertEqual(self.missing(sell("2024-03-01", "10"), buy("2024-03-01T15:30:00", "10")), [])

    def test_an_outbound_delivery_takes_shares(self):
        delivery = booking(Kind.OUTBOUND_DELIVERY, "2024-02-01", shares=D(1), security=SECURITY, portfolio=DEPOT)

        self.assertEqual(self.missing(delivery), [("2024-02-01", D(0), D(1))])

    def dividends(self, *transactions):
        return [
            finding.transaction.date.isoformat()
            for finding in check_holdings(transactions)
            if finding.check is Check.DIVIDEND_WITHOUT_SHARES
        ]

    def test_a_dividend_before_the_first_shares(self):
        self.assertEqual(self.dividends(dividend("2024-01-09"), buy("2024-01-10", "10")), ["2024-01-09"])
        self.assertEqual(self.dividends(dividend("2024-01-09")), ["2024-01-09"])

    def test_a_dividend_on_the_day_of_the_first_shares_or_after_the_last_sale(self):
        bought, sold = buy("2024-01-10", "10"), sell("2024-02-01", "10")

        self.assertEqual(self.dividends(bought, dividend("2024-01-10"), sold, dividend("2024-02-05")), [])

    def test_the_first_shares_count_and_not_a_later_purchase(self):
        transactions = (buy("2024-01-10", "10"), dividend("2024-02-01"), buy("2024-03-01", "10"))

        self.assertEqual(self.dividends(*transactions), [])

    def test_shares_of_another_security_do_not_count(self):
        other = buy("2024-01-10", "10", of=OTHER_SECURITY)

        self.assertEqual(self.dividends(other, dividend("2024-02-01")), ["2024-02-01"])

    def test_a_dividend_without_a_security_is_left_to_the_check_of_its_form(self):
        self.assertEqual(self.dividends(dividend("2024-01-09", of=None)), [])


class DuplicatesTest(unittest.TestCase):
    def counts(self, *transactions):
        return [finding.count for finding in check_duplicates(transactions)]

    def test_the_same_transaction_twice(self):
        self.assertEqual(self.counts(buy("2024-01-10", "10"), buy("2024-01-10", "10")), [2, 2])
        self.assertEqual(self.counts(*[buy("2024-01-10", "10")] * 3), [3, 3, 3])

    def test_the_time_of_day_does_not_count(self):
        self.assertEqual(self.counts(buy("2024-01-10", "10"), buy("2024-01-10T09:30:00", "10")), [2, 2])

    def test_any_difference_makes_another_transaction(self):
        first = buy("2024-01-10", "10")

        for other in (
            buy("2024-01-11", "10"),
            buy("2024-01-10", "11"),
            buy("2024-01-10", "10", amount="101"),
            buy("2024-01-10", "10", of=OTHER_SECURITY),
            buy("2024-01-10", "10", at=OTHER_DEPOT),
            sell("2024-01-10", "10"),
            replace(first, account=SAVINGS),
        ):
            self.assertEqual(self.counts(first, other), [], other)

    def test_transfers_to_different_accounts_are_different(self):
        to_savings = booking(Kind.CASH_TRANSFER, "2024-01-10", account=CASH, target_account=SAVINGS)
        to_dollars = replace(to_savings, target_account=DOLLARS)

        self.assertEqual(self.counts(to_savings, to_dollars), [])
        self.assertEqual(self.counts(to_savings, to_savings), [2, 2])


class CalculateTest(unittest.TestCase):
    def results(self, *transactions) -> Results:
        return calculate(replace(load_document(), transactions=transactions))

    def test_the_sample_has_nothing_wrong(self):
        results = calculate(load_document())

        self.assertEqual((results.transactions, results.today, results.findings), (9, TODAY, ()))

    def test_findings_are_ordered_by_check_and_then_by_time(self):
        results = self.results(
            buy("2025-02-01", "1"),
            sell("2024-06-01", "5"),
            sell("2024-03-01", "5"),
            booking(Kind.PURCHASE, "2024-09-10"),
        )

        self.assertEqual(
            [(finding.check, finding.transaction.date.isoformat()) for finding in results.findings],
            [
                (Check.MISSING_PART, "2024-09-10"),
                (Check.MORE_SHARES_THAN_HELD, "2024-03-01"),
                (Check.MORE_SHARES_THAN_HELD, "2024-06-01"),
                (Check.IN_THE_FUTURE, "2025-02-01"),
            ],
        )
        self.assertEqual(len(results.of(Check.MORE_SHARES_THAN_HELD)), 2)
        self.assertEqual(results.of(Check.DUPLICATE), ())
        self.assertEqual((results.count(Severity.ERROR), results.count(Severity.WARNING)), (3, 1))

    def test_today_is_the_day_of_the_document(self):
        document = load_document()
        early = replace(document, gui=replace(document.gui, today=date(2023, 6, 30)))

        self.assertTrue(calculate(early).of(Check.IN_THE_FUTURE))

    def test_a_transaction_that_moves_no_shares_is_not_booked(self):
        # nothing is counted for it, but its form is checked
        results = self.results(booking(Kind.SALE, "2024-01-10", shares=D(5), security=SECURITY, account=CASH))

        self.assertEqual([finding.check for finding in results.findings], [Check.MISSING_PART])


class ReferencesTest(unittest.TestCase):
    def test_only_a_reference_that_does_not_stand_for_one_transaction_is_found(self):
        first = replace(buy("2024-01-10", "1"), uuid="3f9a2c71-a", note="no reference")
        second = replace(buy("2024-01-11", "1"), uuid="3f9a2c71-b", note="as ppta-3f9a2c71a")
        third = replace(buy("2024-01-12", "1"), uuid="t3", note="ppta-3f9a2c71b, ppta-3f9a2c71 and ppta-00000000")
        transactions = [first, second, third]

        (finding,) = check_references(transactions, References(transactions))

        self.assertEqual((finding.check, finding.transaction), (Check.BROKEN_REFERENCE, third))
        self.assertEqual(
            [(reference.code, len(reference.transactions)) for reference in finding.references],
            [("ppta-3f9a2c71", 2), ("ppta-00000000", 0)],
        )


if __name__ == "__main__":
    unittest.main()
