"""The tab "Loss Pots": the years of each bank, with what can be entered for them.

A script writes its figures.
"""

import re
import unittest

from example import ETF, P, example
from page_parts import (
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
    window_of,
)
from support import BUY, PLUGIN, booking, document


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
        together = "All securities accounts Stock losses \u2013 EUR \u00b7 Other losses \u2013 EUR"
        self.assertEqual(summaries_of(self.tab), [now % "Depot P", now % "Depot Q", together])

    def test_the_script_says_which_one_is_abroad(self):
        places = re.findall(r'<span data-tax-abroad="(\w+)" hidden>([^<]*)</span>', self.tab)
        self.assertEqual(places, [("P", " \u00b7 abroad"), ("Q", " \u00b7 abroad")])
        self.assertIn("[data-tax-abroad]", _script())

    def test_the_line_of_an_account_has_what_is_left_now(self):
        summary = account(self.tab, "Depot Q").split("</summary>")[0]
        self.assertEqual(figures_of(summary), [("pots/2025/Q", "company"), ("pots/2025/Q", "other")])

    def test_a_line_for_each_year_from_the_first_transaction_to_the_next_year_the_latest_on_top(self):
        def years(name):
            return [line[0] for line in text_lines_of(account(self.tab, name))]

        # the next year is on top: it shows what is carried into it
        expected = (["2026", "2025", "2024", "2023"], ["2026", "2025", "2024"])
        self.assertEqual((years("Depot P"), years("Depot Q")), expected)

        def years_since(bought):
            only = booking(BUY, bought, "1", ETF, P, amount="100")
            return [line[0] for line in text_lines_of(table_after(tab(document([only], "2025-06-01")), "</summary>"))]

        self.assertEqual(years_since("2006-03-10")[-1], "2009")
        # later than today
        self.assertEqual(years_since("2026-03-10"), ["2026", "2025"])

    def test_the_columns(self):
        table = account(self.tab, "Depot P")
        # pot by pot: what it had, what came, what was used and what is left
        euro = ["Stock losses at the start", "New stock losses", "Stock losses used", "Stock losses at the end"]
        euro += ["Other losses at the start", "External losses", "New other losses", "Other losses used"]
        euro += ["Other losses at the end"]
        self.assertEqual(columns_of(table), ["Year"] + [name + " (EUR)" for name in euro] + ["", "Remark"])

    def test_what_can_be_entered_for_a_year(self):
        line = lines_of(account(self.tab, "Depot Q"))[2]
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

        with_a_field = [place for place, cell in enumerate(line) if "<input" in cell or "<textarea" in cell]
        self.assertEqual((len(line), with_a_field), (12, [1, 5, 6, 11]))
        # nothing is entered at first
        self.assertEqual(re.findall(r'value="([^"]*)" class="pp-input pp-number" placeholder="([^"]*)"', "".join(line)),
                         [("", "0.00")] * 3)

    def test_the_figures_of_a_year_and_the_button_for_its_window(self):
        line = "".join(lines_of(account(self.tab, "Depot P"))[2])
        names = ("companyNew", "companyUsed", "company", "otherNew", "otherUsed", "other")
        self.assertEqual(figures_of(line), [("pots/2024/P", name) for name in names])
        self.assertIn('data-tax-pots="2024/P">Details</button>', line)

    def test_a_year_has_a_remark_of_its_own(self):
        """Not the one of its Vorabpauschale, which is another line."""
        remarks = [line[-1] for line in lines_of(account(self.tab, "Depot P"))]
        fields = [remark_field("pots/%d/P" % year, "Depot P", str(year)) for year in (2026, 2025, 2024, 2023)]
        self.assertEqual(remarks, fields)

    def test_the_last_section_adds_up_the_accounts_year_by_year(self):
        together = account(self.tab, "All securities accounts")
        # set apart from the accounts, and after them
        self.assertEqual(self.tab.count('<div class="tax-apart"><details'), 1)
        self.assertGreater(self.tab.index('<div class="tax-apart">'), self.tab.index("<summary>Depot Q"))
        self.assertEqual(
            figures_of(together.split("</summary>")[0]), [("pots/2025", "company"), ("pots/2025", "other")]
        )
        # every year of one of them, the latest on top, with the columns of an account except for its button
        self.assertEqual([line[0] for line in text_lines_of(together)], ["2026", "2025", "2024", "2023"])
        columns = columns_of(account(self.tab, "Depot P"))
        self.assertEqual(columns_of(together), [name or "Securities accounts in the sums" for name in columns])
        line = lines_of(together)[2]
        # in place of the button, the script names the accounts that have an amount in the year
        self.assertEqual(line[-2], '<span class="tax-words" data-tax-accounts="pots/2024"></span>')
        self.assertEqual(together.count("data-tax-accounts="), 4)
        self.assertNotIn("data-tax-accounts=", account(self.tab, "Depot P"))
        names = ["companyStart", "companyNew", "companyUsed", "company"]
        names += ["otherStart", "external", "otherNew", "otherUsed", "other"]
        self.assertEqual(figures_of("".join(line)), [("pots/2024", name) for name in names])
        # only a remark can be entered
        self.assertNotIn("<input", together)
        self.assertEqual(line[-1], remark_field("pots/2024", "All securities accounts", "2024"))

    def test_says_what_is_entered(self):
        # above the sections: it is there without a click
        above = self.tab[: self.tab.index("<details")]
        listed = above[above.index("<h2>What to enter</h2>") :]
        # the fields; those at the start are one for each pot
        self.assertEqual(re.findall(r"<dt>([^<]*)</dt>", listed), ["Losses at the start", "External losses"])
        for part in ("losses from before the first transaction", "box spreads"):
            self.assertIn(part, text_of(listed))
        # and how the columns of a pot add up
        for part in (
            "What the losses cover of each gain is in the tab \u201cTaxable Events\u201d, line by line.",
            "plus the new losses from the sales in this file and the external losses, minus what was used.",
            "The last section adds up the loss pots and the external losses of all securities accounts, year by year.",
            "\u201cSecurities accounts in the sums\u201d names the accounts that have an amount in the year.",
        ):
            self.assertIn(part, text_of(above))

    def test_the_window_of_a_year(self):
        window = window_of(render(example()), "pots")
        columns = ["Date", "Type", "Security", "Taxable (EUR)", "Loss pots (EUR)", "Tax without exemption order (EUR)"]
        self.assertEqual(
            columns_of(table_after(window, 'data-tax-part="pots-steps"')),
            columns + ["Stock losses (EUR)", "Other losses (EUR)"],
        )
        # one table for every bank, also one abroad: each has its pots after every step
        self.assertEqual(re.findall(r'data-tax-part="([\w-]+)"', window), ["pots-values", "pots-steps"])
        self.assertEqual(re.findall(r'data-part="(\w+)"', window), ["bank", "year"])


if __name__ == "__main__":
    unittest.main()
