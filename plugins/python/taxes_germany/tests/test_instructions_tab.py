"""The tab "Instructions": short, right, and every tab and button it names is there under this name."""

import re
import unittest
from decimal import Decimal as D

from example import example
from page_parts import (
    UNKNOWN,
    columns_of,
    content_of,
    render,
    summaries_of,
    tab_of,
    table_after,
    text_lines_of,
    text_of,
)
from support import run, tax_on, with_entries, without_base_rates

from calculating.lump_sum import rules
from page_scripts import needs_engine
from rendering import labels


class InstructionsTabTest(unittest.TestCase):
    def setUp(self):
        self.html = render(example())
        self.tab = tab_of(self.html, "Instructions")

    def test_a_section_for_each_question(self):
        self.assertEqual(
            summaries_of(self.tab),
            [
                "What the Vorabpauschale is",
                "Base rates and timing",
                "Example",
                "How to use the plugin",
                "How payments are assigned",
                "When a tax counts as paid",
            ],
        )

    def test_says_what_to_do_in_every_other_tab(self):
        tabs = re.findall(r'<pp-tab label="([^"]*)"', content_of(self.html))
        start = self.tab.index("<summary>How to use the plugin</summary>")
        listed = self.tab[start : self.tab.index("</dl>", start)]
        self.assertEqual(["Instructions"] + re.findall(r"<dt>([^<]*)</dt>", listed), tabs)

    def test_what_it_names_is_in_the_page(self):
        content = content_of(self.html)
        others = content.replace(self.tab, "")
        shown = set(re.findall(r">([^<>]+)<", others)) | set(re.findall(r'<pp-tab label="([^"]*)"', content))
        # a button that opens a window
        shown |= set(re.findall(r'<pp-dialog label="([^"]*)"', content))
        # a column of amounts has the currency behind its name
        shown |= {name.replace(" (EUR)", "") for name in shown}

        named = set(re.findall("\u201c([^\u201d]*)\u201d", text_of(self.tab)))
        self.assertGreater(len(named), 5)
        self.assertEqual(
            named - shown,
            {
                # what a note says
                "Vorabpauschale 2024",
                # written by the scripts: behind each suggestion, and beside a payment that is assigned
                labels.PAGE_TEXTS["accept"],
                labels.PAGE_TEXTS["change"],
                # the status of a tax
                labels.PAGE_TEXTS["status"]["differs"],
                # another plugin
                "All Transactions",
            },
        )
        # the button beside a payment, before and after it was assigned
        self.assertIn(
            "Click \u201cAssign\u201d next to any other payment, and choose what it was for. To correct it later, "
            "click \u201cChange\u201d.",
            text_of(self.tab),
        )

    def test_the_example_is_the_law(self):
        text = text_of(self.tab)
        rate, exemption = rules.BASE_RATES[2023], rules.PARTIAL_EXEMPTIONS[rules.FundType.EQUITY]
        per_share = 100 * rules.BASE_INCOME_SHARE * rate
        received = rules.received_on(2023)
        taxable = per_share * 100 * (1 - exemption)
        flat = (taxable * rules.FLAT_TAX).quantize(D("0.01"))
        self.assertLess(per_share, 120 - 100)

        for figure in (
            "The base rate is %s %%" % (rate * 100).normalize(),
            "%s EUR per share, %.2f EUR in all" % (per_share.normalize(), per_share * 100),
            "%d January %d The virtual gain" % (received.day, received.year),
            "%d %% of it is tax-free, so %.2f EUR are taxable" % (exemption * 100, taxable),
            "Tax: %.2f EUR flat tax + %.2f EUR solidarity surcharge" % (flat, tax_on(taxable) - flat),
            "surcharge = %.2f EUR" % tax_on(taxable),
            "takes the %.2f EUR" % tax_on(taxable),
            "you pay them in %d, with the tax return for %d" % (rules.return_paid_in(2023), received.year),
            "= {:,.2f} EUR".format(D(12500) - 10000 - per_share * 100),
        ):
            self.assertIn(figure, text)

    @needs_engine
    def test_the_margin_is_the_one_of_the_calculation(self):
        examples = dict(labels.MARGIN)["Examples"]
        expected, lowest, highest, small, small_lowest, small_highest = map(float, re.findall(r"\d+\.\d+", examples))

        def is_paid(*pairs):
            return run(*(("ppTaxAssignment", "isAbout", pair) for pair in pairs))

        for tax, least, most in ((expected, lowest, highest), (small, small_lowest, small_highest)):
            self.assertEqual(is_paid((least, tax), (most, tax)), [True, True], tax)
            self.assertEqual(is_paid((least - 0.01, tax), (most + 0.01, tax)), [False, False], tax)


class YearsTest(unittest.TestCase):
    """The base rates, and what follows from them. They do not depend on the file."""

    def table(self, file) -> str:
        return table_after(tab_of(render(file), "Instructions"), "<summary>Base rates and timing")

    def test_which_year_is_which(self):
        table = self.table(example(today="2026-06-01"))

        self.assertEqual(
            columns_of(table),
            ["Base rate and actual gain of", "Base rate", "Virtual gain on", "Bank in Germany: tax is paid in"]
            + ["Bank abroad: tax is paid in"],
        )
        # the latest on top, from the running year back to the first one with a Vorabpauschale
        years = text_lines_of(table)
        self.assertEqual([line[0] for line in years], [str(year) for year in range(2026, 2017, -1)])
        self.assertEqual(
            years[2:5],
            [
                ["2024", "2.29 %", "01/02/2025", "January 2025, taken by the bank"]
                + ["2026, with the tax return for 2025"],
                ["2023", "2.55 %", "01/02/2024", "January 2024, taken by the bank"]
                + ["2025, with the tax return for 2024"],
                ["2022", "-0.05 %", "none, the base rate is not above zero", UNKNOWN, UNKNOWN],
            ],
        )

    def test_a_rate_that_is_not_known(self):
        with without_base_rates(2026):
            first = text_lines_of(self.table(example(today="2026-01-01")))[0]
        self.assertEqual(
            first, ["2026", UNKNOWN, "not known yet, see the tab \u201cTax Rate\u201d", UNKNOWN, UNKNOWN]
        )

    def test_a_rate_that_is_entered(self):
        with without_base_rates(2026):
            file = with_entries(example(today="2026-01-01"), baseRates={"2026": D("3.1")})
            first = text_lines_of(self.table(file))[0]
        self.assertEqual(first[:3], ["2026", "3.10 %", "01/04/2027"])


if __name__ == "__main__":
    unittest.main()
