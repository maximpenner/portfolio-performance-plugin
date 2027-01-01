"""What the script of the page does with its fields, cells, charts and table: ``cells.js``, run with ``page.js``.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import unittest

from support import GERMAN, PLUGIN, SHARED, data_of, made_of, render

from page_scripts import needs_engine, run_scripts

SCRIPTS = (
    SHARED / "web" / "pp-fields.js",
    PLUGIN / "calculating" / "budget.js",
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

        self.assertEqual(texts["figures.price"], "428,099.17 EUR")
        self.assertEqual(texts["figures.loan"], "370,909.09 EUR")
        self.assertEqual(texts["figures.payment"], "1,700.00 EUR")
        self.assertEqual(texts["figures.paymentShare"], "34.0 %")
        self.assertEqual(texts["figures.paymentPerYear"], "20,400.00 EUR")
        self.assertEqual(texts["figures.loanRate"], "5.50 %")
        self.assertEqual(texts["figures.costsRate"], "10.00 %")
        self.assertEqual(texts["figures.paidBackAfter"], "31.1 years")
        self.assertEqual(texts["figures.purchaseCosts"], "42,809.92 EUR")
        self.assertEqual(texts["figures.remainingDebt"], "224,841.36 EUR")
        # no cell is left without its figure
        self.assertNotIn("\u2013", texts.values())
        self.assertNotIn("", texts.values())

    def test_the_table_has_a_row_for_every_year_of_the_loan(self):
        rows = self.page["tables"]["years"]

        self.assertEqual(len(rows), 32)
        self.assertEqual(
            [cell["text"] for cell in rows[0]],
            ["1", "3.50 %", "370,909.09", "12,861.65", "7,538.35", "363,370.74"],
        )
        self.assertEqual(rows[15][1]["text"], "5.00 %")
        self.assertEqual(rows[31][5]["text"], "0.00")
        self.assertEqual(rows[0][0]["classes"], [""])
        self.assertEqual(rows[0][2]["classes"], ["pp-number"])

    def test_the_sums_below_the_table_have_no_currency(self):
        texts = self.page["texts"]

        self.assertEqual(texts["sums.interest"], "262,545.17")
        self.assertEqual(texts["sums.repayment"], "370,909.09")

    def test_every_chart_is_drawn_with_its_figures(self):
        charts = self.page["charts"]

        self.assertEqual(set(charts), {"month", "purchase", "loan", "rates"})
        # what stands along the axis of these two is what the page says
        self.assertEqual(len(charts["month"]["categories"]), 4)
        self.assertEqual(charts["month"]["series"][0]["values"][:2], [2800, 500])
        self.assertEqual(len(charts["purchase"]["categories"]), 2)
        self.assertEqual(len(charts["purchase"]["series"]), 6)
        self.assertEqual(charts["loan"]["categories"], [str(year) for year in range(33)])
        self.assertEqual(charts["rates"]["categories"][:2], ["0.5", "0.75"])
        self.assertEqual(len(charts["rates"]["series"][0]["values"]), len(charts["rates"]["categories"]))
        self.assertEqual(charts["loan"]["unit"], "EUR")

    def test_no_notice_is_shown_and_nothing_is_kept_yet(self):
        self.assertEqual(self.page["notices"], [])
        self.assertEqual(self.page["saves"], 0)
        self.assertEqual(self.page["invalid"], [])


@needs_engine
class TypingTest(unittest.TestCase):
    def test_every_figure_and_chart_follows_while_typing(self):
        opened, typed = pages_of(render(), ("type", "rate", "4.5"))

        self.assertEqual(typed["texts"]["figures.loan"], "313,846.15 EUR")
        self.assertNotEqual(typed["texts"]["figures.price"], opened["texts"]["figures.price"])
        for name in ("month", "purchase", "loan", "rates"):
            self.assertNotEqual(typed["charts"][name]["series"], opened["charts"][name]["series"], name)
        self.assertNotEqual(typed["tables"]["years"][0], opened["tables"]["years"][0])
        # the field was not left: it still shows what was typed
        self.assertEqual(typed["values"]["rate"], "4.5")

    def test_a_figure_that_cannot_be_read_shows_no_result(self):
        for text in ("abc", "-1", "101"):
            with self.subTest(text=text):
                _, typed = pages_of(render(), ("type", "rate", text))

                self.assertEqual(typed["invalid"], ["rate"])
                self.assertEqual(typed["notices"], ["no-result"])
                self.assertEqual(set(typed["texts"].values()), {"\u2013"})
                self.assertEqual(typed["tables"]["years"], [])
                for chart in typed["charts"].values():
                    self.assertEqual([series["values"] for series in chart["series"]], [[]] * len(chart["series"]))

    def test_the_limits_of_a_field_are_those_of_the_page(self):
        _, years, whole, fine = pages_of(
            render(), ("type", "years", "61"), ("type", "years", "7.5"), ("type", "years", "10")
        )

        self.assertEqual(years["invalid"], ["years"])
        self.assertEqual(whole["invalid"], ["years"])
        self.assertEqual(fine["invalid"], [])
        self.assertEqual(fine["tables"]["years"][10][1]["text"], "5.00 %")

    def test_an_empty_field_counts_as_the_example(self):
        opened, emptied, left = pages_of(render(), ("type", "income", ""), ("leave", "income"))

        self.assertEqual(emptied["texts"], opened["texts"])
        self.assertEqual(left["values"]["income"], "5,000")

    def test_a_loan_that_costs_nothing_shows_no_result(self):
        _, rate, both = pages_of(render(), ("type", "rate", "0"), ("type", "repayment", "0"))

        self.assertNotIn("no-result", rate["notices"])
        self.assertEqual(both["notices"], ["no-result"])
        self.assertEqual(both["invalid"], [])

    def test_the_notices_of_the_calculation_are_shown(self):
        _, large, nothing, later = pages_of(
            render(), ("type", "living", "2,000"), ("type", "living", "4,500"), ("type", "living", "")
        )

        self.assertEqual(large["notices"], ["large-share"])
        self.assertEqual(nothing["notices"], ["nothing-left"])
        self.assertEqual(nothing["texts"]["figures.paidBackAfter"], "\u2013")
        self.assertEqual(later["notices"], [])

    def test_a_loan_that_is_never_paid_back_is_said_so(self):
        _, typed = pages_of(render(), ("type", "laterRate", "12"))

        self.assertEqual(typed["notices"], ["not-paid-back"])
        self.assertEqual(typed["texts"]["figures.paidBackAfter"], "\u2013")
        self.assertEqual(typed["texts"]["figures.interestOfAllYears"], "\u2013")
        self.assertEqual(len(typed["tables"]["years"]), 16)

    def test_figures_are_read_and_written_in_the_language_of_the_file(self):
        opened, typed = pages_of(render(number_format=GERMAN), ("type", "rate", "3,8"))

        self.assertEqual(opened["values"]["equity"], "100.000")
        self.assertEqual(opened["texts"]["figures.price"], "428.099,17 EUR")
        self.assertEqual(typed["invalid"], [])
        self.assertEqual(typed["kept"], {"budget": {"rate": 3.8}})


@needs_engine
class KeepingTest(unittest.TestCase):
    def test_only_what_differs_from_the_example_is_kept(self):
        _, rate, income, back = pages_of(
            render(), ("type", "rate", "4"), ("type", "income", "6000"), ("type", "rate", "3.5")
        )

        self.assertEqual(rate["kept"], {"budget": {"rate": 4}})
        self.assertEqual(income["kept"], {"budget": {"rate": 4, "income": 6000}})
        self.assertEqual(back["kept"], {"budget": {"income": 6000}})
        self.assertEqual(back["saves"], 3)

    def test_what_was_kept_is_in_the_fields_again(self):
        (opened,) = pages_of(render(), state={"budget": {"rate": 4.25, "years": 10, "income": 6500}})

        self.assertEqual(opened["values"]["rate"], "4.25")
        self.assertEqual(opened["values"]["years"], "10")
        self.assertEqual(opened["values"]["income"], "6,500")
        self.assertEqual(opened["values"]["equity"], "100,000")
        self.assertEqual(opened["texts"]["figures.payment"], "3,200.00 EUR")

    def test_what_was_kept_and_cannot_stand_in_its_field_is_left_out(self):
        (opened,) = pages_of(render(), state={"budget": {"rate": 400, "years": "many"}})

        self.assertEqual(opened["values"]["rate"], "3.5")
        self.assertEqual(opened["values"]["years"], "15")
        self.assertEqual(opened["notices"], [])

    def test_entries_that_cannot_be_kept_are_said_so(self):
        _, _, typed = pages_of(render(), ("refuse",), ("type", "rate", "4"))

        self.assertEqual(typed["notices"], ["not-kept"])


if __name__ == "__main__":
    unittest.main()
