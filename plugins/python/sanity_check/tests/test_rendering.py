import re
import unittest
from dataclasses import replace
from decimal import Decimal as D

from support import (
    CASH,
    DEPOT,
    DOLLARS,
    OTHER_DEPOT,
    SAVINGS,
    SECURITY,
    Kind,
    booking,
    buy,
    dividend,
    fee,
    load_document,
    sell,
    transfer,
)

from parse import Money
from render import Formatter

from calculating import Check, Part, Severity, calculate
from rendering import labels, render_page
from rendering.findings import what_is_wrong


def content_of(html: str) -> str:
    """What the plugin put into the page, without the styles before it and the scripts of the elements after it."""
    return html[html.index("<body>") : html.index("<script>")]


def render(*transactions) -> str:
    document = replace(load_document(), transactions=transactions)
    return content_of(render_page(calculate(document), document.gui))


def tiles_of(html: str) -> dict:
    found = re.findall(r'<div class="pp-tile-label">(.*?)</div><div class="pp-tile-value">(.*?)</div>', html)
    return {label: re.sub(r"<[^>]+>", "", value) for label, value in found}


def rows_of(table: str) -> list:
    """The cells of every row of the body of a table, as text."""
    body = table[table.index("<tbody>") : table.index("</tbody>")]
    return [
        [re.sub(r"<[^>]+>", "", cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row)]
        for row in re.findall(r"<tr>(.*?)</tr>", body)
    ]


class LabelsTest(unittest.TestCase):
    def test_every_check_has_a_title_and_a_meaning(self):
        self.assertEqual(set(labels.CHECK_TITLES), set(Check))
        self.assertEqual(set(labels.CHECK_MEANINGS), set(Check))
        self.assertEqual(len(set(labels.CHECK_TITLES.values())), len(Check))

    def test_every_part_and_kind_has_a_name(self):
        self.assertEqual(set(labels.PART_LABELS), set(Part))
        self.assertEqual(set(labels.SEVERITY_LABELS), set(Severity))


def sections_of(html: str) -> list:
    """Every section: whether it is open, and its line as text."""
    found = re.findall(r'<details class="pp-section"( open)?><summary>(.*?)</summary>', html)
    return [(bool(is_open), re.sub(r"<[^>]+>", "", summary)) for is_open, summary in found]


class PageTest(unittest.TestCase):
    def test_a_file_with_nothing_wrong(self):
        document = load_document()
        html = content_of(render_page(calculate(document), document.gui))

        self.assertEqual(tiles_of(html), {"Transactions checked": "9", "Errors": "0", "Warnings": "0"})
        self.assertIn('<div class="pp-notice pp-notice-info">No problems found', html)
        self.assertNotIn("<table", html)
        # no error, so nothing stands out
        self.assertNotIn("pp-negative", html)

    def test_a_file_without_transactions_says_so(self):
        self.assertEqual(render(), '<body><p class="pp-muted">The file has no transactions.</p>')

    def test_every_check_is_a_closed_section_also_if_it_found_nothing(self):
        document = load_document()
        html = content_of(render_page(calculate(document), document.gui))

        lines = ["%s nothing found %s" % (labels.CHECK_TITLES[c], labels.SEVERITY_LABELS[c.severity]) for c in Check]
        self.assertEqual(sections_of(html), [(False, line) for line in lines])
        self.assertEqual(lines[0], "Something is missing nothing found Error")
        for check in Check:
            self.assertIn('<p class="pp-muted">%s</p>' % labels.CHECK_MEANINGS[check], html)

    def test_the_checks_that_found_something_come_first(self):
        html = render(buy("2024-01-10", "10"), sell("2024-02-01", "15"), buy("2025-06-01", "1"))

        sections = sections_of(html)
        self.assertEqual(
            sections[:3],
            [
                (False, "More shares leave than are held 1 Error"),
                (False, "In the future 1 Warning"),
                (False, "Something is missing nothing found Error"),
            ],
        )
        self.assertEqual(len(sections), len(Check))
        self.assertEqual(html.count('<span class="pp-chip">1</span>'), 2)

    def test_the_figures_at_the_top(self):
        html = render(buy("2024-01-10", "10"), sell("2024-02-01", "15"), buy("2025-06-01", "1"))

        self.assertEqual(tiles_of(html), {"Transactions checked": "3", "Errors": "1", "Warnings": "1"})
        self.assertIn('<div class="pp-tile-value"><span class="pp-negative">1</span></div>', html)
        self.assertNotIn("No problems found", html)

    def test_a_warning_does_not_stand_out_like_an_error(self):
        html = render(buy("2024-01-10", "10"), buy("2025-06-01", "1"))

        self.assertEqual(tiles_of(html), {"Transactions checked": "2", "Errors": "0", "Warnings": "1"})
        self.assertNotIn("pp-negative", html)

    def test_the_transactions_of_a_finding_are_a_table_that_can_be_sorted(self):
        sale = replace(sell("2024-02-01", "15", amount="1650"), uuid="7d1a52c6-0c1f")
        html = render(buy("2024-01-10", "10"), sale)

        self.assertEqual(html.count("<table"), 1)
        self.assertEqual(html.count('<table class="pp-table pp-sortable">'), 1)
        self.assertEqual(
            re.findall(r"<th(?: [^>]*)?>(.*?)</th>", html[: html.index("</thead>")]),
            [
                "Date",
                "Type",
                "Security",
                "What is wrong",
                "Shares",
                "Amount",
                "Securities account",
                "Cash account",
                "Reference",
            ],
        )
        self.assertEqual(
            rows_of(html),
            [
                [
                    "02/01/2024",
                    "Sell",
                    "Example ETF",
                    "The securities account Depot P holds only 10; 5 are missing.",
                    "15",
                    "1,650.00 EUR",
                    "Depot P",
                    "Cash",
                    "ppta-7d1a52c6",
                ]
            ],
        )
        self.assertIn('data-sort="2024-02-01T00:00:00"', html)
        self.assertIn('class="pp-copy" title="Click to copy">ppta-7d1a52c6</button>', html)
        # the table belongs to the section of its check
        section = html[html.index("More shares leave than are held") : html.index("Something is missing")]
        self.assertIn("<table", section)

    def test_the_latest_transaction_of_a_check_is_on_top(self):
        html = render(sell("2024-02-01", "1"), sell("2024-05-01", "1"), sell("2024-03-01", "1"))

        self.assertEqual([row[0] for row in rows_of(html)], ["05/01/2024", "03/01/2024", "02/01/2024"])

    def test_text_of_the_file_is_escaped(self):
        risky = replace(SECURITY, name="<b>Bold</b> & Co")
        html = render(sell("2024-02-01", "1", of=risky))

        self.assertIn("&lt;b&gt;Bold&lt;/b&gt; &amp; Co", html)
        self.assertNotIn("<b>Bold", html)


class WordingTest(unittest.TestCase):
    """What stands in the column "What is wrong", for every check."""

    def setUp(self):
        self.document = load_document()

    def wrong(self, *transactions) -> list:
        results = calculate(replace(self.document, transactions=transactions))
        formatter = Formatter(self.document.gui.format)
        return [what_is_wrong(finding, formatter, "12/31/2024") for finding in results.findings]

    def test_missing_and_unknown_parts(self):
        self.assertEqual(
            self.wrong(booking(Kind.PURCHASE, "2024-01-10")),
            ["Missing: security, shares, securities account, cash account."],
        )
        self.assertEqual(
            self.wrong(replace(transfer("2024-01-10", "1", DEPOT, None), dangling=("target_portfolio",)))[0],
            "Not in the file: securities account it leads to.",
        )

    def test_same_account_and_below_zero(self):
        self.assertEqual(
            self.wrong(booking(Kind.CASH_TRANSFER, "2024-01-10", account=CASH, target_account=CASH)),
            ["From and to the same cash account."],
        )
        self.assertEqual(
            self.wrong(replace(booking(Kind.FEE, "2024-01-10", "-1", account=CASH), units=(fee("-1"),))),
            ["Below zero: amount, fee, tax or gross value."],
        )

    def test_currencies(self):
        sent = booking(Kind.CASH_TRANSFER, "2024-01-10", currency="USD", account=CASH, target_account=SAVINGS)

        self.assertEqual(
            self.wrong(sent),
            [
                "The amount is in USD, the cash account Cash in EUR. "
                "What arrives is in USD, the cash account Savings in EUR."
            ],
        )
        self.assertEqual(
            self.wrong(replace(sent, account=DOLLARS, target_amount=Money(D(90), "CHF"))),
            ["What arrives is in CHF, the cash account Savings in EUR."],
        )

    def test_costs_and_shares(self):
        self.assertEqual(
            self.wrong(replace(buy("2024-01-10", "1", amount="1000"), units=(fee("1234.5"),))),
            ["Fees and taxes are 1,234.50 EUR."],
        )
        self.assertEqual(
            self.wrong(buy("2024-01-10", "1.5"), transfer("2024-02-01", "2", DEPOT, OTHER_DEPOT)),
            ["The securities account Depot P holds only 1.5; 0.5 are missing."],
        )

    def test_warnings(self):
        self.assertEqual(self.wrong(dividend("2024-01-10")), ["No shares of this security had arrived by this day."])
        self.assertEqual(
            self.wrong(buy("2024-01-10", "1"), buy("2024-01-10", "1")), ["2 transactions are the same."] * 2
        )
        self.assertEqual(self.wrong(buy("2025-01-01", "1")), ["After today, 12/31/2024."])
        self.assertEqual(self.wrong(booking(Kind.DEPOSIT, "2024-01-10", "0", account=CASH)), ["The amount is zero."])

    def test_references(self):
        broken = replace(buy("2024-01-10", "1"), uuid="3f9a2c71-a", note="ppta-00000000, ppta-3f9a2c71")
        self.assertEqual(
            self.wrong(broken, replace(buy("2024-01-11", "1"), uuid="3f9a2c71-b")),
            ["ppta-00000000: there is no such transaction. ppta-3f9a2c71 fits 2 transactions."],
        )

    def test_the_page_writes_today_the_way_portfolio_performance_does(self):
        html = render(buy("2025-01-01", "1"))

        self.assertIn("After today, 12/31/2024.", html)


if __name__ == "__main__":
    unittest.main()
