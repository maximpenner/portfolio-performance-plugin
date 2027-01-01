"""Checks the stories against themselves, without Portfolio Performance."""

import re
import sys
import unittest
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Dict, Tuple

# testfiles_pp/tests/test_stories.py
TESTFILES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTFILES))
sys.path.insert(0, str(TESTFILES.parent / "plugins" / "python" / "taxes_germany" / "tests"))

import loss_pots_example  # noqa: E402
from scenarios import all_stories, loss_pots  # noqa: E402
from writer import Story, to_expectation, to_xml  # noqa: E402
from writer.story import Kind  # noqa: E402


# capital gains tax with the solidarity surcharge
TAX_RATE = Decimal("0.26375")

# the names under which a transaction is written in full, depending on where it stands first
TRANSACTION_ELEMENTS = (
    "account-transaction",
    "portfolio-transaction",
    "accountTransaction",
    "portfolioTransaction",
    "transactionFrom",
    "transactionTo",
)


def booked_shares(story: Story) -> Dict[Tuple[str, str], Decimal]:
    """The shares of each security in each securities account, simply added and subtracted."""
    shares: Dict[Tuple[str, str], Decimal] = defaultdict(Decimal)
    for booking in story.bookings:
        if booking.depot is None or booking.security is None:
            continue
        key = (booking.depot.name, booking.security.name)
        if booking.kind in (Kind.PURCHASE, Kind.INBOUND_DELIVERY):
            shares[key] += booking.shares
        else:
            shares[key] -= booking.shares
        if booking.target is not None:
            shares[(booking.target.name, booking.security.name)] += booking.shares
    return {key: value for key, value in shares.items() if value}


class StoriesTest(unittest.TestCase):
    def setUp(self):
        self.stories = all_stories()

    def test_file_names_are_unique(self):
        names = [story.file_name for story in self.stories]

        self.assertEqual(len(names), len(set(names)))

    def test_expected_tranches_add_up_to_the_shares_booked(self):
        for story in self.stories:
            if story.failing_steps:
                # more is sold than held: the tranches cannot add up
                continue
            expected = {key: sum(tranche.shares for tranche in tranches) for key, tranches in story.tranches.items()}

            self.assertEqual(expected, booked_shares(story), story.file_name)

    def test_expected_tranches_are_in_the_order_of_their_purchase(self):
        for story in self.stories:
            for key, tranches in story.tranches.items():
                days = [tranche.acquired for tranche in tranches]

                self.assertEqual(days, sorted(days), "%s, %s" % (story.file_name, key))

    def test_every_position_of_a_possible_file_has_several_tranches(self):
        for story in self.stories:
            if story.failing_steps:
                continue
            for key, tranches in story.tranches.items():
                self.assertGreater(len(tranches), 1, "%s, %s" % (story.file_name, key))

    def test_nothing_is_dated_after_the_stories_were_written(self):
        # Portfolio Performance counts the shares of today; a booking in the future would not be in them
        for story in self.stories:
            self.assertLess(max(booking.when for booking in story.bookings).year, 2027, story.file_name)


class SaleTaxesTest(unittest.TestCase):
    """What is told about the tax on the sales: nothing is forgotten, and it fits the bookings."""

    def setUp(self):
        self.stories = [story for story in all_stories() if story.sale_taxes]
        self.assertTrue(self.stories)

    def test_every_sale_is_told_once(self):
        for story in self.stories:
            booked = [
                (booking.depot.name, booking.when.date()) for booking in story.bookings if booking.kind is Kind.SALE
            ]
            self.assertEqual(sorted((told.bank, told.sale) for told in story.sale_taxes), sorted(booked))

    def test_what_is_paid_is_what_was_booked_and_entered(self):
        for story in self.stories:
            paid = {(told.bank, told.sale): Decimal(0) for told in story.sale_taxes}
            for booking in story.bookings:
                if booking.kind is Kind.SALE:
                    paid[booking.depot.name, booking.when.date()] += booking.tax
            for entered in story.entered_payments:
                paid[entered.bank, entered.sale] += entered.part

            for told in story.sale_taxes:
                self.assertEqual(told.paid, paid[told.bank, told.sale], told)
                self.assertEqual(told.open, 0 if told.status == "paid" else told.tax - told.paid, told)

    def test_no_payment_is_used_up_twice(self):
        for story in self.stories:
            left = {}
            for booking in story.bookings:
                if booking.kind in (Kind.REMOVAL, Kind.TAX, Kind.TAX_REFUND):
                    self.assertNotIn(booking.when.date(), left)
                    left[booking.when.date()] = booking.amount * (-1 if booking.kind is Kind.TAX_REFUND else 1)
            for entered in story.entered_payments:
                before = left[entered.payment]
                left[entered.payment] -= entered.part
                self.assertGreaterEqual(left[entered.payment] * before, 0, entered)

    def test_the_tax_of_the_sales_is_a_part_of_the_one_of_the_year(self):
        """The rest is the one on dividends and on the Vorabpauschale, which is never below zero."""
        for story in self.stories:
            for year in story.loss_years:
                told = [one for one in story.sale_taxes if (one.bank, one.sale.year) == (year.bank, year.year)]
                # each tax is rounded to a cent; an exemption order lowers it
                most = year.taxed * TAX_RATE + len(told) * Decimal("0.005")
                self.assertLessEqual(sum(one.tax for one in told), most, year)


class LossPotsTest(unittest.TestCase):
    """The example in the document about the loss pots is told twice: here, and for the tests of the plugin."""

    # the banks as the tests of the plugin name them
    BANKS = {"First Bank": "FIRST", "Second Bank": "SECOND", "Bank Abroad": "ABROAD"}

    def setUp(self):
        self.story = loss_pots.story()

    def test_the_same_was_booked(self):
        told = [
            (
                booking.kind.value,
                booking.when,
                booking.shares,
                booking.security.name,
                booking.depot and self.BANKS[booking.depot.name],
                booking.amount,
            )
            for booking in self.story.bookings
            if booking.kind is not Kind.DEPOSIT
        ]
        tested = [
            (
                booking.kind.value,
                booking.date_time,
                booking.shares,
                booking.security.name,
                booking.portfolio and booking.portfolio.uuid,
                booking.amount.amount,
            )
            for booking in loss_pots_example.BOOKINGS
        ]
        self.assertEqual(told, tested)

    def test_the_vorabpauschale_has_the_same_prices(self):
        sigma = loss_pots_example.SIGMA
        told = dict(self.story.quotes[sigma.name])
        self.assertEqual([told[quote.date] for quote in sigma.prices], [quote.value for quote in sigma.prices])

    def test_the_same_is_entered(self):
        names = {booking.security.uuid: booking.security.name for booking in loss_pots_example.BOOKINGS}
        entered = loss_pots_example.ENTERED

        self.assertEqual(
            {name: "company_share" for name in self.story.company_shares},
            {names[uuid]: kind for uuid, kind in entered["fundTypes"].items()},
        )
        self.assertEqual({self.BANKS[name]: True for name in self.story.abroad}, entered["abroad"])

        told = {}
        for losses in self.story.entered_losses:
            of_year = "%d/%s" % (losses.year, self.BANKS[losses.bank])
            fields = {
                "company": losses.company_at_start, "other": losses.other_at_start, "external": losses.external
            }  # fmt: skip
            told[of_year] = {name: amount for name, amount in fields.items() if amount is not None}
        self.assertEqual(told, entered["lossPots"])

    def test_the_same_comes_out(self):
        told = defaultdict(dict)
        for year in self.story.loss_years:
            figures = tuple(float(figure) for name, figure in vars(year).items() if name not in ("bank", "year"))
            told[self.BANKS[year.bank]][year.year] = figures
        self.assertEqual(told, loss_pots_example.YEARS)


class XmlTest(unittest.TestCase):
    def setUp(self):
        self.stories = all_stories()

    def test_the_same_story_gives_the_same_file(self):
        for story in self.stories:
            self.assertEqual(to_xml(story), to_xml(story))

    def test_every_reference_leads_to_an_object(self):
        for story in self.stories:
            xml = to_xml(story)
            ids = re.findall(r' id="(\d+)"', xml)

            self.assertEqual(len(ids), len(set(ids)), story.file_name)
            self.assertLessEqual(set(re.findall(r' reference="(\d+)"', xml)), set(ids), story.file_name)

    def test_every_booking_is_in_the_file(self):
        for story in self.stories:
            xml = to_xml(story)
            # a purchase or sale is written on two sides, a transfer too
            two_sided = sum(
                1 for booking in story.bookings if booking.kind in (Kind.PURCHASE, Kind.SALE, Kind.SECURITY_TRANSFER)
            )
            written = len(re.findall(r"<(?:%s) id=" % "|".join(TRANSACTION_ELEMENTS), xml))

            self.assertEqual(written, len(story.bookings) + two_sided, story.file_name)

    def test_expectation_lists_every_booking(self):
        for story in self.stories:
            self.assertEqual(len(to_expectation(story)["bookings"]), len(story.bookings))


if __name__ == "__main__":
    unittest.main()
