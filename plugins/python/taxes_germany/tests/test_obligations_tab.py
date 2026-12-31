"""The tab "Vorabpauschale": the years, for each of them the securities accounts with their securities, and the
window of a security."""

import re
import unittest
from dataclasses import replace
from typing import List

from example import ETF, P, example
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
    text_of,
)
from support import BUY, SELL, booking, document, load_document, security, with_entries, without_base_rates

from builders import quotes
from parse import TransactionKind

NAMES = ("lumpSum", "taxable", "losses", "exempted", "tax")
# those in the line of a section
SUMS = ("lumpSum", "exempted", "tax")


def tab(file) -> str:
    return tab_of(render(file), "Vorabpauschale")


def window(shown: str, row_id: str) -> str:
    """The window of a security in a securities account for a year."""
    place = shown.index('data-tax-counted="%s"' % row_id)
    return shown[shown.rindex("<pp-dialog", 0, place) : shown.index("</pp-dialog>", place)]


def without_the_first_prices():
    """The example with nothing but the latest price of the security."""
    known = replace(ETF, prices=ETF.prices[-1:])
    file = example()
    return replace(
        file,
        securities=(known,),
        transactions=tuple(replace(t, security=known) if t.security else t for t in file.transactions),
    )


class YearsTest(unittest.TestCase):
    """A section for each year. Its line is what can be seen of it at first."""

    def lines(self, file) -> List[str]:
        return [re.search(r"<summary>(.*?)</summary>", year).group(1) for year in sections_of(tab(file))]

    def test_a_line_for_each_the_latest_on_top(self):
        names = ("Vorabpauschale", "Exemption order", "Tax owed")
        sums = " \u00b7 ".join("%s %s EUR" % (name, UNKNOWN) for name in names)

        def course(year):
            gain = "Base rate of %d \u2192 virtual gain in January %d" % (year, year + 1)
            return "%s \u2192 tax is paid in January %d (Germany), %d (abroad) %s" % (gain, year + 1, year + 2, sums)

        self.assertEqual(
            [text_of(line) for line in self.lines(example())],
            [course(2025) + " \u00b7 Year not over: latest price.", course(2024), course(2023)],
        )

    def test_nothing_that_is_entered_changes_the_words(self):
        """The scripts write the sums, and how many securities are to be checked."""
        second = self.lines(example())[1]

        self.assertEqual(figures_of(second), [("2024", "lumpSum"), ("2024", "exempted"), ("2024", "tax")])
        self.assertIn('data-tax-attention="2024" hidden></span>', second)
        self.assertEqual(set(re.findall(r"data-[\w-]+", second)), {"data-tax-row", "data-tax", "data-tax-attention"})

    def test_says_why_a_year_has_none(self):
        bought = booking(BUY, "2021-03-10", "100", ETF, P, amount="10000")
        lines = self.lines(document([bought], "2024-06-01"))
        self.assertEqual(
            [text_of(line).split(" Vorab")[0] for line in lines if "Base rate not above zero." in line],
            ["Base rate of %d \u2192 no virtual gain" % year for year in (2022, 2021)],
        )

        with without_base_rates(2024):
            unknown = self.lines(example())[1]
        self.assertIn("Base rate not known yet: see the tab \u201cTax Rate\u201d.", unknown)
        # there may be one
        self.assertIn("Base rate of 2024 \u2192 virtual gain in January 2025", unknown)

    def test_a_year_without_a_gain_has_none_either(self):
        fallen = security("F", prices=quotes(("2023-01-02", "100"), ("2023-12-29", "90"), ("2024-01-02", "90")))
        bought = booking(BUY, "2023-01-10", "10", fallen, P, amount="1000")
        self.assertIn("Base rate of 2023 \u2192 no virtual gain ", self.lines(document([bought], "2024-06-01"))[1])
        # one of two funds is enough
        other = booking(BUY, "2023-01-10", "10", ETF, P, amount="1000")
        self.assertIn("virtual gain in January 2024", self.lines(document([bought, other], "2024-06-01"))[1])

    def test_a_base_rate_that_is_entered(self):
        with without_base_rates(2024):
            shown = tab(with_entries(example(), baseRates={"2024": 2}))
        self.assertNotIn("not known yet", shown)
        # 110 x 70 % x 2 % for each of the 60 shares
        self.assertIn('value="92.40"', window(shown, "2024/Q/S"))

    def test_names_the_tax_rate(self):
        named = "\u201cLoss Pots\u201d and without the exemption order, \u00d7 <span data-tax-rate>%s</span>." % UNKNOWN
        self.assertIn(named, tab(example()))


class YearTest(unittest.TestCase):
    """What the section of a year holds: one for each securities account."""

    def setUp(self):
        self.tab = tab(example())
        # without the windows: each has tables of its own
        years = sections_of(re.sub(r"<pp-dialog.*?</pp-dialog>", "WINDOW", self.tab, flags=re.DOTALL))
        self.accounts = sections_of(inside_of(years[1]))
        self.lines = [line for account in self.accounts for line in lines_of(account)]

    def test_a_section_for_each_account_with_its_sums(self):
        names = ("Vorabpauschale", "Exemption order", "Tax owed")
        sums = " \u00b7 ".join("%s %s EUR" % (name, UNKNOWN) for name in names)

        self.assertEqual(summaries_of("".join(self.accounts)), ["Depot P " + sums, "Depot Q " + sums])
        for name, account in zip(("2024/P", "2024/Q"), self.accounts):
            line = account.split("</summary>")[0]
            # it can be hidden by its name
            self.assertTrue(line.startswith('<details class="pp-section" data-tax-section="%s">' % name))
            self.assertEqual(figures_of(line), [(name, figure) for figure in SUMS])
            self.assertIn('data-tax-attention="%s" hidden></span>' % name, line)
            # below it when its tax is paid
            self.assertIn('<span data-tax-due="%s"></span>' % name, account)

    def test_its_securities_are_in_it(self):
        for name, account in zip(("2024/P", "2024/Q"), self.accounts):
            self.assertEqual(
                columns_of(account),
                ["Security", "Vorabpauschale (EUR)", "Taxable (EUR)", "Losses (EUR)", "Exemption order (EUR)"]
                + ["Tax owed (EUR)", "Status", "", "Remark"],
            )
            (line,) = lines_of(account)
            self.assertEqual(text_of(line[0]), "Example ETF")
            self.assertIn('data-tax-line="%s/S"' % name, line[0])
            # what the exemption order covers of a security is entered
            self.assertEqual(
                figures_of("".join(line)), [(name + "/S", figure) for figure in NAMES if figure != "exempted"]
            )

    def test_a_field_for_the_exemption_order_of_every_security(self):
        place = columns_of(self.accounts[0]).index("Exemption order (EUR)")

        for line, of in zip(self.lines, (("2024/P/S", "Depot P"), ("2024/Q/S", "Depot Q"))):
            self.assertEqual(
                line[place],
                '<input type="text" value="" class="pp-input pp-number" placeholder="0.00" data-tax-order="%s"'
                ' aria-label="Exemption order: Example ETF, %s, 2024">' % of,
            )
            self.assertEqual("".join(line).count("<input"), 2)
        self.assertIn("Enter for each security how much of it was used.", text_of(self.tab))

    def test_each_line_has_a_field_for_a_remark(self):
        self.assertEqual([line[-1] for line in self.lines], [remark_field(line) for line in ("2024/P/S", "2024/Q/S")])

    def test_a_security_says_its_type_and_how_its_tax_stands(self):
        security = self.lines[0]

        self.assertIn('<span data-tax-type-name="S"></span>', security[0])
        self.assertIn('data-tax-status="2024/P/S"', security[6])
        self.assertEqual(security[7], "WINDOW")

    def test_the_last_line_is_the_account_as_a_whole(self):
        for name, account in zip(("2024/P", "2024/Q"), self.accounts):
            (total,) = lines_of(account, "tfoot")

            self.assertEqual(text_of(total[0]), "Total")
            self.assertEqual(figures_of("".join(total)), [(name, figure) for figure in NAMES])
            # what counts is entered for each security on its own
            self.assertIn('data-tax-reset-all="%s">Reset all</button>' % name, total[7])
            self.assertEqual(total[8], remark_field(name))

    def test_only_what_was_held_at_the_end_of_a_year(self):
        # everything bank P has is sold before the end of 2024
        shown = tab(example(booking(SELL, "2024-11-01", "90", ETF, P)))
        self.assertEqual(re.findall(r'data-tax-section="(\d+/\w+)"', shown), ["2025/Q", "2024/Q", "2023/P"])


class WindowTest(unittest.TestCase):
    """What can be entered for a security in a securities account for a year."""

    def setUp(self):
        self.tab = tab(example())
        self.window = window(self.tab, "2024/Q/S")

    def test_names_the_shares_and_the_years(self):
        self.assertIn('<pp-dialog label="Details" heading="Example ETF: base rate of 2024">', self.window)
        self.assertEqual(
            [text_of(value) for value in re.findall(r"<dt>.*?</dd>", self.window)],
            ["Securities account Depot Q", "Type", "Shares at the end of 2024 60", "Virtual gain in " + UNKNOWN]
            + ["Tax is paid in " + UNKNOWN],
        )
        # the type is chosen in the tab for it, once for every year
        self.assertIn('<dt>Type</dt><dd><span data-tax-type-name="S"></span></dd>', self.window)
        self.assertNotIn("<select", self.window)
        # filled by the script: of this security alone
        self.assertIn('<span data-tax-received-in="2024/Q/S">', self.window)
        self.assertIn('<span data-tax-paid-in="2024/Q/S">', self.window)

    def test_its_only_field_is_what_counts(self):
        named = re.findall(r'<label for="([^"]*)">([^<]*)</label>', self.window)
        self.assertEqual(named, [("tax-counted-2024/Q/S", "Vorabpauschale that counts (EUR)")])
        self.assertEqual(self.tab.count(' id="tax-counted-2024/Q/S"'), 1)
        self.assertEqual(self.window.count("<input"), 1)
        self.assertIn(
            "Enter the exemption order in the line of the security, and losses in the tab \u201cLoss Pots\u201d.",
            self.window,
        )

    def test_what_counts_starts_with_what_was_calculated(self):
        place = self.window[self.window.index('data-tax-counted="2024/Q/S"') : self.window.index("<h3>Calculation")]

        self.assertIn('value="105.80"', place)
        self.assertEqual(re.findall(r'data-part="(\w+)"', place), ["counted", "zero", "reset"])
        self.assertIn('title="It was not taxed, so a sale does not deduct it" data-part="zero">Zero</button>', place)

    def test_what_is_said_about_the_year(self):
        self.assertIn(
            "Bought during the year: only the months from the purchase on count.", window(self.tab, "2023/P/S")
        )
        self.assertIn("Year not over: latest price.", window(self.tab, "2025/P/S"))
        # the first purchase was in an earlier year
        self.assertNotIn("Bought during the year", self.window)

    def test_what_cannot_be_calculated_can_be_entered(self):
        shown = window(tab(without_the_first_prices()), "2024/P/S")

        self.assertIn('value="" class="pp-input pp-number" placeholder="%s"' % UNKNOWN, shown)
        self.assertIn("No price at the start of the year, or no exchange rate for it.", shown)

    def test_a_distribution_that_cannot_be_counted(self):
        """The sample has a dividend; in a currency without an exchange rate it is left out and named."""
        file = load_document()
        (dividend,) = [t for t in file.transactions if t.kind is TransactionKind.DIVIDEND]
        foreign = replace(dividend, amount=replace(dividend.amount, currency="CHF"), units=())
        shown = tab(replace(file, transactions=tuple(foreign if t is dividend else t for t in file.transactions)))
        self.assertIn("A distribution could not be counted.", window(shown, "2023/P1/S1"))


class CalculationTest(unittest.TestCase):
    """Each step with its rule, its figures and its result."""

    def steps(self, file, row_id: str) -> dict:
        """Name -> [rule, with the figures, result]."""
        lines = lines_of(table_after(window(tab(file), row_id), "<h3>Calculation</h3>"))
        parts = [re.fullmatch(r'(.*?)<div class="pp-muted">(.*?)</div>', line[0]).groups() for line in lines]
        return {name: [rule, *line[1:]] for (name, rule), line in zip(parts, lines)}

    def test_is_written_out(self):
        steps = self.steps(example(), "2023/P/S")

        self.assertEqual(
            list(steps),
            ["Base income per share", "Gain per share", "Vorabpauschale per share", "Vorabpauschale (EUR)"]
            + ["Taxable", "Tax"],
        )
        self.assertEqual(
            steps["Base income per share"],
            ["First price \u00d7 70 % \u00d7 base rate", "95.0000 \u00d7 70 % \u00d7 2.55 %", "1.6958"],
        )
        self.assertEqual(
            steps["Gain per share"],
            ["Last price \u2212 first price + distributions per share", "110.0000 \u2212 95.0000 + 0.0000", "15.0000"],
        )
        self.assertEqual(
            steps["Vorabpauschale per share"][1:], ["max(0; min(1.6958; 15.0000) \u2212 0.0000)", "1.6958"]
        )
        # ten months of the first purchase, four of the second one
        self.assertEqual(
            steps["Vorabpauschale (EUR)"][1:],
            ["1.6958 \u00d7 100 \u00d7 10/12 + 1.6958 \u00d7 50 \u00d7 4/12", "169.58"],
        )

    def test_the_last_steps_are_filled_by_the_scripts(self):
        steps = self.steps(example(), "2023/P/S")

        self.assertEqual(figures_of("".join(steps["Taxable"])), [("2023/P/S", "lumpSum"), ("2023/P/S", "taxable")])
        self.assertIn('<span data-tax-free="S">', steps["Taxable"][1])
        self.assertEqual(
            figures_of("".join(steps["Tax"])),
            [("2023/P/S", name) for name in ("taxable", "losses", "exempted", "tax")],
        )
        self.assertEqual(steps["Tax"][0], "(Taxable \u2212 losses \u2212 exemption order) \u00d7 tax rate")
        self.assertIn("<span data-tax-rate>", steps["Tax"][1])

    def test_distributions_are_deducted(self):
        # the dividend of the sample is above the base income
        steps = self.steps(load_document(), "2023/P1/S1")
        self.assertEqual(
            steps["Vorabpauschale per share"][1:], ["max(0; min(0.8925; 9.0000) \u2212 1.0000)", "0.0000"]
        )

    def test_says_why_it_ends_early(self):
        steps = self.steps(without_the_first_prices(), "2024/P/S")

        self.assertEqual(list(steps), ["Vorabpauschale per share", "Taxable", "Tax"])
        self.assertEqual(
            steps["Vorabpauschale per share"],
            ["No price at the start of the year, or no exchange rate for it.", "", UNKNOWN],
        )


class EmptyTest(unittest.TestCase):
    def test_without_transactions(self):
        shown = tab(replace(load_document(), transactions=()))
        self.assertEqual(text_of(shown), "The file has no transactions with securities.")

    def test_without_shares_at_the_end_of_a_year(self):
        bookings = [booking(BUY, "2024-03-01", "5", ETF, P), booking(SELL, "2024-04-01", "5", ETF, P)]
        shown = tab(document(bookings, "2024-06-01"))
        self.assertEqual(text_of(shown), "No securities were held at the end of a year since 2018.")


if __name__ == "__main__":
    unittest.main()
