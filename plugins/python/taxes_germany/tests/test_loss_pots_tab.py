"""The tab "Loss Pots": the years of each bank, with what can be entered for them.

A script writes its figures.
"""

import re
import unittest
from dataclasses import replace

from example import ETF, P, example
from page_parts import columns_of, figures_of, lines_of, render, tab_of, table_after, text_lines_of, text_of, window_of
from support import BUY, PLUGIN, booking, document, load_document


def tab(file) -> str:
    return tab_of(render(file), "Loss Pots")


def _script() -> str:
    return (PLUGIN / "rendering" / "loss_pots_tab.js").read_text(encoding="utf-8")


def bank(shown: str, key: str) -> str:
    start = shown.index('data-tax-bank="%s"' % key)
    return shown[start : shown.index("</details>", start)]


class LossPotsTabTest(unittest.TestCase):
    def setUp(self):
        self.tab = tab(example())

    def test_a_section_for_each_bank_and_one_for_the_tax_return(self):
        self.assertEqual(re.findall(r'data-tax-bank="([^"]*)"', self.tab), ["P", "Q", "abroad"])
        names = [text_of(summary) for summary in re.findall(r"<summary>(.*?)</summary>", self.tab)]
        self.assertEqual(
            names,
            [
                "%s Stock losses \u2013 EUR \u00b7 Other losses \u2013 EUR" % name
                for name in ("Depot P", "Depot Q", "Banks abroad, tax return")
            ],
        )

    def test_the_line_of_a_bank_has_what_is_left_now(self):
        summary = bank(self.tab, "Q").split("</summary>")[0]
        self.assertEqual(figures_of(summary), [("pots/2025/Q", "company"), ("pots/2025/Q", "other")])
        summary = bank(self.tab, "abroad").split("</summary>")[0]
        self.assertEqual(figures_of(summary), [("pots/abroad/2025", "company"), ("pots/abroad/2025", "other")])

    def test_a_line_for_each_year_since_the_first_transaction(self):
        def years(key):
            return [line[0] for line in text_lines_of(table_after(bank(self.tab, key), "</summary>"))]

        self.assertEqual((years("P"), years("Q")), (["2023", "2024", "2025"], ["2024", "2025"]))
        # any of them can be abroad
        self.assertEqual(years("abroad"), ["2023", "2024", "2025"])

        def years_since(bought):
            only = booking(BUY, bought, "1", ETF, P, amount="100")
            return [line[0] for line in text_lines_of(table_after(tab(document([only], "2025-06-01")), "</summary>"))]

        self.assertEqual(years_since("2006-03-10")[0], "2009")
        # later than today
        self.assertEqual(years_since("2026-03-10"), ["2025"])

    def test_the_columns(self):
        table = table_after(bank(self.tab, "P"), "</summary>")
        euro = ["Stock losses at the start", "Other losses at the start", "Gains on stocks", "Other gains and income"]
        euro += ["External losses", "Tax without exemption order", "Stock losses at the end", "Other losses at the end"]
        self.assertEqual(columns_of(table), ["Year"] + [name + " (EUR)" for name in euro] + [""])

    def test_what_can_be_entered_for_a_year(self):
        line = lines_of(table_after(bank(self.tab, "Q"), "</summary>"))[0]
        fields = re.findall(r'data-part="(\w+)" aria-label="([^"]*)"', "".join(line))
        self.assertEqual(
            fields,
            [
                ("company", "Stock losses at the start: 2024"),
                ("other", "Other losses at the start: 2024"),
                ("external", "External losses: 2024"),
            ],
        )
        # the script connects each of them
        self.assertEqual(re.findall(r"setUp\(id, line, '(\w+)'", _script()), [name for name, _ in fields])

        with_a_field = [place for place, cell in enumerate(line) if "<input" in cell]
        self.assertEqual((len(line), with_a_field), (10, [1, 2, 5]))
        # nothing is entered at first
        self.assertEqual(re.findall(r'value="([^"]*)" class="pp-input pp-number" placeholder="([^"]*)"', "".join(line)),
                         [("", "0.00")] * 3)

    def test_the_figures_of_a_year_and_the_button_for_its_window(self):
        line = "".join(lines_of(table_after(bank(self.tab, "abroad"), "</summary>"))[1])
        names = ("companyGains", "otherGains", "tax", "company", "other")
        self.assertEqual(figures_of(line), [("pots/abroad/2024", name) for name in names])
        self.assertIn('data-tax-pots="abroad/2024">Details</button>', line)

    def test_says_what_is_entered(self):
        # above the sections: it is there without a click
        above = self.tab[: self.tab.index("<details")]
        listed = above[above.index("<h2>What to enter</h2>") :]
        # the fields; those at the start are one for each pot
        self.assertEqual(re.findall(r"<dt>([^<]*)</dt>", listed), ["Losses at the start", "External losses"])
        for part in ("those from before the first transaction", "box spreads"):
            self.assertIn(part, text_of(listed))

    def test_the_window_of_a_year(self):
        window = window_of(render(example()), "pots")
        self.assertEqual(
            columns_of(table_after(window, 'data-tax-part="pots-steps"')),
            ["Date", "Type", "Security", "Taxable (EUR)", "Loss pots (EUR)", "Tax without exemption order (EUR)"]
            + ["Stock losses (EUR)", "Other losses (EUR)"],
        )
        self.assertEqual(re.findall(r'data-part="(\w+)"', window), ["bank", "year"])

    def test_without_transactions(self):
        shown = tab(replace(load_document(), transactions=()))
        self.assertEqual(text_of(shown), "The file has no transactions with securities.")


if __name__ == "__main__":
    unittest.main()
