"""The tab "Tax Payments": what was owed and paid, suggestions, and every payment."""

import re
import unittest
from dataclasses import replace

from example import CASH, ETF, P, example
from page_parts import (
    UNKNOWN,
    columns_of,
    figures_of,
    lines_of,
    remark_field,
    render,
    tab_of,
    table_after,
    text_lines_of,
    text_of,
)
from support import BUY, booking, document, load_document

from parse import TransactionKind as Kind


def tab(file) -> str:
    return tab_of(render(file), "Tax Payments")


class OccasionsTest(unittest.TestCase):
    """What was owed and paid: a line for the tax of each bank in Germany, and one for each tax return."""

    def setUp(self):
        shown = tab(example())
        self.part = shown[shown.index('<div data-tax-part="occasions" hidden>') :]
        self.table = table_after(self.part, "one line for each bank in Germany")

    def test_a_line_for_each_account_and_one_for_the_tax_return(self):
        self.assertEqual(
            columns_of(self.table),
            ["Base rate of", "Tax is paid in", "Tax of", "Tax owed (EUR)", "Tax paid (EUR)", "Still open (EUR)"]
            + ["Paid from (EUR)", "Reference", "Amount (EUR)", "", "Remark"],
        )
        # the latest year on top, the running one too; the virtual gain is made a year later
        self.assertEqual(
            [(line[0], line[2]) for line in text_lines_of(self.table)],
            [
                ("2025 year not over", "Depot P"),
                ("2025 year not over", "Depot Q"),
                ("2025 year not over", "Banks abroad, tax return for 2026"),
                ("2024", "Depot P"),
                ("2024", "Depot Q"),
                ("2024", "Banks abroad, tax return for 2025"),
                ("2023", "Depot P"),
                ("2023", "Banks abroad, tax return for 2024"),
            ],
        )

    def test_its_figures_and_its_fields(self):
        names = ["2025/P", "2025/Q", "abroad/2025", "2024/P", "2024/Q", "abroad/2024", "2023/P", "abroad/2023"]
        self.assertEqual(
            figures_of(self.table), [(name, figure) for name in names for figure in ("tax", "paid", "open")]
        )

        for name, line in zip(names, lines_of(self.table)):
            # the script shows the line by this name, and writes when the tax is paid, and the payments
            self.assertIn('data-tax-occasion="%s">%s</strong>' % (name, name.strip("PQabrod/")), line[0])
            self.assertEqual(line[1], '<span data-tax-paid-in="%s">%s</span>' % (name, UNKNOWN))
            self.assertEqual(line[6], '<div data-part="paid-from"></div>')

            # a payment can be added once the year is over, and a remark at any time
            fields = re.findall(r'data-part="([\w-]+)"', "".join(line[7:]))
            self.assertEqual(fields, [] if "2025" in name else ["reference", "amount", "add", "message"])
            self.assertEqual(line[10], remark_field(name))

    def test_a_year_without_a_tax_has_its_lines_too(self):
        bought = booking(BUY, "2020-03-10", "100", ETF, P, amount="10000")
        shown = tab(document([bought], "2024-06-01"))
        lines = text_lines_of(table_after(shown, "one line for each bank in Germany"))

        # the base rates of 2021 and 2022 were below zero
        self.assertEqual([line[0][:4] for line in lines[::2]], ["2024", "2023", "2022", "2021", "2020"])
        self.assertEqual([line[2] for line in lines[4:6]], ["Depot P", "Banks abroad, tax return for 2023"])


class SuggestionsTest(unittest.TestCase):
    def test_the_script_writes_the_lines(self):
        shown = tab(example())
        part = shown[shown.index('<div data-tax-part="suggestions" hidden>') :]

        self.assertEqual(
            columns_of(table_after(part, "Suggestions")),
            ["Date", "Security", "Amount (EUR)", "Reference", "Was for the Vorabpauschale of", ""],
        )
        self.assertEqual(lines_of(table_after(part, "Suggestions")), [])
        self.assertIn('data-tax-part="accept-all">Accept all</button>', part)


class PaymentsTest(unittest.TestCase):
    def test_every_payment_the_latest_first(self):
        refund = booking(Kind.TAX_REFUND, "2025-02-01", None, ETF, amount="1.50", uuid="refund", account=CASH)
        removal = booking(Kind.REMOVAL, "2026-08-14", None, amount="250", uuid="removal", account=CASH)
        table = table_after(tab(example(refund, removal)), "All tax payments")

        self.assertEqual(
            columns_of(table),
            ["Date", "Type", "Booked for", "Amount", "Reference", "Was for the Vorabpauschale of"]
            + ["For other taxes (EUR)", "", "Remark"],
        )
        self.assertEqual(
            text_lines_of(table),
            [
                # a transaction without a security was booked for its cash account
                ["08/14/2026", "Withdrawal", "Cash A", "250.00 EUR", "ppta-removal", "", UNKNOWN, "Assign", ""],
                ["02/01/2025", "Tax refund", "Example ETF", "1.50 EUR", "ppta-refund", "", UNKNOWN, "Assign", ""],
                ["01/15/2024", "Taxes", "Example ETF", "31.31 EUR", "ppta-tax", "", UNKNOWN, "Assign", ""],
            ],
        )

    def test_what_a_script_needs_in_a_line(self):
        (line,) = lines_of(table_after(tab(example()), "All tax payments"))

        self.assertIn('class="pp-copy"', line[4])
        self.assertIn('data-tax-payment="tax"></span>', line[5])
        self.assertEqual(figures_of(line[6]), [("tax", "left")])
        self.assertIn('data-tax-assign="tax">Assign</button>', line[7])
        self.assertEqual(line[8], remark_field("tax"))

    def test_without_taxes(self):
        file = example()
        no_tax = replace(file, transactions=tuple(t for t in file.transactions if t.kind is not Kind.TAX))
        # it can still be one with the tax return: the script shows it, and the table, once it was added
        removal = booking(Kind.REMOVAL, "2026-08-14", None, amount="250", uuid="removal", account=CASH)

        for further, payments in (((), []), ((removal,), ["removal"])):
            shown = tab(replace(no_tax, transactions=no_tax.transactions + further))
            part = shown[shown.index("<h2>All tax payments</h2>") :]
            nothing, listed = part.split('<div data-tax-part="payments" hidden>')

            self.assertIn('data-tax-part="no-payments" hidden>The file has no taxes and no tax refunds.<', nothing)
            self.assertEqual(re.findall(r'data-tax-payment="(\w+)"', listed), payments)

    def test_without_transactions(self):
        shown = tab(replace(load_document(), transactions=()))
        self.assertEqual(text_of(shown), "The file has no transactions with securities.")


if __name__ == "__main__":
    unittest.main()
