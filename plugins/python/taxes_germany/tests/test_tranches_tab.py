"""The tab "Tranches", with the deliveries and transfers below them, and the windows above the page."""

import re
import unittest
from dataclasses import replace

from example import ETF, P, Q, example
from page_parts import (
    UNKNOWN,
    columns_of,
    figures_of,
    lines_of,
    remark_field,
    render,
    summaries_of,
    tab_of,
    table_after,
    text_lines_of,
    text_of,
    window_of,
)
from support import BUY, DELIVERY_IN, DELIVERY_OUT, SELL, booking, document, load_document

from parse import StatedPosition


# the class alone is also in the style sheet of the page
ERROR_NOTICE = 'class="pp-notice pp-notice-error"'


def shown_notices(tab: str):
    """The notices of a tab, without the hidden places that a script fills."""
    return [notice for notice in re.findall(r'<div class="pp-notice[^>]*>', tab) if " hidden" not in notice]

# of a tranche and of all tranches of a security, in the order of the columns
FIGURES = ["cost", "value", "changePercent", "deducted", "gain", "tax", "paid", "open", "expected"]


def tranches_of(file) -> str:
    return tab_of(render(file), "Tranches")


class TranchesTest(unittest.TestCase):
    def setUp(self):
        self.tab = tranches_of(example())

    def test_lists_what_each_securities_account_holds(self):
        self.assertEqual(
            summaries_of(self.tab)[:4],
            [
                "Depot P 1 security",
                "Example ETF 2 tranches \u00b7 90 shares \u00b7 Gain / loss \u2013 EUR",
                "Depot Q 1 security",
                "Example ETF 1 tranche \u00b7 30 shares \u00b7 Gain / loss \u2013 EUR",
            ],
        )
        self.assertIn("Last price 140.00 EUR on 05/20/2025", self.tab)

    def test_a_line_for_each_tranche_in_the_order_of_sale(self):
        table = table_after(self.tab, "Last price")

        # the longest word can be divided
        self.assertEqual(
            columns_of(table),
            ["Sold as", "Acquired", "Shares", "Purchase price per share (EUR)", "Purchase value (EUR)"]
            + ["Value now (EUR)", "Change in %"]
            + ["Vorab\u00adpauschale (EUR)", "Gain / loss (EUR)", "Tax if sold now (EUR)"]
            + ["Vorab\u00adpauschale tax paid (EUR)", "Vorab\u00adpauschale tax still open (EUR)"]
            # with the running year
            + ["Vorab\u00adpauschale tax expected for 2025 (EUR)", "", "Remark"],
        )
        self.assertEqual(
            [line[:4] for line in text_lines_of(table)],
            [["1", "03/10/2023", "40", "100.0000"], ["2", "09/12/2023", "50", "108.0000"]],
        )
        (footer,) = text_lines_of(table, "tfoot")
        self.assertEqual(footer[:4], ["Total", "", "90", ""])

    def test_a_place_for_each_figure(self):
        self.assertEqual(
            figures_of(table_after(self.tab, "Last price")),
            [(owner, name) for owner in ("P/S/1", "P/S/2", "P/S") for name in FIGURES],
        )
        # the tiles: of everything that is held
        tiles = self.tab[self.tab.index("pp-tiles") : self.tab.index("<details")]
        shown = ("value", "cost", "deducted", "gain", "paid", "open", "expected")
        self.assertEqual(figures_of(tiles), [("held", name) for name in shown])
        self.assertIn("Vorabpauschale tax expected for 2025 (EUR)", tiles)

    def test_a_button_for_the_window_of_each_tranche(self):
        self.assertEqual(
            re.findall(r'data-tax-tranche="([^"]*)">Details</button>', self.tab), ["P/S/1", "P/S/2", "Q/S/1"]
        )

    def test_a_remark_belongs_to_the_purchase(self):
        def remarks(*others):
            return re.findall(r'data-tax-remark="([^"]*)"', tranches_of(example(*others)))

        # some shares of the first purchase were moved to the other account
        self.assertEqual(remarks(), ["tranche/first", "tranche/second", "tranche/first"])
        # the second one is now the first in the order of sale
        sold = booking(SELL, "2025-05-21", "40", ETF, P, uuid="sold")
        self.assertEqual(remarks(sold), ["tranche/second", "tranche/first"])

        table = table_after(self.tab, "Last price")
        self.assertEqual(lines_of(table)[0][-1], remark_field("tranche/first", "Example ETF", "03/10/2023"))
        self.assertEqual(text_lines_of(table, "tfoot")[0][-2:], ["", ""])

    def test_the_type_stands_above_the_tranches(self):
        shown = (
            '<p class="pp-muted"><span data-tax-type-name="S"></span> \u00b7 Last price 140.00 EUR on 05/20/2025</p>'
        )
        self.assertEqual(self.tab.count(shown), 2)
        self.assertNotIn("<select", self.tab)

    def test_a_security_without_a_price(self):
        unpriced = replace(ETF, prices=())
        tab = tranches_of(document([booking(BUY, "2023-03-10", "100", unpriced, P, amount="10000")], "2025-06-01"))
        self.assertIn("No price known", tab)

    def test_everything_is_sold(self):
        bought = booking(BUY, "2023-03-10", "100", ETF, P, amount="10000")
        tab = tranches_of(document([bought, booking(SELL, "2024-03-10", "100", ETF, P)], "2025-06-01"))

        self.assertIn("No securities account holds shares after the last transaction.", tab)
        self.assertEqual((summaries_of(tab), figures_of(tab)), ([], []))


class FailedChecksTest(unittest.TestCase):
    """Above the tranches: that they do not add up. That they do is said by the tab "Checks" alone."""

    def setUp(self):
        self.document = load_document()

    def test_nothing_is_said_if_the_tranches_add_up(self):
        self.assertEqual(shown_notices(tranches_of(self.document)), [])

    def test_a_difference_to_portfolio_performance(self):
        statement = self.document.statement_of_assets
        (position,) = statement.positions
        other = replace(statement, positions=(StatedPosition(position.portfolio, position.security, 2),))
        tab = tranches_of(replace(self.document, statement_of_assets=other))

        self.assertEqual(shown_notices(tab), ["<div %s>" % ERROR_NOTICE])
        self.assertIn("0 of 3 transactions and 1 of 1 comparisons with Portfolio Performance differ", tab)

    def test_more_was_sold_than_there_was(self):
        sold = booking(SELL, "2024-12-01", "2", self.document.securities[0], self.document.portfolios[0])
        tab = tranches_of(replace(self.document, transactions=self.document.transactions + (sold,)))

        self.assertIn(ERROR_NOTICE, tab)
        self.assertIn("The tranches do not add up: 1 of 4 transactions and 1 of 1 comparisons", tab)

    def test_more_was_sold_than_there_was_and_nothing_to_compare_with(self):
        sold = booking(SELL, "2024-12-01", "2", self.document.securities[0], self.document.portfolios[0])
        transactions = self.document.transactions + (sold,)
        tab = tranches_of(replace(self.document, transactions=transactions, statement_of_assets=None))

        self.assertIn(ERROR_NOTICE, tab)
        self.assertIn("The tranches do not add up: 1 of 4 transactions and 0 of 0 comparisons", tab)

    def test_nothing_is_said_without_figures_to_compare_with(self):
        # the tab "Checks" says that there are none
        self.assertEqual(shown_notices(tranches_of(replace(self.document, statement_of_assets=None))), [])


class MovesTest(unittest.TestCase):
    """The deliveries and transfers whose shares can be described."""

    def test_nothing_without_such_a_transaction(self):
        tab = tranches_of(document([booking(BUY, "2023-03-10", "100", ETF, P, amount="10000")], "2025-06-01"))
        self.assertNotIn("Deliveries and transfers", tab)

    def test_a_delivery_can_come_from_an_outbound_one_or_from_an_earlier_purchase(self):
        out = [
            booking(DELIVERY_OUT, "2024-02-0%d" % day, str(day), ETF, P, uuid="out%d" % day) for day in (1, 2)
        ]
        arrived = booking(DELIVERY_IN, "2024-02-20", "2", ETF, Q, amount="200", uuid="in")
        tab = tranches_of(example(*out, arrived))
        table = table_after(tab, "Inbound deliveries")

        self.assertEqual(
            columns_of(table),
            ["Date", "Security", "Securities account", "Shares", "The shares", "Bought on"]
            + ["Purchase price per share (EUR)", "Vorabpauschale per share (EUR)"],
        )
        ((*what, choice, bought_on, cost, lump_sums),) = lines_of(table)
        self.assertEqual([text_of(cell) for cell in what], ["02/20/2024", "Example ETF", "Depot Q", "2"])

        self.assertIn('<select class="pp-select" data-tax-arrival="in"', choice)
        self.assertEqual(
            re.findall(r'<option value="([^"]*)">([^<]*)<', choice),
            [
                ("", "were bought on this day"),
                # the latest first
                ("out2", "came from Depot P, 02/02/2024 (2 shares)"),
                ("out1", "came from Depot P, 02/01/2024 (1 shares)"),
                ("earlier", "were bought earlier"),
            ],
        )
        # not after the delivery
        self.assertIn('<input type="date" max="2024-02-20" class="pp-input" data-part="on"', bought_on)
        self.assertIn('class="pp-input pp-number" data-part="cost"', cost)
        self.assertIn('class="pp-input pp-number" data-part="lump-sums"', lump_sums)

    def test_the_latest_is_on_top(self):
        others = [
            booking(DELIVERY_IN, "2024-02-20", "2", ETF, Q, amount="200", uuid="february"),
            booking(DELIVERY_IN, "2024-03-20", "2", ETF, Q, amount="200", uuid="march"),
            booking(DELIVERY_OUT, "2024-07-01", "3", ETF, P, uuid="july"),
        ]
        tab = tranches_of(example(*others))

        self.assertEqual(re.findall(r'data-tax-arrival="(\w+)"', tab), ["march", "february"])
        self.assertEqual(re.findall(r'data-tax-reset="(\w+)"', tab), ["july", "move"])

    def test_a_transfer_can_have_taken_other_shares(self):
        tab = tranches_of(example())

        self.assertEqual(
            summaries_of(tab)[4:],
            [
                "Deliveries and transfers",
                "06/10/2024 \u00b7 Securities transfer \u00b7 Example ETF \u00b7 Depot P \u2192 Depot Q "
                "\u00b7 60 shares",
            ],
        )
        table = table_after(tab, "Transfers and outbound deliveries")
        self.assertEqual(columns_of(table), ["Acquired", "Held before", "Taken", "Shares the bank took"])
        self.assertEqual(
            [line[:3] for line in text_lines_of(table)],
            [["03/10/2023", "100", "60"], ["09/12/2023", "50", "0"]],
        )
        self.assertEqual(
            re.findall(r'data-tax-departure="(\w+)" data-tax-purchase="(\w+)" data-tax-held="(\d+)"', table),
            [("move", "first", "100"), ("move", "second", "50")],
        )
        self.assertIn('data-tax-reset="move">Reset</button>', tab)


class WindowsTest(unittest.TestCase):
    """Each is made once and filled by its script."""

    def setUp(self):
        self.html = render(example())

    def places(self, name, part):
        window = window_of(self.html, name)
        values = window[window.index('data-tax-part="%s"' % part) :]
        return re.findall(r'<dt>([^<]*)</dt><dd><span data-part="(\w+)"></span></dd>', values[: values.index("</dl>")])

    def test_of_a_tranche(self):
        self.assertEqual(
            self.places("tranche", "tranche-values"),
            [
                ("Security", "security"),
                ("Securities account", "portfolio"),
                ("Acquired", "acquired"),
                ("By", "origin"),
                ("Shares", "shares"),
                ("Purchase price per share without fees", "price"),
                ("Purchase price per share with fees", "cost"),
                ("Vorabpauschale per share from before the file", "earlier"),
            ],
        )
        window = window_of(self.html, "tranche")
        self.assertEqual(
            columns_of(table_after(window, 'data-tax-part="tranche-years"')),
            ["Base rate of", "Held at its end in", "Months counted", "Virtual gain in", "Vorabpauschale (EUR)"]
            + ["Tax is paid in", "Tax owed (EUR)", "Tax paid (EUR)", "Still open (EUR)", "Payment"],
        )
        self.assertEqual(
            columns_of(table_after(window, 'data-tax-part="tranche-history"')),
            ["Date", "Transaction", "Securities account", "Shares", "Shares of the tranche afterwards"],
        )

    def test_of_a_payment(self):
        window = window_of(self.html, "payment")
        self.assertIn('<dl class="pp-key-values" data-tax-part="payment-values"></dl>', window)
        # what it was for, and the fields to add something
        self.assertIn('<div data-tax-part="payment-parts"></div>', window)
        self.assertEqual(re.findall(r'data-part="([\w-]+)"', window), ["choice", "amount", "add", "message"])

    def test_the_tables_have_no_line_until_then(self):
        windows = "".join(window_of(self.html, name) for name in ("tranche", "payment"))
        self.assertEqual((windows.count("<table"), windows.count("<tbody></tbody>")), (2, 2))
        self.assertNotIn(UNKNOWN, windows)


if __name__ == "__main__":
    unittest.main()
