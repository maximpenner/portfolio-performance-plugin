"""The tab "Tax Rate": the tax rate, and the base rate of a year for which ``rules.py`` has none."""

import re
import unittest
from dataclasses import replace

from example import example
from page_parts import UNKNOWN, content_of, render, tab_of, text_of
from support import load_document, without_base_rates

from parse import Format


def tab(file) -> str:
    return tab_of(render(file), "Tax Rate")


class TaxRateTabTest(unittest.TestCase):
    def test_the_tax_rate_and_a_button_for_each_usual_one(self):
        shown = tab(example())
        self.assertIn("Every tab calculates with this tax rate.", shown)
        self.assertIn('value="26.375" class="pp-input pp-number" id="tax-rate" data-tax-part="tax-rate"', shown)

        button = (
            '<button type="button" class="pp-button" data-tax-percent="%s" aria-pressed="false">%s %%</button>'
        )
        # without church tax, with 8 % and 9 % of it, and none at all
        rates = ("26.375", "27.8186", "27.9951", "0")
        self.assertIn("".join(button % (rate, rate) for rate in rates), shown)
        self.assertIn("With church tax it is 27.8186 % (church tax of 8 %) or 27.9951 % (9 %).", shown)

        german = example()
        german = replace(german, gui=replace(german.gui, format=Format(",", ".", "dd.MM.yyyy")))
        self.assertIn(button % ("26.375", "26,375"), tab(german))

    def test_it_is_entered_in_this_tab_only(self):
        self.assertEqual(content_of(render(example())).count("Tax rate in %"), 1)

    def test_a_field_for_each_year_without_a_base_rate(self):
        with without_base_rates(2024, 2025):
            shown = tab(example())

        self.assertEqual(
            re.findall(r'<label for="([^"]*)">([^<]*)</label>', shown),
            [
                ("tax-rate", "Tax rate in %"),
                ("tax-base-rate-2024", "Base rate of 2024 in %"),
                ("tax-base-rate-2025", "Base rate of 2025 in %"),
            ],
        )
        self.assertEqual(
            re.findall(r'<input[^>]*placeholder="([^"]*)" id="([^"]*)" data-tax-base-rate="(\d+)"', shown),
            [(UNKNOWN, "tax-base-rate-%d" % year, str(year)) for year in (2024, 2025)],
        )
        # Python calculates with it
        self.assertIn('data-tax-notice="open-again" hidden>You have changed something. Open the plugin again', shown)

    def test_no_field_for_a_base_rate_that_is_known(self):
        shown = tab(example())
        self.assertNotIn("Base rate", shown)
        self.assertNotIn("open-again", shown)

    def test_without_transactions(self):
        shown = tab(replace(load_document(), transactions=()))
        self.assertEqual(text_of(shown), "The file has no transactions with securities.")


if __name__ == "__main__":
    unittest.main()
