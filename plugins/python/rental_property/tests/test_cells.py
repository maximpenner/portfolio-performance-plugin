"""What the script of the page does with its fields, cells, charts and table: ``cells.js``, run with ``page.js``.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import unittest
from dataclasses import replace

from support import GERMAN, PLUGIN, SHARED, data_of, made_of, render

from page_scripts import needs_engine, run_scripts

from calculating import EXAMPLE

SCRIPTS = (
    SHARED / "web" / "pp-fields.js",
    PLUGIN / "calculating" / "plan.js",
    PLUGIN / "tests" / "page.js",
)
PAGE = "ppPropertyPage"


def pages_of(html: str, *steps, state=None) -> list:
    """What the page shows when it is opened, and after each step: the name of a function of ``page.js`` and what
    it is called with."""
    script = (PLUGIN / "rendering" / "cells.js").read_text(encoding="utf-8")
    calls = [[PAGE, "open", [script, data_of(html), made_of(html), state]]]
    calls += [[PAGE, step[0], list(step[1:])] for step in steps]
    return run_scripts(SCRIPTS, calls)


@needs_engine
class OpenedTest(unittest.TestCase):
    """The page as it is opened, with the example of the document."""

    @classmethod
    def setUpClass(cls):
        (cls.page,) = pages_of(render())

    def test_the_tiles_and_the_summary_have_their_figures(self):
        texts = self.page["texts"]

        self.assertEqual(texts["figures.gain"], "+78,033.40 EUR")
        self.assertEqual(texts["figures.returnOnEquity"], "+3.12 %")
        self.assertEqual(texts["figures.cashFlowPerMonth"], "\u2212412.02 EUR")
        self.assertEqual(texts["figures.paymentPerMonth"], "1,558.33 EUR")
        self.assertEqual(texts["figures.price"], "400,000.00 EUR")
        self.assertEqual(texts["figures.equityShare"], "25.0 %")
        self.assertEqual(texts["figures.netYield"], "2.36 %")
        self.assertEqual(texts["figures.priceToRent"], "27.8")
        self.assertEqual(texts["figures.remainingDebt"], "206,104.58 EUR")
        # no cell is left without its figure
        self.assertNotIn("\u2013", texts.values())
        self.assertNotIn("", texts.values())

    def test_a_gain_is_green_and_a_loss_red(self):
        colors = self.page["colors"]

        self.assertEqual(colors["figures.gain"], ["pp-positive"])
        self.assertEqual(colors["figures.cashFlowPerMonth"], ["pp-negative"])
        self.assertEqual(colors["figures.price"], [])

    def test_the_table_has_a_row_for_every_year(self):
        rows = self.page["tables"]["years"]

        self.assertEqual(len(rows), 15)
        self.assertEqual(
            [cell["text"] for cell in rows[0]],
            [
                "2027",
                "400,000.00",
                "340,000.00",
                "14,400.00",
                "4,000.00",
                "11,789.85",
                "6,910.15",
                "\u22127,989.85",
                "\u22123,355.74",
                "\u22124,944.26",
            ],
        )
        # a figure is aligned like the heading of its column, and the cash flow has its color
        self.assertEqual(rows[0][0]["classes"], [""])
        self.assertEqual(rows[0][1]["classes"], ["pp-number"])
        self.assertEqual(rows[0][9]["classes"], ["pp-number", "pp-negative"])
        self.assertEqual(rows[14][0]["text"], "2041")

    def test_the_sums_below_the_table_have_no_currency(self):
        texts = self.page["texts"]

        self.assertEqual(texts["sums.rent"], "231,795.30")
        self.assertEqual(texts["sums.interest"], "146,604.58")
        self.assertEqual(texts["sums.cashFlow"], "\u221280,249.60")

    def test_every_chart_is_drawn_with_its_figures(self):
        charts = self.page["charts"]

        self.assertEqual(set(charts), {"value", "loan", "flows", "cashFlow"})
        self.assertEqual(charts["value"]["categories"], [str(year) for year in range(2027, 2043)])
        self.assertEqual([len(series["values"]) for series in charts["value"]["series"]], [16, 16])
        labels = [series["label"] for series in charts["value"]["series"]]
        self.assertEqual(labels, ["Property value", "Remaining debt"])
        self.assertEqual(charts["value"]["series"][0]["values"][0], 400000)
        self.assertEqual(charts["value"]["unit"], "EUR")
        for name in ("loan", "flows", "cashFlow"):
            self.assertEqual(len(charts[name]["categories"]), 15, name)
            for series in charts[name]["series"]:
                self.assertEqual(len(series["values"]), 15, name)
        self.assertTrue(charts["loan"]["stacked"])

    def test_no_notice_is_shown_and_nothing_is_kept_yet(self):
        self.assertEqual(self.page["notices"], [])
        self.assertEqual(self.page["saves"], 0)
        self.assertEqual(self.page["invalid"], [])


@needs_engine
class TypingTest(unittest.TestCase):
    def test_every_figure_and_chart_follows_while_typing(self):
        opened, typed = pages_of(render(), ("type", "rate", "6"))

        self.assertEqual(typed["texts"]["figures.paymentPerMonth"], "2,266.67 EUR")
        self.assertNotEqual(typed["texts"]["figures.gain"], opened["texts"]["figures.gain"])
        for name in ("value", "loan", "flows", "cashFlow"):
            self.assertNotEqual(typed["charts"][name]["series"], opened["charts"][name]["series"], name)
        self.assertNotEqual(typed["tables"]["years"][0], opened["tables"]["years"][0])
        # the field was not left: it still shows what was typed
        self.assertEqual(typed["values"]["rate"], "6")

    def test_more_years_are_more_rows_and_more_points(self):
        _, typed = pages_of(render(), ("type", "years", "20"))

        self.assertEqual(len(typed["tables"]["years"]), 20)
        self.assertEqual(len(typed["charts"]["value"]["categories"]), 21)
        self.assertEqual(len(typed["charts"]["cashFlow"]["series"][0]["values"]), 20)

    def test_an_entry_of_a_list_counts_at_once(self):
        opened, yearly, ignored = pages_of(render(), ("type", "payments", "yearly"), ("type", "loss", "ignored"))

        self.assertEqual(yearly["texts"]["figures.remainingDebt"], "208,789.37 EUR")
        self.assertNotEqual(ignored["texts"]["sums.tax"], yearly["texts"]["sums.tax"])
        self.assertEqual(ignored["tables"]["years"][0][8]["text"], "0.00")

    def test_a_figure_that_cannot_be_read_shows_no_result(self):
        for text in ("abc", "1..5", "-1", "101"):
            with self.subTest(text=text):
                _, typed = pages_of(render(), ("type", "rate", text))

                self.assertEqual(typed["invalid"], ["rate"])
                self.assertEqual(typed["notices"], ["no-result"])
                self.assertEqual(set(typed["texts"].values()), {"\u2013"})
                self.assertEqual(typed["tables"]["years"], [])
                for chart in typed["charts"].values():
                    self.assertEqual(chart["categories"], [])
                    self.assertEqual([series["values"] for series in chart["series"]], [[]] * len(chart["series"]))

    def test_the_limits_of_a_field_are_those_of_the_page(self):
        _, years, whole, fall, deep = pages_of(
            render(),
            ("type", "years", "61"),
            ("type", "years", "7.5"),
            ("type", "valueChange", "-3"),
            ("type", "valueChange", "-51"),
        )

        self.assertEqual(years["invalid"], ["years"])
        self.assertEqual(whole["invalid"], ["years"])
        # the years are still not readable, a fall of the value is
        self.assertEqual(fall["invalid"], ["years"])
        self.assertEqual(deep["invalid"], ["years", "valueChange"])

    def test_a_fall_of_the_value_can_be_entered(self):
        _, typed = pages_of(render(), ("type", "valueChange", "-2"))

        self.assertEqual(typed["invalid"], [])
        self.assertEqual(typed["texts"]["figures.valueRise"], "\u221226.1 %")

    def test_an_empty_field_counts_as_the_example(self):
        opened, emptied, left = pages_of(render(), ("type", "rate", ""), ("leave", "rate"))

        self.assertEqual(emptied["texts"], opened["texts"])
        self.assertEqual(emptied["invalid"], [])
        self.assertEqual(left["values"]["rate"], "3.5")

    def test_nothing_to_buy_shows_no_result(self):
        _, land, both = pages_of(render(), ("type", "land", "0"), ("type", "building", "0"))

        self.assertEqual(land["notices"], [])
        self.assertEqual(both["notices"], ["no-result"])
        self.assertEqual(both["invalid"], [])

    def test_the_notices_of_the_calculation_are_shown(self):
        _, equity, sale = pages_of(render(), ("type", "equity", "500,000"), ("type", "years", "5"))

        self.assertEqual(equity["notices"], ["equity-above-cost"])
        self.assertEqual(sale["notices"], ["equity-above-cost", "sale-taxed"])

    def test_a_field_that_is_left_shows_how_it_was_read(self):
        _, typed, left = pages_of(render(), ("type", "land", "120000.50"), ("leave", "land"))

        self.assertEqual(typed["values"]["land"], "120000.50")
        self.assertEqual(left["values"]["land"], "120,000.5")

    def test_a_year_is_written_without_a_separator(self):
        _, _, left = pages_of(render(), ("type", "year", "2,030"), ("leave", "year"))

        self.assertEqual(left["values"]["year"], "2030")
        self.assertEqual(left["tables"]["years"][0][0]["text"], "2030")

    def test_figures_are_read_and_written_in_the_language_of_the_file(self):
        opened, typed, left = pages_of(render(number_format=GERMAN), ("type", "rate", "3,8"), ("leave", "land"))

        self.assertEqual(opened["values"]["land"], "100.000")
        self.assertEqual(opened["texts"]["figures.price"], "400.000,00 EUR")
        self.assertEqual(typed["invalid"], [])
        self.assertEqual(typed["kept"], {"purchase": {"rate": 3.8}})
        self.assertEqual(left["values"]["land"], "100.000")


@needs_engine
class KeepingTest(unittest.TestCase):
    def test_only_what_differs_from_the_example_is_kept(self):
        _, rate, years, back, choice = pages_of(
            render(),
            ("type", "rate", "4"),
            ("type", "years", "20"),
            ("type", "rate", "3.5"),
            ("type", "payments", "yearly"),
        )

        self.assertEqual(rate["kept"], {"purchase": {"rate": 4}})
        self.assertEqual(years["kept"], {"purchase": {"rate": 4, "years": 20}})
        self.assertEqual(back["kept"], {"purchase": {"years": 20}})
        self.assertEqual(choice["kept"], {"purchase": {"years": 20, "payments": "yearly"}})
        self.assertEqual(choice["saves"], 4)
        self.assertEqual(choice["notices"], [])

    def test_what_was_kept_is_in_the_fields_again(self):
        state = {"purchase": {"rate": 4.25, "years": 20, "payments": "yearly", "land": 150000, "year": 2031}}
        (opened,) = pages_of(render(), state=state)

        self.assertEqual(opened["values"]["rate"], "4.25")
        self.assertEqual(opened["values"]["years"], "20")
        self.assertEqual(opened["values"]["payments"], "yearly")
        self.assertEqual(opened["values"]["land"], "150,000")
        self.assertEqual(opened["values"]["year"], "2031")
        self.assertEqual(opened["values"]["building"], "300,000")
        self.assertEqual(len(opened["tables"]["years"]), 20)
        self.assertEqual(opened["texts"]["figures.price"], "450,000.00 EUR")

    def test_what_was_kept_and_cannot_stand_in_its_field_is_left_out(self):
        state = {"purchase": {"rate": 400, "years": "many", "payments": "weekly"}}
        (opened,) = pages_of(render(), state=state)

        self.assertEqual(opened["values"]["rate"], "3.5")
        self.assertEqual(opened["values"]["years"], "15")
        self.assertEqual(opened["values"]["payments"], "monthly")
        self.assertEqual(opened["notices"], [])

    def test_the_example_of_another_year_is_what_counts_without_an_entry(self):
        (opened,) = pages_of(render(replace(EXAMPLE, year=2030, years=12)))

        self.assertEqual(opened["tables"]["years"][0][0]["text"], "2030")
        self.assertEqual(len(opened["tables"]["years"]), 12)

    def test_entries_that_cannot_be_kept_are_said_so(self):
        _, _, typed, again = pages_of(render(), ("refuse",), ("type", "rate", "4"), ("type", "rate", "4.5"))

        self.assertEqual(typed["notices"], ["not-kept"])
        # the figures follow all the same
        self.assertNotEqual(again["texts"]["figures.gain"], typed["texts"]["figures.gain"])


if __name__ == "__main__":
    unittest.main()
