"""The tab "Exemption Order": the years of each bank, with the amount that can be entered for them.

A script writes its figures.
"""

import re
import unittest

from example import ETF, Q, example
from page_parts import columns_of, figures_of, lines_of, render, summaries_of, tab_of, text_lines_of, text_of
from support import PLUGIN, SELL, booking


def tab(file) -> str:
    return tab_of(render(file), "Exemption Order")


def _script() -> str:
    return (PLUGIN / "rendering" / "exemption_tab.js").read_text(encoding="utf-8")


def account(shown: str, name: str) -> str:
    start = shown.index("<summary>" + name)
    return shown[start : shown.index("</details>", start)]


class ExemptionTabTest(unittest.TestCase):
    def setUp(self):
        self.tab = tab(example())

    def test_a_section_for_each_account_and_none_for_all_banks_abroad(self):
        now = "%s Used in 2025 \u2013 EUR \u00b7 Not used \u2013 EUR \u00b7 abroad"
        sums = "Exemption order in 2025 \u2013 EUR \u00b7 Used \u2013 EUR \u00b7 Not used \u2013 EUR"
        together = "All securities accounts " + sums
        self.assertEqual(summaries_of(self.tab), [now % "Depot P", now % "Depot Q", together])
        # the script of the loss pots says which one is abroad
        places = re.findall(r'<span data-tax-abroad="(\w+)" hidden>([^<]*)</span>', self.tab)
        self.assertEqual(places, [("P", " \u00b7 abroad"), ("Q", " \u00b7 abroad")])

    def test_the_line_of_an_account_has_what_is_used_now(self):
        summary = account(self.tab, "Depot Q").split("</summary>")[0]
        self.assertEqual(figures_of(summary), [("pots/2025/Q", "exempted"), ("pots/2025/Q", "orderLeft")])

    def test_a_line_for_each_year_the_latest_on_top(self):
        def years(shown, name):
            return [line[0] for line in text_lines_of(account(shown, name))]

        # the Vorabpauschale of the running year is taxed in the next one: its order can be entered already
        both = (years(self.tab, "Depot P"), years(self.tab, "Depot Q"))
        self.assertEqual(both, (["2026", "2025", "2024", "2023"], ["2026", "2025", "2024"]))
        # nothing is held any more: nothing is taxed in the next year
        sold = tab(example(booking(SELL, "2025-05-21", "30", ETF, Q, amount="4200", uuid="rest")))
        self.assertEqual(years(sold, "Depot Q"), ["2025", "2024"])

    def test_the_last_section_adds_up_the_accounts_year_by_year(self):
        together = account(self.tab, "All securities accounts")
        # set apart from the accounts, and after them
        self.assertEqual(self.tab.count('<div class="tax-apart"><details'), 1)
        self.assertGreater(self.tab.index('<div class="tax-apart">'), self.tab.index("<summary>Depot Q"))
        names = [("orders/2025", "order"), ("orders/2025", "exempted"), ("orders/2025", "orderLeft")]
        self.assertEqual(figures_of(together.split("</summary>")[0]), names)
        # every year of one of them, the latest on top; nothing is entered here
        self.assertEqual([line[0] for line in text_lines_of(together)], ["2026", "2025", "2024", "2023"])
        columns = columns_of(account(self.tab, "Depot P"))
        self.assertEqual(columns_of(together), columns + ["Securities accounts in the sums"])
        line = lines_of(together)[1]
        self.assertEqual(figures_of("".join(line)), names)
        # the script names the accounts that have an amount in the year
        self.assertEqual(line[-1], '<span class="tax-words" data-tax-accounts="orders/2025"></span>')
        self.assertEqual(together.count("data-tax-accounts="), 4)
        self.assertNotIn("data-tax-accounts=", account(self.tab, "Depot P"))
        self.assertNotIn("<input", together)

    def test_the_columns_are_the_amount_and_what_is_used_of_it(self):
        names = ["Exemption order", "Used", "Not used"]
        self.assertEqual(columns_of(account(self.tab, "Depot P")), ["Year"] + [name + " (EUR)" for name in names])

    def test_the_amount_of_a_year_is_entered(self):
        line = lines_of(account(self.tab, "Depot Q"))[2]

        self.assertEqual(
            line[1],
            '<input type="text" value="" class="pp-input pp-number" placeholder="0.00" data-tax-order="2024/Q"'
            ' aria-label="Exemption order: 2024">',
        )
        self.assertEqual("".join(line).count("<input"), 1)
        # the script connects it: without an entry there is no order
        self.assertIn("page.all('[data-tax-order]')", _script())
        self.assertNotIn("placeholder", _script())

    def test_the_figures_of_a_year(self):
        line = "".join(lines_of(account(self.tab, "Depot P"))[2])
        self.assertEqual(figures_of(line), [("pots/2024/P", "exempted"), ("pots/2024/P", "orderLeft")])

    def test_says_how_it_is_used(self):
        above = text_of(self.tab[: self.tab.index("<details")])

        names = ["How it is used", "Which year", "Bank abroad", "Below zero", "All securities accounts"]
        self.assertEqual(re.findall(r"<dt>([^<]*)</dt>", self.tab), names)
        for part in (
            "By date, for every Vorabpauschale, dividend, interest and sale, on what the losses",
            "A loss later in the year frees it again.",
            "so it uses the order of that year.",
            "The amounts of all banks abroad are added up, because they are in one tax return.",
            "What it covers of each gain is in the tab \u201cTaxable Events\u201d, line by line.",
            "if you entered more for single lines in the tab \u201cTaxable Events\u201d than the bank has.",
            "The last section adds up the amounts of all of them, year by year.",
            "\u201cSecurities accounts in the sums\u201d names the accounts that have an amount in the year, or "
            "used one.",
        ):
            self.assertIn(part, above)


if __name__ == "__main__":
    unittest.main()
