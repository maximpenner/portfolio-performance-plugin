import json
import re
import unittest
from dataclasses import replace

from support import booking, load_document

from parse import Format
from parse import TransactionKind as Kind

from calculating import calculate
from calculating.listing import calculate_listing
from rendering import render_page


def render(document) -> str:
    return render_page(calculate(document), document.gui)


def content_of(html: str) -> str:
    """What the plugin put into the page, without the styles before it and the scripts of the elements after it."""
    return html[html.index("<body>") : html.index("<script>")]


def timeline_text(html: str) -> str:
    """The data of the timeline, as it is written in the page."""
    block = re.search(r'<pp-timeline><script type="application/json">(.*?)</script></pp-timeline>', html, re.DOTALL)
    return block.group(1)


def timeline_of(html: str) -> dict:
    return json.loads(timeline_text(html))


def rows_of(html: str) -> list:
    """The cells of every row in the body of the table, as text with its escapes."""
    body = html[html.index("<tbody>") : html.index("</tbody>")]
    rows = re.findall(r"<tr>(.*?)</tr>", body, re.DOTALL)
    return [re.findall(r"<td(?: [^>]*)?>(.*?)</td>", row, re.DOTALL) for row in rows]


def sort_values_of(html: str) -> list:
    """What every cell of the body of the table is sorted by; None for a cell that is sorted by its text."""
    body = html[html.index("<tbody>") : html.index("</tbody>")]
    rows = re.findall(r"<tr>(.*?)</tr>", body, re.DOTALL)
    cells = [re.findall(r"<td((?: [^>]*)?)>", row) for row in rows]
    return [[(re.findall(r'data-sort="([^"]*)"', cell) or [None])[0] for cell in row] for row in cells]


def copy_button(text: str) -> str:
    return '<button type="button" class="pp-copy" title="Click to copy">%s</button>' % text


class PageTest(unittest.TestCase):
    def setUp(self):
        self.html = render(load_document())

    def test_has_two_tabs(self):
        self.assertEqual(re.findall(r'<pp-tab label="([^"]*)"', content_of(self.html)), ["Timeline", "Table"])

    def test_a_file_without_transactions_says_so(self):
        html = render(replace(load_document(), transactions=()))

        self.assertEqual(content_of(html), '<body><p class="pp-muted">The file has no transactions.</p>')

    def test_text_of_the_file_is_escaped(self):
        # the sample has "<AG>" in the name of its security and a note that ends a script
        self.assertNotIn("<AG>", self.html)
        self.assertNotIn("<b>fee</b>", self.html)


class TimelineTabTest(unittest.TestCase):
    def setUp(self):
        self.html = render(load_document())
        self.timeline = timeline_of(self.html)

    def test_tiles_count_the_transactions(self):
        self.assertEqual(
            re.findall(r'<div class="pp-tile-value">(.*?)</div>', self.html), ["9", "01/02/2023", "08/01/2024"]
        )

    def test_has_every_transaction_also_without_a_security(self):
        self.assertEqual(
            [item["id"] for item in self.timeline["items"]], ["t1", "t3", "t4", "t6", "t7", "t9", "t10", "t11", "t12"]
        )

    def test_has_a_row_for_each_type_that_occurs(self):
        self.assertEqual(
            [group["label"] for group in self.timeline["groups"]],
            [
                "Buy",
                "Sell",
                "Dividend",
                "Interest",
                "Deposit",
                "Fees",
                "Tax refund",
                "Cash transfer",
                "Delivery (inbound)",
            ],
        )

    def test_every_entry_is_in_the_row_of_its_own_type(self):
        rows = {group["id"]: group["label"] for group in self.timeline["groups"]}

        self.assertEqual(
            [rows[item["group"]] for item in self.timeline["items"]],
            [
                "Deposit",
                "Buy",
                "Dividend",
                "Sell",
                "Cash transfer",
                "Fees",
                "Tax refund",
                "Interest",
                "Delivery (inbound)",
            ],
        )

    def test_transfers_and_deliveries_are_four_rows(self):
        kinds = (Kind.OUTBOUND_DELIVERY, Kind.INBOUND_DELIVERY, Kind.SECURITY_TRANSFER, Kind.CASH_TRANSFER)
        listing = calculate_listing(booking(kind, "2024-01-01") for kind in kinds)
        timeline = timeline_of(render_page(listing, load_document().gui))

        self.assertEqual(
            [group["label"] for group in timeline["groups"]],
            ["Cash transfer", "Securities transfer", "Delivery (inbound)", "Delivery (outbound)"],
        )

    def test_an_entry_is_named_after_its_security_or_its_account(self):
        items = {item["id"]: item for item in self.timeline["items"]}

        self.assertEqual(items["t3"]["label"], "Example <AG>")
        self.assertEqual(items["t3"]["title"], "Buy \u00b7 Example <AG>")
        self.assertEqual(items["t1"]["label"], "Cash EUR")
        self.assertEqual(items["t1"]["title"], "Deposit \u00b7 Cash EUR")

    def test_details_leave_out_what_a_transaction_does_not_have(self):
        items = {item["id"]: item for item in self.timeline["items"]}

        self.assertEqual(
            items["t1"]["details"],
            [
                ["Type", "Deposit"],
                ["Date", "01/02/2023"],
                ["Cash account", "Cash EUR"],
                ["Amount", "1,000.00 EUR"],
                # the third entry makes it a button that copies
                ["Reference", "ppta-t1", "copy"],
            ],
        )
        self.assertEqual(
            items["t7"]["details"],
            [
                ["Type", "Cash transfer"],
                ["Date", "03/01/2024"],
                ["Cash account", "Cash EUR"],
                ["To cash account", "Cash USD"],
                ["Amount", "100.00 EUR"],
                ["Amount received", "108.00 USD"],
                ["Reference", "ppta-t7", "copy"],
            ],
        )
        self.assertIn(["Fees", "5.00 EUR"], items["t6"]["details"])
        self.assertIn(["Taxes", "7.00 EUR"], items["t6"]["details"])
        self.assertIn(["Ex-date", "05/30/2023"], items["t4"]["details"])

    def test_data_survives_hostile_text(self):
        # the note that ends a script is written without "<"
        self.assertNotIn("<", timeline_text(self.html))

        fee = next(item for item in self.timeline["items"] if item["id"] == "t9")
        self.assertIn(["Note", "Custody </script><b>fee</b>"], fee["details"])


class TableTabTest(unittest.TestCase):
    def setUp(self):
        self.html = render(load_document())
        self.rows = rows_of(self.html)

    def test_columns(self):
        head = self.html[self.html.index("<thead>") : self.html.index("</thead>")]

        self.assertEqual(
            re.findall(r"<th(?: [^>]*)?>(.*?)</th>", head),
            [
                "Date",
                "Type",
                "Security",
                "Shares",
                "Amount",
                "Fees",
                "Taxes",
                "Securities account",
                "Cash account",
                "Note",
                "Reference",
            ],
        )
        # the figures are right-aligned
        self.assertEqual(len(re.findall(r'<th class="pp-number">', head)), 4)

    def test_has_a_row_for_every_transaction_latest_first(self):
        self.assertEqual(len(self.rows), 9)
        self.assertEqual([row[0] for row in self.rows][-2:], ["01/10/2023", "01/02/2023"])
        self.assertEqual(self.rows[0][0], "08/01/2024")

    def test_row_of_a_sale(self):
        # at 9:30; 5 fees and 7 taxes are part of the 588
        self.assertEqual(
            self.rows[5],
            [
                "02/01/2024 09:30",
                "Sell",
                "Example &lt;AG&gt;",
                "10",
                "588.00 EUR",
                "5.00 EUR",
                "7.00 EUR",
                "Depot",
                "Cash EUR",
                "",
                copy_button("ppta-t6"),
            ],
        )

    def test_the_table_can_be_sorted(self):
        # the script of the elements names such a table too, so only what the plugin wrote is looked at
        self.assertIn('<table class="pp-table pp-sortable">', content_of(self.html))

    def test_dates_and_figures_carry_what_they_are_sorted_by(self):
        # the sale: date, shares, amount, fees and taxes; the names are sorted by their text
        self.assertEqual(
            sort_values_of(self.html)[5],
            ["2024-02-01T09:30:00", None, None, "10", "588", "5", "7", None, None, None, None],
        )

    def test_an_empty_cell_is_sorted_as_empty(self):
        # the deposit has no shares, fees or taxes
        self.assertEqual(
            sort_values_of(self.html)[8],
            ["2023-01-02T00:00:00", None, None, None, "1000", None, None, None, None, None, None],
        )

    def test_row_of_a_deposit_has_empty_cells(self):
        self.assertEqual(
            self.rows[8],
            [
                "01/02/2023",
                "Deposit",
                "",
                "",
                "1,000.00 EUR",
                "",
                "",
                "",
                "Cash EUR",
                "",
                copy_button("ppta-t1"),
            ],
        )

    def test_a_transfer_names_both_accounts_and_both_amounts(self):
        transfer = self.rows[4]

        self.assertEqual(transfer[1], "Cash transfer")
        self.assertEqual(transfer[4], "100.00 EUR \u2192 108.00 USD")
        self.assertEqual(transfer[8], "Cash EUR \u2192 Cash USD")

    def test_a_transfer_in_one_currency_has_one_amount(self):
        document = load_document()
        same = tuple(replace(t, target_amount=t.amount) if t.uuid == "t7" else t for t in document.transactions)

        self.assertEqual(rows_of(render(replace(document, transactions=same)))[4][4], "100.00 EUR")

    def test_a_delivery_has_shares_and_no_cash_account(self):
        delivery = self.rows[0]

        self.assertEqual(delivery[1], "Delivery (inbound)")
        self.assertEqual((delivery[3], delivery[7], delivery[8]), ("1.5", "Depot", ""))

    def test_the_note_is_escaped(self):
        self.assertEqual(self.rows[3][9], "Custody &lt;/script&gt;&lt;b&gt;fee&lt;/b&gt;")

    def test_numbers_follow_the_language_of_portfolio_performance(self):
        document = load_document()
        german = replace(document.gui, format=Format(",", ".", "dd.MM.yyyy"))
        rows = rows_of(render(replace(document, gui=german)))

        self.assertEqual((rows[8][0], rows[8][4]), ("02.01.2023", "1.000,00 EUR"))
        self.assertEqual(rows[0][3], "1,5")


class ReferencesTest(unittest.TestCase):
    """A note that refers to other transactions."""

    def render_with_note(self, note: str) -> str:
        document = load_document()
        return render(
            replace(
                document,
                transactions=tuple(replace(t, note=note) if t.uuid == "t9" else t for t in document.transactions),
            )
        )

    def test_the_table_says_below_the_note_what_is_meant(self):
        html = self.render_with_note("Fee for ppta-t3")

        self.assertEqual(
            rows_of(html)[3][9],
            'Fee for ppta-t3<div class="pp-muted">'
            "<div>\u2192 01/10/2023 Buy \u00b7 Example &lt;AG&gt; \u00b7 505.00 EUR</div></div>",
        )
        # the note is sorted by what was written
        self.assertEqual(sort_values_of(html)[3][9], "Fee for ppta-t3")

    def test_the_timeline_says_it_too(self):
        items = timeline_of(self.render_with_note("ppta-t3 ppta-t1"))["items"]
        fee = next(item for item in items if item["id"] == "t9")

        self.assertEqual(
            [line for line in fee["details"] if line[0] == "Refers to"],
            [
                ["Refers to", "01/10/2023 Buy \u00b7 Example <AG> \u00b7 505.00 EUR"],
                ["Refers to", "01/02/2023 Deposit \u00b7 Cash EUR \u00b7 1,000.00 EUR"],
            ],
        )

    def test_a_reference_that_leads_nowhere(self):
        self.assertIn("\u2192 ppta-t99: there is no such transaction", self.render_with_note("ppta-t99"))

    def test_a_reference_that_fits_several(self):
        document = load_document()
        alike = {"t1": "3f9a2c71-a", "t3": "3f9a2c71-b"}
        transactions = tuple(
            replace(t, uuid=alike.get(t.uuid, t.uuid), note="ppta-3f9a2c71" if t.uuid == "t9" else None)
            for t in document.transactions
        )
        html = render(replace(document, transactions=transactions))

        self.assertIn("\u2192 ppta-3f9a2c71 fits 2 transactions", html)
        # and both have a longer one
        self.assertIn(copy_button("ppta-3f9a2c71a"), html)
        self.assertIn(copy_button("ppta-3f9a2c71b"), html)


if __name__ == "__main__":
    unittest.main()
