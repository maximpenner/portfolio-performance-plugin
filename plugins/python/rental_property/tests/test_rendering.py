"""The page as the script writes it: fields, empty cells, charts and the table."""

import datetime
import json
import re
import unittest
from dataclasses import fields, replace

from support import GERMAN, PLUGIN, content_of, data_of, load_document, made_of, render

from calculating import EXAMPLE, example_for
from rendering import labels
from rendering.entries import SECTIONS, limits


class FieldsTest(unittest.TestCase):
    def test_every_figure_of_the_example_has_its_field(self):
        made = made_of(render())
        names = [name for name, _ in made["figures"]] + [name for name, _, _ in made["choices"]]

        self.assertEqual(len(names), len(fields(EXAMPLE)))
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual(sorted(entry.of for _, entries in SECTIONS for entry in entries), sorted(
            field.name for field in fields(EXAMPLE)
        ))

    def test_the_fields_start_with_the_example(self):
        figures = dict(made_of(render())["figures"])

        self.assertEqual(figures["year"], "2027")
        self.assertEqual(figures["land"], "100,000")
        self.assertEqual(figures["building"], "300,000")
        self.assertEqual(figures["rate"], "3.5")
        self.assertEqual(figures["years"], "15")
        self.assertEqual(figures["rentChange"], "1")

    def test_the_lists_start_with_the_example(self):
        choices = made_of(render(replace(EXAMPLE, loss="ignored", payments="yearly")))["choices"]

        self.assertEqual(
            choices, [["loss", "ignored", ["counted", "ignored"]], ["payments", "yearly", ["monthly", "yearly"]]]
        )

    def test_figures_are_written_in_the_format_of_the_file(self):
        figures = dict(made_of(render(number_format=GERMAN))["figures"])

        self.assertEqual(figures["land"], "100.000")
        self.assertEqual(figures["rate"], "3,5")
        self.assertEqual(figures["year"], "2027")

    def test_every_field_has_its_label(self):
        content = content_of(render())

        for label in (labels.LAND, labels.EQUITY, labels.RENT, labels.TAX_RATE, labels.LOSS, labels.PAYMENTS):
            self.assertIn("<label", content)
            self.assertIn(label, content)
        for section in (labels.SECTION_PURCHASE, labels.SECTION_RENT, labels.SECTION_TAXES, labels.SECTION_CHANGES):
            self.assertIn(section, content)

    def test_the_limits_of_the_fields_are_handed_to_the_script(self):
        data = data_of(render())

        self.assertEqual(data["fields"], json.loads(json.dumps(limits())))
        self.assertEqual(set(data["fields"]), {name for name, _ in made_of(render())["figures"]})
        self.assertEqual(data["fields"]["years"], {"lowest": 1, "highest": 60, "isWhole": True, "isGrouped": True})
        self.assertEqual(data["fields"]["year"]["isGrouped"], False)
        self.assertEqual(data["fields"]["valueChange"]["lowest"], -50)
        self.assertEqual(data["fields"]["rate"]["highest"], 100)


class PageTest(unittest.TestCase):
    def test_the_page_has_its_tabs(self):
        content = content_of(render())

        at = [content.index('<pp-tab label="%s">' % tab) for tab in (
            labels.TAB_SUMMARY, labels.TAB_VALUE, labels.TAB_LOAN, labels.TAB_FLOWS, labels.TAB_CASH_FLOW,
            labels.TAB_YEARS,
        )]
        self.assertEqual(at, sorted(at))

    def test_the_cells_are_empty_until_the_script_fills_them(self):
        content = content_of(render())

        cells = re.findall(r"<span data-property-row=\"[^\"]*\" data-property=\"[^\"]*\">([^<]*)</span>", content)
        self.assertGreater(len(cells), 30)
        self.assertEqual(set(cells), {labels.MISSING})
        self.assertIn("<tbody></tbody>", content)

    def test_every_notice_is_hidden(self):
        content = content_of(render())

        self.assertEqual(content.count("data-property-notice="), 4)
        self.assertEqual(len(made_of(render())["notices"]), 4)
        self.assertIn(labels.NO_RESULT, content)
        self.assertIn(labels.SALE_TAXED, content)

    def test_the_charts_have_their_titles_and_the_currency(self):
        charts = dict(made_of(render(currency="CHF"))["charts"])

        self.assertEqual(list(charts), ["value", "loan", "flows", "cashFlow"])
        self.assertEqual(json.loads(charts["value"])["title"], labels.VALUE_TITLE)
        self.assertEqual(json.loads(charts["loan"])["unit"], "CHF")
        self.assertEqual(
            [series["label"] for series in json.loads(charts["flows"])["series"]],
            [labels.RENT_SERIES, labels.PAYMENT_SERIES, labels.UPKEEP_SERIES, labels.TAX_SERIES],
        )

    def test_the_currency_and_the_format_are_handed_to_the_script(self):
        data = data_of(render(number_format=GERMAN, currency="CHF"))

        self.assertEqual(data["currency"], "CHF")
        self.assertEqual(data["format"], {"decimalSeparator": ",", "groupingSeparator": "."})
        self.assertEqual(data["missing"], labels.MISSING)
        self.assertIn(labels.YEARS_INTRODUCTION % "CHF", content_of(render(currency="CHF")))

    def test_the_calculation_comes_before_the_script_that_uses_it(self):
        html = render()

        plan = (PLUGIN / "calculating" / "plan.js").read_text(encoding="utf-8")
        cells = (PLUGIN / "rendering" / "cells.js").read_text(encoding="utf-8")
        self.assertLess(html.index(plan), html.index(cells))
        self.assertIn((PLUGIN / "rendering" / "page.css").read_text(encoding="utf-8"), html)

    def test_the_example_starts_in_the_year_of_today(self):
        today = load_document().gui.today

        self.assertEqual(example_for(today).year, today.year)
        self.assertEqual(example_for(datetime.date(2031, 5, 1)), replace(EXAMPLE, year=2031))

    def test_a_text_is_escaped(self):
        self.assertIn("EUR &amp; more", render(currency="EUR & more"))


if __name__ == "__main__":
    unittest.main()
