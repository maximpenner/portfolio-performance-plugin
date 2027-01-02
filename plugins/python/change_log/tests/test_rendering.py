import re
import unittest
from dataclasses import replace
from decimal import Decimal

from support import load_document

from parse import Money, Unit, UnitKind

from calculating import Field, compare
from parsing import parse_opening
from rendering import render_page
from rendering.labels import FIELDS

NONE = '<span class="pp-muted">none</span>'


def render(document, now=None) -> str:
    opening = parse_opening(document)
    return render_page(compare(opening.transactions, now or document.transactions), opening, document.gui)


def headings_of(html: str) -> list:
    return re.findall(r"<h2>(.*?)</h2>", html)


def rows_of(html: str, heading: str) -> list:
    """The cells of every row in the table below this heading."""
    part = html[html.index("<h2>%s</h2>" % heading) :]
    body = part[part.index("<tbody>") : part.index("</tbody>")]
    return [re.findall(r"<td(?: [^>]*)?>(.*?)</td>", row, re.DOTALL) for row in body.split("<tr>")[1:]]


class PageTest(unittest.TestCase):
    def setUp(self):
        self.document = load_document()
        self.html = render(self.document)

    def test_says_since_when_and_how_many(self):
        self.assertIn("since you opened the file on 12/31/2024 09:15.", self.html)
        self.assertEqual(re.findall(r'<div class="pp-tile-value">(.*?)</div>', self.html), ["1", "1", "1"])
        self.assertEqual(headings_of(self.html), ["New", "Deleted", "Changed"])

    def test_new_and_deleted_transactions_are_listed(self):
        self.assertEqual(
            rows_of(self.html, "New"),
            [["08/01/2024", "Delivery (inbound)", "Example &lt;AG&gt;", "1.5", "50.00 EUR", "Depot", "", ""]],
        )
        self.assertEqual(
            rows_of(self.html, "Deleted"),
            [["07/01/2023", "Delivery (inbound)", "Gone &amp; Co.", "2", "80.00 EUR", "Depot", "", "wrong"]],
        )

    def test_a_changed_transaction_has_a_row_per_difference_and_its_name_once(self):
        self.assertEqual(
            rows_of(self.html, "Changed"),
            [
                ["01/10/2023", "Buy", "Example &lt;AG&gt;", "Depot", "Cash EUR", "Date", "01/09/2023", "01/10/2023"],
                ["", "", "", "", "", "Amount", "504.00 EUR", "505.00 EUR"],
                ["", "", "", "", "", "Fees", "4.00 EUR", "5.00 EUR"],
            ],
        )

    def test_without_a_difference_it_says_so_and_has_no_list(self):
        html = render(self.document, now=parse_opening(self.document).transactions)

        self.assertIn("No transaction was added, deleted or changed.", html)
        self.assertEqual(headings_of(html), [])
        self.assertNotIn("No transaction was added", self.html)

    def test_without_an_opening_it_does_not_say_that_nothing_was_changed(self):
        html = render_page(None, None, self.document.gui)

        self.assertIn("There is nothing to compare", html)
        self.assertNotIn("No transaction was added", html)


class ValueTest(unittest.TestCase):
    def differences(self, **values) -> list:
        """What the page says about the first transaction after these values were replaced."""
        document = load_document()
        opening = parse_opening(document)
        first = opening.transactions[0]
        html = render_page(compare([first], [replace(first, **values)]), opening, document.gui)
        return [row[5:] for row in rows_of(html, "Changed")]

    def test_every_field_has_a_name(self):
        self.assertEqual(set(FIELDS), set(Field))
        # and no two the same
        self.assertEqual(len(set(FIELDS.values())), len(Field))

    def test_a_missing_value_is_named(self):
        self.assertEqual(self.differences(note="a <b>"), [["Note", NONE, "a &lt;b&gt;"]])
        self.assertEqual(self.differences(account=None), [["Cash account", "Cash", NONE]])

    def test_a_part_in_another_currency_shows_both(self):
        gross = Unit(
            kind=UnitKind.GROSS_VALUE,
            amount=Money(Decimal("90"), "EUR"),
            forex=Money(Decimal("100"), "USD"),
            exchange_rate=Decimal("0.9000"),
        )
        self.assertEqual(
            self.differences(units=(gross,)), [["Gross value", NONE, "90.00 EUR (100.00 USD at 0.9)"]]
        )

    def test_dates_and_shares(self):
        day = load_document().gui.today
        self.assertEqual(
            self.differences(ex_date=day, shares=Decimal("1.250")),
            [["Shares", NONE, "1.25"], ["Ex-date", NONE, "12/31/2024"]],
        )


if __name__ == "__main__":
    unittest.main()
