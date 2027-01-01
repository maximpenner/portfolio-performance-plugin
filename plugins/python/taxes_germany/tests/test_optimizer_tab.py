"""The tab "Sale Optimizer". The best sale is found in the page: here are its fields and the places for the results."""

import re
import unittest
from dataclasses import replace

from example import CASH, ETF, P, Q, example
from page_parts import UNKNOWN, columns_of, lines_of, render, tab_of, table_after, text_of
from support import BUY, SELL, booking, document, portfolio, security

SHARE = replace(security("T", "Example <AG>"), isin="DE0000000001")

AMOUNTS = ["proceeds", "deducted", "gain", "taxable"]


def tab(file) -> str:
    return tab_of(render(file), "Sale Optimizer")


class FieldsTest(unittest.TestCase):
    def setUp(self):
        self.tab = tab(example())

    def test_a_choice_for_each_securities_account_that_holds_shares(self):
        self.assertIn(
            '<select class="pp-select" id="tax-sale-portfolio" data-sale="portfolio">'
            '<option value="P">Depot P</option><option value="Q">Depot Q</option></select>',
            self.tab,
        )
        # everything Q has is sold
        sold = tab(example(booking(SELL, "2025-05-21", "30", ETF, Q, amount="4200", uuid="rest")))
        self.assertNotIn('<option value="Q">Depot Q</option></select>', sold)

    def test_the_cash_in_the_currency_of_the_file(self):
        self.assertIn(
            '<input type="text" value="" class="pp-input pp-number" id="tax-sale-cash" data-sale="cash"> EUR', self.tab
        )

    def test_the_tax_rate_is_named_and_entered_elsewhere(self):
        named = "What is left after the exemption order is taxed with <span data-tax-rate>\u2013</span>."
        self.assertIn(named, self.tab)
        self.assertEqual(
            re.findall(r'<label for="[^"]*">([^<]*)</label>', self.tab),
            ["Securities account", "Cash needed", "Exemption order for 2025", "Market change", "Shares sold"],
        )

    def test_the_exemption_order_of_the_bank_is_the_one_of_its_tab(self):
        """It is shown, and not entered here."""
        self.assertIn('<span id="tax-sale-order"><span data-sale="orderOfYear">\u2013</span></span>', self.tab)
        self.assertIn(
            "The amount of this bank in the tab \u201cExemption Order\u201d. For a bank abroad it is the amount of"
            " all banks abroad together. The sale uses what is left of it.",
            self.tab,
        )
        self.assertEqual(re.findall(r'<input[^>]*data-sale="(\w+)"', self.tab.split("<details")[0]), ["cash", "market"])

    def test_the_market_moves_by_80_percent_up_and_down(self):
        self.assertIn(
            '<input type="range" min="-80" max="80" step="1" value="0" class="pp-slider" id="tax-sale-market" '
            'data-sale="market">',
            self.tab,
        )
        self.assertIn('data-sale="reset-market">Reset</button>', self.tab)

    def test_whole_shares_are_not_asked_for_at_first(self):
        self.assertIn('data-sale="whole" aria-pressed="false">Whole shares only</button>', self.tab)


class SecuritiesTest(unittest.TestCase):
    """A line for each security, with its type and its price."""

    def setUp(self):
        others = (
            booking(BUY, "2023-04-01", "3", SHARE, P, amount="300", uuid="company"),
            booking(BUY, "2023-04-02", "3", SHARE, Q, amount="300", uuid="also there", account=CASH),
        )
        self.tab = tab(example(*others))
        self.table = table_after(self.tab, "Price of single securities<")

    def test_one_that_is_held_in_two_accounts_is_listed_once(self):
        self.assertEqual(re.findall(r'data-sale-security="([^"]*)"', self.table), ["T", "S"])

    def test_the_last_known_price_with_its_day(self):
        (share, fund) = lines_of(self.table)

        self.assertEqual(fund[1], '140.00 EUR<div class="pp-muted">05/20/2025</div>')
        self.assertEqual(share[1], UNKNOWN)

    def test_the_type_stands_below_the_name(self):
        (share, _) = lines_of(self.table)

        self.assertIn('Example &lt;AG&gt;', share[0])
        self.assertIn('<div class="pp-muted"><span data-tax-type-name="T"></span></div>', share[0])

    def test_a_field_for_its_change_and_a_place_for_each_figure(self):
        self.assertEqual(
            columns_of(self.table),
            ["Security", "Last known price", "Change in %", "Simulated price", "Value", "Gain / loss"],
        )
        for uuid, line in zip(("T", "S"), lines_of(self.table)):
            self.assertIn('data-sale="change" data-sale-security="%s"' % uuid, line[2])
            self.assertIn('data-sale="reset-change">Reset</button>', line[2])
            self.assertEqual(
                re.findall(r'data-sale-row="([^"]*)" data-sale="([^"]*)"', "".join(line[3:])),
                [(uuid, name) for name in ("price", "value", "gain")],
            )


class ResultTest(unittest.TestCase):
    def setUp(self):
        self.tab = tab(example())

    def test_has_a_place_for_each_figure_of_the_sale(self):
        self.assertEqual(
            re.findall(r'<span data-sale="([^"]*)">\u2013</span>', self.tab),
            # the exemption order of the bank, the tiles, then the line below each of the two tables
            ["orderOfYear", "paidOut", "proceeds", "gain", "taxable", "tax", "company", "other", "order"]
            + AMOUNTS * 2,
        )

    def test_says_what_the_losses_are_set_off_against(self):
        self.assertIn("against the losses in the tab \u201cLoss Pots\u201d, and against what", self.tab)
        for name, left in (("company", "Stock losses"), ("other", "Other losses"), ("order", "Exemption order")):
            tile = '%s afterwards</div><div class="pp-tile-value"><span data-sale="%s">' % (left, name)
            self.assertIn(tile, self.tab)

    def test_the_tables_have_no_line_until_the_script_writes_them(self):
        amounts = ["Sold for", "Vorabpauschale", "Gain / loss", "Taxable"]
        sold = ["Security", "Sold as", "Acquired", "Purchase price per share", "Shares sold", "Shares left"]
        headings = {
            "securities": ["Security", "Shares to sell", "Shares held", "Simulated price"] + amounts,
            "tranches": sold + amounts,
        }
        for name, columns in headings.items():
            table = table_after(self.tab, '<div data-sale="%s">' % name)

            self.assertEqual((columns_of(table), lines_of(table)), (columns, []), name)
            (footer,) = lines_of(table, "tfoot")
            self.assertEqual((len(footer), footer[0]), (len(columns), "Total"), name)

    def test_what_is_said_about_a_sale_is_not_shown_until_there_is_one(self):
        self.assertIn('<div class="pp-notice pp-notice-warning" data-sale="warning" hidden></div>', self.tab)
        self.assertIn('<div class="pp-notice pp-notice-info" data-sale="verdict" hidden></div>', self.tab)

    def test_says_that_the_oldest_shares_are_always_sold_first(self):
        self.assertIn("The oldest shares of a security are always sold first (FIFO).", self.tab)
        self.assertIn(">Which tranches this takes, the oldest first</h2>", self.tab)

    def test_nothing_to_sell(self):
        bought = booking(BUY, "2023-01-10", "10", ETF, portfolio("R"), amount="1000")
        sold = booking(SELL, "2023-06-01", "10", ETF, portfolio("R"))

        for transactions, text in (
            ((), "The file has no transactions with securities."),
            ((bought, sold), "No securities account holds shares after the last transaction."),
        ):
            shown = tab(document(transactions, "2025-06-01"))
            self.assertEqual(text_of(shown), text)
            self.assertNotIn("tax-optimizer", shown)


if __name__ == "__main__":
    unittest.main()
