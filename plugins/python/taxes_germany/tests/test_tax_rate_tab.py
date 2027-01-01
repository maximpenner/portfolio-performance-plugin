"""The tab "Tax Rate": the two rates of the tax, and the base rate of a year for which ``rules.py`` has none."""

import re
import unittest
from dataclasses import replace

from example import example
from page_parts import UNKNOWN, content_of, render, tab_of
from support import without_base_rates

from parse import Format


def tab(file) -> str:
    return tab_of(render(file), "Tax Rate")


class TaxRateTabTest(unittest.TestCase):
    def test_a_field_for_each_rate_with_a_button_for_the_usual_one_and_for_none(self):
        shown = tab(example())
        self.assertIn("The tax you owe is calculated as a bank does: first the flat tax, rounded to whole cents", shown)
        self.assertIn("Together they are <span data-tax-rate>%s</span>, but the tax often differs" % UNKNOWN, shown)
        field = 'value="%s" class="pp-input pp-number" id="tax-rate-%s" data-tax-rate-of="%s"'
        button = (
            '<button type="button" class="pp-button" data-tax-percent="%s" aria-pressed="false">%s %%</button>'
        )

        for name, usual in (("flatTax", "25"), ("surcharge", "5.5")):
            # the usual rate stands in the field, and its buttons follow it
            self.assertIn(field % (usual, name, name) + ">" + button % (usual, usual) + button % ("0", "0"), shown)
        self.assertEqual(shown.count("<button"), 4)

        german = example()
        german = replace(german, gui=replace(german.gui, format=Format(",", ".", "dd.MM.yyyy")))
        self.assertIn(button % ("5.5", "5,5"), tab(german))

    def test_they_are_entered_in_this_tab_only(self):
        page = content_of(render(example()))
        self.assertEqual((page.count("Flat tax in %"), page.count("Solidarity surcharge in %")), (1, 1))

    def test_church_tax_is_not_covered(self):
        self.assertNotIn("church", render(example()).lower())

    def test_a_field_for_each_year_without_a_base_rate(self):
        with without_base_rates(2024, 2025):
            shown = tab(example())

        self.assertEqual(
            re.findall(r'<label for="([^"]*)">([^<]*)</label>', shown),
            [
                ("tax-rate-flatTax", "Flat tax in %"),
                ("tax-rate-surcharge", "Solidarity surcharge in %"),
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


if __name__ == "__main__":
    unittest.main()
