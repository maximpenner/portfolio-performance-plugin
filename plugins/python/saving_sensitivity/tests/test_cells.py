"""What the script of the page does with its fields, cells, charts and table: ``cells.js``, run with ``page.js``.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import unittest

from support import GERMAN, PLUGIN, SHARED, data_of, made_of, render

from page_scripts import needs_engine, run_scripts

SCRIPTS = (
    SHARED / "web" / "pp-fields.js",
    PLUGIN / "calculating" / "savings.js",
    PLUGIN / "tests" / "page.js",
)
PAGE = "ppSavingPage"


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

    def test_every_cell_has_its_figure(self):
        texts = self.page["texts"]

        self.assertEqual(texts["figures.finalSum"], "232,643.24 EUR")
        self.assertEqual(texts["figures.paidIn"], "130,000.00 EUR")
        self.assertEqual(texts["figures.interest"], "102,643.24 EUR")
        self.assertEqual(texts["figures.interestShare"], "44.1 %")
        self.assertEqual(texts["figures.payments"], "240")
        self.assertEqual(texts["figures.initial"], "10,000.00 EUR")
        self.assertEqual(texts["figures.lastSaving"], "500.00 EUR")
        self.assertEqual(texts["figures.savings"], "120,000.00 EUR")
        self.assertEqual(texts["figures.interestPerPeriod"], "0.417 %")
        self.assertEqual(texts["figures.effectiveRate"], "5.116 %")
        self.assertEqual(texts["sums.interest"], "102,643.24")
        self.assertNotIn("\u2013", texts.values())
        self.assertNotIn("", texts.values())

    def test_the_table_has_a_row_for_every_year(self):
        rows = self.page["tables"]["years"]

        self.assertEqual(len(rows), 20)
        self.assertEqual([cell["text"] for cell in rows[0]], ["1", "500.00", "6,000.00", "651.05", "16,651.05"])
        self.assertEqual(rows[19][4]["text"], "232,643.24")
        self.assertEqual(rows[0][4]["classes"], ["pp-number"])

    def test_every_chart_is_drawn(self):
        charts = self.page["charts"]

        self.assertEqual(len(charts), 8)
        for name, chart in charts.items():
            with self.subTest(name=name):
                self.assertEqual(chart["unit"], "EUR")
                for series in chart["series"]:
                    self.assertEqual(len(series["values"]), len(chart["categories"]))
                    self.assertGreater(len(series["values"]), 0)

    def test_a_mark_shows_what_is_entered(self):
        charts = self.page["charts"]

        self.assertEqual(charts["interest"]["marks"], [{"series": 0, "at": 10, "text": "Your entry"}])
        self.assertEqual(charts["interest"]["categories"][10], "5")
        self.assertEqual(charts["interest"]["categories"][1], "0.5")
        self.assertNotIn("marks", charts["growth"])
        self.assertNotIn("marks", charts["timing"])

    def test_no_notice_is_shown_and_nothing_is_kept_yet(self):
        self.assertEqual(self.page["notices"], [])
        self.assertEqual(self.page["saves"], 0)
        self.assertEqual(self.page["invalid"], [])


@needs_engine
class TypingTest(unittest.TestCase):
    def test_every_figure_and_chart_follows_while_typing(self):
        opened, typed = pages_of(render(), ("type", "interest", "6"))

        self.assertNotEqual(typed["texts"]["figures.finalSum"], opened["texts"]["figures.finalSum"])
        for name, chart in typed["charts"].items():
            self.assertNotEqual(chart["series"], opened["charts"][name]["series"], name)
        self.assertEqual(typed["kept"], {"savings": {"interest": 6}})

    def test_every_list_changes_the_final_sum(self):
        for name, value in (("savingInterval", "yearly"), ("timing", "advance"), ("interestInterval", "quarterly")):
            with self.subTest(name=name):
                opened, picked = pages_of(render(), ("type", name, value))

                self.assertNotEqual(picked["texts"]["figures.finalSum"], opened["texts"]["figures.finalSum"])
                self.assertEqual(picked["kept"], {"savings": {name: value}})

    def test_a_figure_that_cannot_be_read_shows_no_result(self):
        for name, text in (("interest", "abc"), ("interest", "-1"), ("interest", "101"), ("years", "0"),
                           ("years", "61"), ("years", "7.5"), ("saving", "-5")):
            with self.subTest(name=name, text=text):
                _, typed = pages_of(render(), ("type", name, text))

                self.assertEqual(typed["invalid"], [name])
                self.assertEqual(typed["notices"], ["no-result"])
                self.assertEqual(set(typed["texts"].values()), {"\u2013"})
                self.assertEqual(typed["tables"]["years"], [])
                for chart in typed["charts"].values():
                    self.assertEqual({len(series["values"]) for series in chart["series"]}, {0})
                    self.assertNotIn("marks", chart)

    def test_figures_are_read_and_written_in_the_language_of_the_file(self):
        opened, typed = pages_of(render(number_format=GERMAN), ("type", "interest", "4,5"))

        self.assertEqual(opened["values"]["initial"], "10.000")
        self.assertEqual(opened["texts"]["figures.finalSum"], "232.643,24 EUR")
        self.assertEqual(typed["kept"], {"savings": {"interest": 4.5}})
        self.assertEqual(typed["charts"]["interest"]["categories"][0], "0")


@needs_engine
class KeepingTest(unittest.TestCase):
    def test_what_was_kept_is_in_the_fields_again(self):
        (opened,) = pages_of(render(), state={"savings": {"saving": 1250, "timing": "advance"}})

        self.assertEqual(opened["values"]["saving"], "1,250")
        self.assertEqual(opened["values"]["timing"], "advance")
        self.assertEqual(opened["values"]["initial"], "10,000")

    def test_what_was_kept_and_cannot_stand_in_its_field_is_left_out(self):
        (opened,) = pages_of(render(), state={"savings": {"interest": 400, "timing": "never"}})

        self.assertEqual(opened["values"]["interest"], "5")
        self.assertEqual(opened["values"]["timing"], "arrears")

    def test_an_entry_like_the_example_is_not_kept(self):
        _, _, back = pages_of(render(), ("type", "interest", "4"), ("type", "interest", "5"))

        self.assertEqual(back["kept"], {"savings": {}})

    def test_entries_that_cannot_be_kept_are_said_so(self):
        _, _, typed = pages_of(render(), ("refuse",), ("type", "interest", "4"))

        self.assertEqual(typed["notices"], ["not-kept"])


if __name__ == "__main__":
    unittest.main()
