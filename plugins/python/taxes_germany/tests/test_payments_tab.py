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
    inside_of,
    lines_of,
    remark_field,
    render,
    sections_of,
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


SUMS = "Tax owed \u2013 EUR \u00b7 Tax paid \u2013 EUR \u00b7 Still open \u2013 EUR"


# each of them has a section for each year

def occasions_of(shown: str) -> List[str]:
    return sections_of(shown.split('<div data-tax-part="occasions" hidden>')[1].split("<h2>Owed and paid: sales")[0])


def sales_of(shown: str) -> List[str]:
    return sections_of(shown.split('<div data-tax-part="sales" hidden>')[1].split("<h2>Suggestions</h2>")[0])


def payments_of(shown: str) -> List[str]:
    return sections_of(shown.split('<div data-tax-part="payments" hidden>')[1])


def accounts_of(year: str) -> List[str]:
    """The sections inside of a year."""
    return sections_of(inside_of(year))


def headings_of(sections: List[str]) -> List[str]:
    """What is bold in the line of each section: all before its sums."""
    return [text_of(re.search(r"<summary>(.*?)<span", section, re.DOTALL).group(1)) for section in sections]


def lines_at_the_top(sections: List[str]) -> List[str]:
    """The line of each section, without those of the sections inside of it."""
    return [summaries_of(section)[0] for section in sections]


class OccasionsTest(unittest.TestCase):
    """What was owed and paid: in every year a section for each bank, by its name."""

    def setUp(self):
        self.years = occasions_of(tab(example()))
        self.headings = headings_of(self.years)

    def test_a_section_for_each_year_with_its_sums(self):
        # the latest on top, the running one too
        self.assertEqual(
            lines_at_the_top(self.years),
            [
                "%s %s%s" % (heading, SUMS, hint)
                for heading, hint in zip(self.headings, (" \u00b7 year not over", "", ""))
            ],
        )
        # the same as in the tab with the tax that is owed
        obligations = sections_of(tab_of(render(example()), "Vorabpauschale"))
        self.assertEqual(self.headings, headings_of(obligations))
        # and the same accounts in it
        for own, other in zip(self.years, obligations):
            self.assertEqual(headings_of(accounts_of(own)), headings_of(accounts_of(other)))
        self.assertEqual(
            self.headings[1],
            "Base rate of 2024 \u2192 virtual gain in January 2025 \u2192 tax is paid in January 2025 (Germany), "
            "2026 (abroad)",
        )
        for year, section in zip(("2025", "2024", "2023"), self.years):
            summary = section.split("</summary>")[0]
            self.assertEqual(figures_of(summary), [(year, figure) for figure in ("tax", "paid", "open")])

    def test_a_section_for_each_bank_and_none_for_several_together(self):
        self.assertEqual(
            [lines_at_the_top(accounts_of(year)) for year in self.years],
            [["Depot P " + SUMS, "Depot Q " + SUMS], ["Depot P " + SUMS, "Depot Q " + SUMS], ["Depot P " + SUMS]],
        )
        self.assertNotIn("anks abroad, tax return", tab(example()))

    def test_its_figures_and_its_fields(self):
        for of_year, year in zip([["2025/P", "2025/Q"], ["2024/P", "2024/Q"], ["2023/P"]], self.years):
            for name, account in zip(of_year, accounts_of(year)):
                self.assertEqual(figures_of(account), [(name, figure) for figure in ("tax", "paid", "open")])
                # the script shows the section by this name, and writes when the tax is paid, and the payments
                self.assertIn('<details class="pp-section" data-tax-occasion="%s">' % name, account)
                self.assertEqual(
                    columns_of(account),
                    ["Tax is paid in", "Paid from (EUR)", "Reference", "Amount (EUR)", "", "Remark"],
                )
                (line,) = lines_of(account)
                self.assertEqual(line[0], '<span data-tax-paid-in="%s">%s</span>' % (name, UNKNOWN))
                self.assertEqual(line[1], '<div data-part="paid-from"></div>')

                # a payment can be added once the year is over, and a remark at any time
                fields = re.findall(r'data-part="([\w-]+)"', "".join(line[2:]))
                self.assertEqual(fields, [] if "2025" in name else ["reference", "amount", "add", "message"])
                self.assertEqual(line[5], remark_field(name))

    def test_a_year_without_a_tax_has_its_banks_too(self):
        bought = booking(BUY, "2020-03-10", "100", ETF, P, amount="10000")
        years = occasions_of(tab(document([bought], "2024-06-01")))

        # the base rates of 2021 and 2022 were below zero
        self.assertEqual(
            [heading[: len("Base rate of 2024")] for heading in headings_of(years)],
            ["Base rate of %d" % year for year in (2024, 2023, 2022, 2021, 2020)],
        )
        self.assertEqual(headings_of(accounts_of(years[2])), ["Depot P"])


class SalesTest(unittest.TestCase):
    """What was owed and paid for each sale, and for the dividends and the interest of the banks abroad."""

    COLUMNS = ["Date", "Transaction", "Taxable (EUR)", "Tax owed (EUR)", "Tax paid (EUR)", "Still open (EUR)"]
    COLUMNS += ["Status", "Paid from (EUR)", "Reference", "Amount (EUR)", "", "Remark"]

    def setUp(self):
        dividend = booking(Kind.DIVIDEND, "2024-07-01", "100", ETF, amount="8", uuid="dividend", account=CASH)
        interest = booking(Kind.INTEREST, "2025-05-20", None, amount="5", uuid="interest", account=CASH)
        later = booking(SELL, "2025-05-21", "10", ETF, P, amount="1400", uuid="later")
        self.years = sales_of(tab(example(dividend, interest, later)))

    def test_a_section_for_each_year_with_its_sums(self):
        self.assertEqual(
            lines_at_the_top(self.years),
            [
                "Sales and income of %d \u2192 tax is paid at once (Germany), %d (abroad) %s" % (year, year + 1, SUMS)
                for year in (2025, 2024)
            ],
        )

    def test_in_it_one_for_each_bank_by_its_name(self):
        self.assertEqual(
            [lines_at_the_top(accounts_of(year)) for year in self.years],
            [["Depot P " + SUMS, "Depot Q " + SUMS], ["Depot P " + SUMS]],
        )

    def test_the_sums_of_a_year_and_of_a_bank(self):
        accounts = [account for year in self.years for account in accounts_of(year)]
        names = ("events/2025", "events/2024", "events/2025/P", "events/2025/Q", "events/2024/P")

        for name, section in zip(names, self.years + accounts):
            line = section.split("</summary>")[0]
            self.assertEqual(figures_of(line), [(name, figure) for figure in ("tax", "paid", "open")])
            # how many lines need attention
            self.assertTrue(line.endswith('data-tax-attention="%s" hidden></span>' % name))

    def test_the_latest_on_top_and_all_of_the_bank_at_the_end(self):
        accounts = [[text_lines_of(account) for account in accounts_of(year)] for year in self.years]

        self.assertEqual(
            [[[line[:2] for line in lines] for lines in of_year] for of_year in accounts],
            [
                [
                    [
                        ["05/21/2025", "Sell \u00b7 Example ETF"],
                        ["05/20/2025", "Interest"],
                        ["", "Total, tax return for 2025"],
                    ],
                    [["05/20/2025", "Sell \u00b7 Example ETF"], ["", "Total, tax return for 2025"]],
                ],
                [[["07/01/2024", "Dividend \u00b7 Example ETF"], ["", "Total, tax return for 2024"]]],
            ],
        )

    def test_its_figures_and_its_fields(self):
        account = accounts_of(self.years[0])[0]
        (later, _, whole) = lines_of(account)

        self.assertEqual(columns_of(account), self.COLUMNS)
        self.assertIn('data-tax-event="later">', later[1])
        self.assertEqual(figures_of("".join(later)), [("later", figure) for figure in ("taxable", "paid", "open")])
        self.assertIn('data-part="owed" aria-label="Tax owed: 05/21/2025 Sell Example ETF"', later[3])
        self.assertIn('data-tax-status="later"', later[6])
        self.assertEqual(later[11], remark_field("later"))

        # the tax of all is the sum of the lines above it: there is nothing to enter
        self.assertIn('data-tax-return="events/2025/P">', whole[1])
        self.assertEqual(
            figures_of("".join(whole)), [("events/2025/P", figure) for figure in ("taxable", "tax", "paid", "open")]
        )
        self.assertEqual(whole[6], '<span class="pp-chip" data-part="status"></span>')
        self.assertEqual(whole[11], remark_field("events/2025/P"))

        for line in (later, whole):
            self.assertEqual(line[7], '<div data-part="paid-from"></div>')
            self.assertEqual(
                re.findall(r'data-part="([\w-]+)"', "".join(line[8:])), ["reference", "amount", "add", "message"]
            )

    def test_nothing_from_before_the_flat_tax(self):
        bookings = [
            booking(BUY, "2007-03-10", "10", ETF, P, amount="1000"),
            booking(SELL, "2008-03-10", "5", ETF, P, amount="600"),
            booking(SELL, "2009-03-10", "5", ETF, P, amount="600"),
        ]
        years = sales_of(tab(document(bookings, "2024-06-01")))
        self.assertEqual([heading[:24] for heading in headings_of(years)], ["Sales and income of 2009"])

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
