"""The tab "Taxable Events": what was owed and paid, suggestions, and every payment."""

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
from support import BUY, PLUGIN, SELL, booking, document

from parse import TransactionKind as Kind


def tab(file) -> str:
    return tab_of(render(file), "Taxable Events")


SUMS = "Tax owed \u2013 EUR \u00b7 Tax paid \u2013 EUR \u00b7 Still open \u2013 EUR"


# each of them has a section for each year

def owed_of(shown: str) -> List[str]:
    return sections_of(shown.split('<div data-tax-part="owed" hidden>')[1].split("<h2>Suggestions</h2>")[0])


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


class OwedTest(unittest.TestCase):
    """What is owed and paid: each Vorabpauschale, sale, dividend and interest, by the year in which it is taxed."""

    COLUMNS = ["Date", "What", "Taxable (EUR)", "Covered by losses (EUR)", "Covered by exemption order (EUR)"]
    COLUMNS += ["Tax owed (EUR)", "Tax paid (EUR)", "Still open (EUR)", "Status"]
    COLUMNS += ["Paid from (EUR)", "Reference", "Amount (EUR)", "", "Remark"]

    def setUp(self):
        dividend = booking(Kind.DIVIDEND, "2024-07-01", "100", ETF, amount="8", uuid="dividend", account=CASH)
        interest = booking(Kind.INTEREST, "2025-05-20", None, amount="5", uuid="interest", account=CASH)
        later = booking(SELL, "2025-05-21", "10", ETF, P, amount="1400", uuid="later")
        self.tab = tab(example(dividend, interest, later))
        self.years = owed_of(self.tab)

    def test_one_list_for_everything_that_is_taxed(self):
        self.assertEqual(re.findall(r"<h2>(.*?)</h2>", self.tab), ["Owed and paid", "Suggestions", "All tax payments"])
        self.assertIn("each Vorabpauschale, sale, dividend and interest.", text_of(self.tab))
        self.assertIn("What is left, \u00d7 <span data-tax-rate>%s</span>, as a bank rounds it" % UNKNOWN, self.tab)

    def test_a_section_for_each_year_with_its_sums(self):
        """The latest on top. A Vorabpauschale is taxed in the year after the one of its base rate.

        Every year of a securities account is one of them: losses from elsewhere can be entered for it.
        """
        self.assertEqual(
            lines_at_the_top(self.years),
            [
                "Taxed in %d (Vorabpauschale %d, sales and income) \u2192 tax is paid at once (Germany), %d (abroad) %s"
                % (year, year - 1, year + 1, SUMS)
                for year in (2026, 2025, 2024, 2023)
            ],
        )

    def test_in_it_one_for_each_bank_by_its_name(self):
        both = ["Depot P " + SUMS, "Depot Q " + SUMS]
        self.assertEqual(
            [lines_at_the_top(accounts_of(year)) for year in self.years], [both, both, both, ["Depot P " + SUMS]]
        )
        self.assertNotIn("anks abroad", self.tab)

    def test_the_sums_of_a_year_and_of_a_bank(self):
        accounts = [account for year in self.years for account in accounts_of(year)]
        names = ["events/2026", "events/2025", "events/2024", "events/2023"]
        names += ["events/2026/P", "events/2026/Q", "events/2025/P", "events/2025/Q", "events/2024/P"]
        names += ["events/2024/Q", "events/2023/P"]

        for name, section in zip(names, self.years + accounts):
            line = section.split("</summary>")[0]
            self.assertEqual(figures_of(line), [(name, figure) for figure in ("tax", "paid", "open")])
            # how many lines need attention
            self.assertTrue(line.endswith('data-tax-attention="%s" hidden></span>' % name))

    def test_the_lines_of_a_bank_in_the_order_in_which_it_taxes(self):
        accounts = [[text_lines_of(account) for account in accounts_of(year)] for year in self.years]
        # The script shows a line for the losses from elsewhere if some are entered for the year. They count from
        # its start
        external, total = ["", "External losses"], ["", "Total"]
        # the next year has them too: the tab "Loss Pots" has a line for it
        preview = [external, ["01/02/2026", "Vorabpauschale 2025 \u00b7 Example ETF"], total]

        self.assertEqual(
            [[[line[:2] for line in lines] for lines in of_year] for of_year in accounts],
            [
                [preview, preview],
                [
                    [
                        external,
                        ["01/02/2025", "Vorabpauschale 2024 \u00b7 Example ETF"],
                        ["05/20/2025", "Interest"],
                        ["05/21/2025", "Sell \u00b7 Example ETF"],
                        total,
                    ],
                    [
                        external,
                        ["01/02/2025", "Vorabpauschale 2024 \u00b7 Example ETF"],
                        ["05/20/2025", "Sell \u00b7 Example ETF"],
                        total,
                    ],
                ],
                [
                    [
                        external,
                        ["01/02/2024", "Vorabpauschale 2023 \u00b7 Example ETF"],
                        ["07/01/2024", "Dividend \u00b7 Example ETF"],
                        total,
                    ],
                    [external, total],
                ],
                [[external, total]],
            ],
        )

    def test_the_figures_and_the_fields_of_a_sale(self):
        account = accounts_of(self.years[1])[0]
        (_, _, _, later, _) = lines_of(account)

        self.assertEqual(columns_of(account), self.COLUMNS)
        self.assertIn('data-tax-owed="later">', later[1])
        self.assertEqual(
            figures_of("".join(later)), [("later", figure) for figure in ("taxable", "tax", "paid", "open")]
        )
        # what the bank used of the losses and of the order for it can be entered; the tax follows from it
        about = "05/21/2025 \u00b7 Sell \u00b7 Example ETF"
        self.assertIn('data-part="losses" aria-label="Covered by losses: %s"' % about, later[3])
        self.assertIn('data-part="order" aria-label="Covered by exemption order: %s"' % about, later[4])
        self.assertIn("placeholder", later[4])
        self.assertEqual(later[5], '<span data-tax-row="later" data-tax="tax">%s</span>' % UNKNOWN)
        self.assertEqual(re.findall(r'data-part="(\w+)"', "".join(later[:8])), ["losses", "order"])
        self.assertIn('data-tax-status="later"', later[8])
        self.assertEqual(later[13], remark_field("later", "05/21/2025", "Sell", "Example ETF"))

    def test_the_figures_and_the_fields_of_a_vorabpauschale(self):
        (_, row, *_) = lines_of(accounts_of(self.years[1])[1])

        self.assertIn('data-tax-owed="2024/Q/S">', row[1])
        self.assertEqual(
            figures_of("".join(row)), [("2024/Q/S", figure) for figure in ("taxable", "tax", "paid", "open")]
        )
        about = "01/02/2025 \u00b7 Vorabpauschale 2024 \u00b7 Example ETF"
        self.assertIn('data-part="losses" aria-label="Covered by losses: %s"' % about, row[3])
        self.assertIn('data-part="order" aria-label="Covered by exemption order: %s"' % about, row[4])
        # another amount of the Vorabpauschale is entered in its own tab
        self.assertEqual(re.findall(r'data-part="(\w+)"', "".join(row[:8])), ["losses", "order"])
        self.assertIn('data-tax-counted="2024/Q/S"', tab_of(render(example()), "Vorabpauschale"))
        self.assertIn('data-tax-status="2024/Q/S"', row[8])
        # the same remark as there
        named = ("Vorabpauschale 2024", "Example ETF")
        self.assertEqual(row[13], remark_field("2024/Q/S", "01/02/2025", *named))
        self.assertIn(remark_field("2024/Q/S", *named), tab_of(render(example()), "Vorabpauschale"))

    def test_the_line_of_the_losses_from_elsewhere(self):
        (external, *_) = lines_of(accounts_of(self.years[1])[0])

        self.assertEqual(
            external[:2], ["", '<span class="tax-words" data-tax-owed="external/2025/P">External losses</span>']
        )
        # nothing covers a loss, so no amount can be entered
        self.assertEqual(
            figures_of("".join(external)),
            [("external/2025/P", figure) for figure in ("taxable", "losses", "exempted", "tax", "paid", "open")],
        )
        self.assertEqual(re.findall(r'data-part="(\w+)"', "".join(external[:8])), [])
        self.assertIn('data-tax-status="external/2025/P"', external[8])
        # no tax is owed for it, so no payment can be added
        self.assertEqual(external[9:13], ['<div data-part="paid-from"></div>', "", "", ""])
        self.assertEqual(external[13], remark_field("external/2025/P", "External losses", "Depot P", "2025"))
        # also in the next year, for which the tab "Loss Pots" has a line, and in none after it
        self.assertIn('data-tax-status="external/2026/P"', self.tab)
        self.assertNotIn("external/2027", self.tab)

        # a payment for the whole account is not split over this line either, and never over nothing
        section, lines = (
            (PLUGIN / "rendering" / name).read_text(encoding="utf-8") for name in ("owed_section.js", "paid_lines.js")
        )
        self.assertIn("rows: ownOf().filter((one) => one.kind !== 'external')", section)
        self.assertIn("if (part === 0 || owed.rows.length === 0) {", lines)

    def test_the_last_line_is_the_bank_as_a_whole(self):
        (*_, whole) = lines_of(accounts_of(self.years[1])[0])

        # the script says whether it is what the tax return has of it. Its figures are the sums of the lines above it
        self.assertEqual(whole[1], '<span class="tax-words" data-tax-total="events/2025/P">Total</span>')
        self.assertEqual(
            figures_of("".join(whole)),
            [("events/2025/P", figure) for figure in ("taxable", "losses", "exempted", "tax", "paid", "open")],
        )
        self.assertNotIn('data-part="order"', "".join(whole))
        self.assertEqual(whole[8], '<span class="pp-chip" data-part="status"></span>')
        self.assertEqual(whole[13], remark_field("events/2025/P", "Depot P", "2025"))

    def test_a_payment_can_be_added_to_every_line_with_a_tax_once_the_year_is_over(self):
        fields = ["reference", "amount", "add", "message"]

        for year, expected in zip(self.years, ([], fields, fields, fields)):
            for account in accounts_of(year):
                lines = lines_of(account)
                taxed = [line for line in lines[:-1] if "data-tax-owed=\"external/" not in line[1]]

                for line in lines:
                    self.assertEqual(line[9], '<div data-part="paid-from"></div>')
                    # nor to the sum of nothing but losses from elsewhere
                    can_be_paid = line in taxed or (line is lines[-1] and taxed)
                    self.assertEqual(
                        re.findall(r'data-part="([\w-]+)"', "".join(line[10:13])), expected if can_be_paid else []
                    )

        # the Vorabpauschale of the year that runs is listed all the same, with what would be owed
        running = ["".join(line) for account in accounts_of(self.years[0]) for line in lines_of(account)]
        self.assertIn(("2025/P/S", "tax"), figures_of("".join(running)))

    def test_a_year_before_the_first_vorabpauschale(self):
        bookings = [
            booking(BUY, "2007-03-10", "10", ETF, P, amount="1000"),
            booking(SELL, "2008-03-10", "5", ETF, P, amount="600"),
            booking(SELL, "2009-03-10", "5", ETF, P, amount="600"),
        ]
        years = owed_of(tab(document(bookings, "2010-06-01")))
        # nothing from before the flat tax
        self.assertEqual(
            headings_of(years),
            [
                "Taxed in %d (sales and income) \u2192 tax is paid at once (Germany), %d (abroad)" % (year, year + 1)
                # the script hides the next year as long as nothing is in it
                for year in (2011, 2010, 2009)
            ],
        )

    def test_a_fund_that_was_only_held(self):
        shown = tab(document([booking(BUY, "2020-03-10", "100", ETF, P, amount="10000")], "2024-06-01"))
        # the virtual gains of 2021 to 2025, and the year it was bought in: the script hides the years in which
        # there is nothing
        self.assertEqual([heading[:13] for heading in headings_of(owed_of(shown))][-1], "Taxed in 2020")
        self.assertIn('data-tax-part="no-owed" hidden>Nothing was taxed: no Vorabpauschale, no sale,', shown)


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
        self.assertEqual(line[8], remark_field("tax", "01/15/2024", "Taxes"))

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


if __name__ == "__main__":
    unittest.main()
