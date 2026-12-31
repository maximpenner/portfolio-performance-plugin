"""The tab "Security Type": what each security is."""

import re
import unittest
from dataclasses import replace

from example import CASH, ETF, P, example
from page_parts import columns_of, lines_of, render, tab_of, table_after, text_of
from support import BUY, SELL, booking, document, load_document, security

from parse import TransactionKind as Kind

SHARE = security("T", "Example <AG>")


def tab(file) -> str:
    return tab_of(render(file), "Security Type")


class SecurityTypeTest(unittest.TestCase):
    def test_a_list_for_every_security_by_name(self):
        share = booking(BUY, "2023-04-01", "3", SHARE, P, amount="300", uuid="share", account=CASH)
        table = table_after(tab(example(share)), "Choose the type of each security")
        lines = lines_of(table)

        self.assertEqual(columns_of(table), ["Security", "Type"])
        self.assertEqual([text_of(line[0]) for line in lines], ["Example &lt;AG&gt;", "Example ETF"])
        self.assertEqual(re.findall(r'data-tax-type="([^"]*)"', table), ["T", "S"])
        self.assertIn('aria-label="Type: Example ETF"', lines[1][1])

    def test_an_equity_fund_until_another_type_is_chosen(self):
        shown = tab(example())

        self.assertEqual(
            re.findall(r'<option value="([^"]*)"( selected)?>([^<]*)</option>', shown),
            [
                # the first one stands there until another one is chosen
                ("equity", "", "Equity fund (30 % tax-free)"),
                ("mixed", "", "Mixed fund (15 % tax-free)"),
                ("real_estate", "", "Real estate fund (60 % tax-free)"),
                ("foreign_real_estate", "", "Foreign real estate fund (80 % tax-free)"),
                ("other", "", "Other fund (0 % tax-free)"),
                ("company_share", "", "Stock (no Vorabpauschale)"),
                ("not_a_fund", "", "Other security (no Vorabpauschale)"),
            ],
        )
        self.assertIn("Every security therefore counts as an equity fund until you choose another type.", shown)

    def test_also_for_one_that_was_sold_within_a_year(self):
        """It has no Vorabpauschale, but the tax on its sale depends on the type."""
        bookings = [booking(BUY, "2024-03-01", "5", ETF, P), booking(SELL, "2024-04-01", "5", ETF, P)]
        self.assertIn('data-tax-type="S"', tab(document(bookings, "2024-06-01")))

    def test_also_for_one_that_was_never_held(self):
        """The file has a dividend of it: the tax on that depends on the type."""
        dividend = booking(Kind.DIVIDEND, "2024-07-01", "10", SHARE, amount="8", account=CASH)
        self.assertEqual(re.findall(r'data-tax-type="([^"]*)"', tab(example(dividend))), ["T", "S"])

    def test_it_is_chosen_in_this_tab_only(self):
        html = render(example())
        self.assertEqual(len(re.findall(r"<select[^>]*data-tax-type=", html)), 1)

    def test_without_transactions(self):
        shown = tab(replace(load_document(), transactions=()))
        self.assertEqual(text_of(shown), "The file has no transactions with securities.")


if __name__ == "__main__":
    unittest.main()
