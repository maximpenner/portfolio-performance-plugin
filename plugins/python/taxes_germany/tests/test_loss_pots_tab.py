"""The tab "Loss Pots": the years of each bank, with what can be entered for them.

A script writes its figures.
"""

import re
import unittest
from dataclasses import replace

from example import ETF, P, example
from page_parts import (
    columns_of,
    figures_of,
    lines_of,
    render,
    summaries_of,
    tab_of,
    table_after,
    text_lines_of,
    text_of,
    window_of,
)
from support import BUY, PLUGIN, booking, document, load_document


def tab(file) -> str:
    return tab_of(render(file), "Loss Pots")


def _script() -> str:
    return (PLUGIN / "rendering" / "loss_pots_tab.js").read_text(encoding="utf-8")


def account(shown: str, name: str) -> str:
    start = shown.index("<summary>" + name)
    return shown[start : shown.index("</details>", start)]


class LossPotsTabTest(unittest.TestCase):
    def setUp(self):
        self.tab = tab(example())

    def test_a_section_for_each_account_and_none_for_all_banks_abroad(self):
        now = "%s Stock losses \u2013 EUR \u00b7 Other losses \u2013 EUR \u00b7 abroad"
        self.assertEqual(summaries_of(self.tab), [now % "Depot P", now % "Depot Q"])

    def test_the_script_says_which_one_is_abroad(self):
        places = re.findall(r'<span data-tax-abroad="(\w+)" hidden>([^<]*)</span>', self.tab)
        self.assertEqual(places, [("P", " \u00b7 abroad"), ("Q", " \u00b7 abroad")])
        self.assertIn("[data-tax-abroad]", _script())

    def test_the_line_of_an_account_has_what_is_left_now(self):
        summary = account(self.tab, "Depot Q").split("</summary>")[0]
        self.assertEqual(figures_of(summary), [("pots/2025/Q", "company"), ("pots/2025/Q", "other")])

    def test_a_line_for_each_year_since_the_first_transaction_the_latest_on_top(self):
        def years(name):
            return [line[0] for line in text_lines_of(account(self.tab, name))]

        self.assertEqual((years("Depot P"), years("Depot Q")), (["2025", "2024", "2023"], ["2025", "2024"]))

        def years_since(bought):
            only = booking(BUY, bought, "1", ETF, P, amount="100")
            return [line[0] for line in text_lines_of(table_after(tab(document([only], "2025-06-01")), "</summary>"))]

        self.assertEqual(years_since("2006-03-10")[-1], "2009")
        # later than today
        self.assertEqual(years_since("2026-03-10"), ["2025"])

    def test_the_columns(self):
        table = account(self.tab, "Depot P")
        euro = ["Stock losses at the start", "Other losses at the start", "Gains on stocks", "Other gains and income"]
        euro += ["External losses", "Tax without exemption order", "Stock losses at the end", "Other losses at the end"]
        self.assertEqual(columns_of(table), ["Year"] + [name + " (EUR)" for name in euro] + [""])

    def test_what_can_be_entered_for_a_year(self):
        line = lines_of(account(self.tab, "Depot Q"))[1]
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
        set_up = re.findall(r"setUp\(id, line, '(\w+)'", _script())
        self.assertEqual(set_up, [name for name, _ in fields])

        with_a_field = [place for place, cell in enumerate(line) if "<input" in cell]
        self.assertEqual((len(line), with_a_field), (10, [1, 2, 5]))
        # nothing is entered at first
        self.assertEqual(re.findall(r'value="([^"]*)" class="pp-input pp-number" placeholder="([^"]*)"', "".join(line)),
                         [("", "0.00")] * 3)

    def test_the_figures_of_a_year_and_the_button_for_its_window(self):
        line = "".join(lines_of(account(self.tab, "Depot P"))[1])
        names = ("companyGains", "otherGains", "tax", "company", "other")
        self.assertEqual(figures_of(line), [("pots/2024/P", name) for name in names])
        self.assertIn('data-tax-pots="2024/P">Details</button>', line)

    def test_says_what_is_entered(self):
        # above the sections: it is there without a click
        above = self.tab[: self.tab.index("<details")]
        listed = above[above.index("<h2>What to enter</h2>") :]
        # the fields; those at the start are one for each pot
        self.assertEqual(re.findall(r"<dt>([^<]*)</dt>", listed), ["Losses at the start", "External losses"])
        for part in ("losses from before the first transaction", "box spreads"):
            self.assertIn(part, text_of(listed))

    def test_the_window_of_a_year(self):
        window = window_of(render(example()), "pots")
        columns = ["Date", "Type", "Security", "Taxable (EUR)", "Loss pots (EUR)", "Tax without exemption order (EUR)"]
        self.assertEqual(
            columns_of(table_after(window, 'data-tax-part="pots-steps"')),
            columns + ["Stock losses (EUR)", "Other losses (EUR)"],
        )
        # several banks abroad use their losses together
        self.assertEqual(columns_of(table_after(window, 'data-tax-part="pots-share"')), columns)
        self.assertEqual(re.findall(r'data-part="(\w+)"', window), ["bank", "year"])

    def test_without_transactions(self):
        shown = tab(replace(load_document(), transactions=()))
        self.assertEqual(text_of(shown), "The file has no transactions with securities.")


if __name__ == "__main__":
    unittest.main()
