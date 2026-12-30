"""The tab "Tax Payments": what was owed and paid, suggestions, and every payment."""

import re
import unittest
from dataclasses import replace
from typing import List

from example import CASH, ETF, P, example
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
)
from support import BUY, SELL, booking, document, load_document

from parse import TransactionKind as Kind


def tab(file) -> str:
    return tab_of(render(file), "Tax Payments")


def years_of(part: str) -> List[str]:
    """The sections: one for each year."""
    return re.findall(r"<details.*?</details>", part, re.DOTALL)


def occasions_of(shown: str) -> List[str]:
    return years_of(shown.split('<div data-tax-part="occasions" hidden>')[1].split("<h2>Owed and paid: sales")[0])


def sales_of(shown: str) -> List[str]:
    return years_of(shown.split('<div data-tax-part="sales" hidden>')[1].split("<h2>Suggestions</h2>")[0])


def payments_of(shown: str) -> List[str]:
    return years_of(shown.split('<div data-tax-part="payments" hidden>')[1])


def headings_of(shown: str) -> List[str]:
    """What is bold in the line of each section: all before its sums."""
    return [text_of(heading) for heading in re.findall(r"<summary>(.*?)<span", shown, re.DOTALL)]


class OccasionsTest(unittest.TestCase):
    """What was owed and paid: a line for the tax of each bank in Germany, and one for each tax return."""

    def setUp(self):
        self.years = occasions_of(tab(example()))
        self.headings = headings_of("".join(self.years))

    def test_a_section_for_each_year_with_its_sums(self):
        sums = "Tax owed \u2013 EUR \u00b7 Tax paid \u2013 EUR \u00b7 Still open \u2013 EUR"
        # the latest on top, the running one too
        self.assertEqual(
            summaries_of("".join(self.years)),
            [
                "%s %s%s" % (heading, sums, hint)
                for heading, hint in zip(self.headings, (" \u00b7 year not over", "", ""))
            ],
        )
        # the same as in the tab with the tax that is owed
        self.assertEqual(self.headings, headings_of(tab_of(render(example()), "Vorabpauschale")))
        self.assertEqual(
            self.headings[1],
            "Base rate of 2024 \u2192 virtual gain in January 2025 \u2192 tax is paid in January 2025 (Germany), "
            "2026 (abroad)",
        )
        for year, section in zip(("2025", "2024", "2023"), self.years):
            summary = section.split("</summary>")[0]
            self.assertEqual(figures_of(summary), [(year, figure) for figure in ("tax", "paid", "open")])

    def test_a_line_for_each_account_and_one_for_the_tax_return(self):
        for section in self.years:
            self.assertEqual(
                columns_of(section),
                ["Tax of", "Tax is paid in", "Tax owed (EUR)", "Tax paid (EUR)", "Still open (EUR)"]
                + ["Paid from (EUR)", "Reference", "Amount (EUR)", "", "Remark"],
            )
        # the virtual gain is made a year later
        self.assertEqual(
            [[line[0] for line in text_lines_of(section)] for section in self.years],
            [
                ["Depot P", "Depot Q", "Banks abroad, tax return for 2026"],
                ["Depot P", "Depot Q", "Banks abroad, tax return for 2025"],
                ["Depot P", "Banks abroad, tax return for 2024"],
            ],
        )

    def test_its_figures_and_its_fields(self):
        names = [["2025/P", "2025/Q", "abroad/2025"], ["2024/P", "2024/Q", "abroad/2024"], ["2023/P", "abroad/2023"]]

        for of_year, section in zip(names, self.years):
            lines = lines_of(section)
            self.assertEqual(len(lines), len(of_year))

            for name, line in zip(of_year, lines):
                self.assertEqual(figures_of("".join(line)), [(name, figure) for figure in ("tax", "paid", "open")])
                # the script shows the line by this name, and writes when the tax is paid, and the payments
                self.assertIn('data-tax-occasion="%s">' % name, line[0])
                self.assertEqual(line[1], '<span data-tax-paid-in="%s">%s</span>' % (name, UNKNOWN))
                self.assertEqual(line[5], '<div data-part="paid-from"></div>')

                # a payment can be added once the year is over, and a remark at any time
                fields = re.findall(r'data-part="([\w-]+)"', "".join(line[6:]))
                self.assertEqual(fields, [] if "2025" in name else ["reference", "amount", "add", "message"])
                self.assertEqual(line[9], remark_field(name))

    def test_a_year_without_a_tax_has_its_lines_too(self):
        bought = booking(BUY, "2020-03-10", "100", ETF, P, amount="10000")
        years = occasions_of(tab(document([bought], "2024-06-01")))

        # the base rates of 2021 and 2022 were below zero
        self.assertEqual(
            [summary[: len("Base rate of 2024")] for summary in summaries_of("".join(years))],
            ["Base rate of %d" % year for year in (2024, 2023, 2022, 2021, 2020)],
        )
        self.assertEqual(
            [line[0] for line in text_lines_of(years[2])], ["Depot P", "Banks abroad, tax return for 2023"]
        )


class SalesTest(unittest.TestCase):
    """What was owed and paid for each sale, and for the dividends and the interest of the banks abroad."""

    COLUMNS = ["Date", "Transaction", "Securities account", "Taxable (EUR)", "Tax owed (EUR)", "Tax paid (EUR)"]
    COLUMNS += ["Still open (EUR)", "Status", "Paid from (EUR)", "Reference", "Amount (EUR)", "", "Remark"]

    def setUp(self):
        dividend = booking(Kind.DIVIDEND, "2024-07-01", "100", ETF, amount="8", uuid="dividend", account=CASH)
        interest = booking(Kind.INTEREST, "2025-05-20", None, amount="5", uuid="interest", account=CASH)
        later = booking(SELL, "2025-05-21", "10", ETF, P, amount="1400", uuid="later")
        self.years = sales_of(tab(example(dividend, interest, later)))

    def test_a_section_for_each_year_with_its_sums(self):
        self.assertEqual(
            summaries_of("".join(self.years)),
            [
                "Sales and income of %d \u2192 tax is paid at once (Germany), %d (abroad) "
                "Tax owed \u2013 EUR \u00b7 Tax paid \u2013 EUR \u00b7 Still open \u2013 EUR" % (year, year + 1)
                for year in (2025, 2024)
            ],
        )
        for year, section in zip((2025, 2024), self.years):
            self.assertEqual(
                figures_of(section.split("</summary>")[0]),
                [("events/%d" % year, figure) for figure in ("tax", "paid", "open")],
            )
            # how many lines need attention
            self.assertIn('data-tax-attention="events/%d" hidden></span></summary>' % year, section)

    def test_the_latest_on_top_and_the_tax_return_at_the_end(self):
        for section in self.years:
            self.assertEqual(columns_of(section), self.COLUMNS)
        self.assertEqual(
            [[line[:3] for line in text_lines_of(section)] for section in self.years],
            [
                [
                    ["05/21/2025", "Sell \u00b7 Example ETF", "Depot P"],
                    # within a day by securities account
                    ["05/20/2025", "Interest", "Depot P"],
                    ["05/20/2025", "Sell \u00b7 Example ETF", "Depot Q"],
                    ["", "Banks abroad, tax return for 2025", ""],
                ],
                [
                    ["07/01/2024", "Dividend \u00b7 Example ETF", "Depot P"],
                    ["", "Banks abroad, tax return for 2024", ""],
                ],
            ],
        )

    def test_its_figures_and_its_fields(self):
        (later, _, _, whole) = lines_of(self.years[0])

        self.assertIn('data-tax-event="later">', later[1])
        self.assertEqual(figures_of("".join(later)), [("later", figure) for figure in ("taxable", "paid", "open")])
        self.assertIn('data-part="owed" aria-label="Tax owed: 05/21/2025 Sell Example ETF"', later[4])
        self.assertIn('data-tax-status="later"', later[7])
        self.assertEqual(later[12], remark_field("later"))

        # the tax of the return is the sum of the lines above it: there is nothing to enter
        self.assertIn('data-tax-return="2025">', whole[1])
        self.assertEqual(
            figures_of("".join(whole)), [("return/2025", figure) for figure in ("taxable", "tax", "paid", "open")]
        )
        self.assertEqual(whole[7], '<span class="pp-chip" data-part="status"></span>')
        self.assertEqual(whole[12], remark_field("return/2025"))

        for line in (later, whole):
            self.assertEqual(line[8], '<div data-part="paid-from"></div>')
            self.assertEqual(
                re.findall(r'data-part="([\w-]+)"', "".join(line[9:])), ["reference", "amount", "add", "message"]
            )

    def test_nothing_from_before_the_flat_tax(self):
        bookings = [
            booking(BUY, "2007-03-10", "10", ETF, P, amount="1000"),
            booking(SELL, "2008-03-10", "5", ETF, P, amount="600"),
            booking(SELL, "2009-03-10", "5", ETF, P, amount="600"),
        ]
        years = sales_of(tab(document(bookings, "2024-06-01")))
        self.assertEqual([summary[:24] for summary in summaries_of("".join(years))], ["Sales and income of 2009"])

    def test_without_a_sale(self):
        shown = tab(document([booking(BUY, "2020-03-10", "100", ETF, P, amount="10000")], "2024-06-01"))
        self.assertEqual(sales_of(shown), [])
        self.assertIn('data-tax-part="no-sales" hidden>Nothing was sold, and no bank abroad paid', shown)


class SuggestionsTest(unittest.TestCase):
    def test_the_script_writes_the_lines(self):
        shown = tab(example())
        part = shown[shown.index('<div data-tax-part="suggestions" hidden>') :]

        self.assertEqual(
            columns_of(table_after(part, "Suggestions")),
            ["Date", "Security", "Amount (EUR)", "Reference", "Was for", ""],
        )
        self.assertEqual(lines_of(table_after(part, "Suggestions")), [])
        self.assertIn('data-tax-part="accept-all">Accept all</button>', part)


class PaymentsTest(unittest.TestCase):
    def test_a_section_for_each_year_the_latest_first(self):
        refund = booking(Kind.TAX_REFUND, "2025-02-01", None, ETF, amount="1.50", uuid="refund", account=CASH)
        removal = booking(Kind.REMOVAL, "2026-08-14", None, amount="250", uuid="removal", account=CASH)
        years = payments_of(tab(example(refund, removal)))

        for section in years:
            self.assertEqual(
                columns_of(section),
                ["Date", "Type", "Booked for", "Amount", "Reference", "Was for"]
                + ["For other taxes (EUR)", "", "Remark"],
            )
            # the script writes how many are shown
            self.assertIn('data-part="count"></span></summary>', section)
        # the years of the bookings, and none without a payment
        self.assertEqual(summaries_of("".join(years)), ["2026", "2025", "2024"])
        self.assertEqual(
            [text_lines_of(section) for section in years],
            [
                # a transaction without a security was booked for its cash account
                [["08/14/2026", "Withdrawal", "Cash A", "250.00 EUR", "ppta-removal", "", UNKNOWN, "Assign", ""]],
                [["02/01/2025", "Tax refund", "Example ETF", "1.50 EUR", "ppta-refund", "", UNKNOWN, "Assign", ""]],
                [["01/15/2024", "Taxes", "Example ETF", "31.31 EUR", "ppta-tax", "", UNKNOWN, "Assign", ""]],
            ],
        )

    def test_the_payments_of_one_year_are_in_one_section(self):
        later = [
            booking(Kind.TAX, day, None, ETF, amount="5", uuid=day, account=CASH)
            for day in ("2024-02-01", "2024-03-01")
        ]
        (year,) = payments_of(tab(example(*later)))
        self.assertEqual([line[0] for line in text_lines_of(year)], ["03/01/2024", "02/01/2024", "01/15/2024"])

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
