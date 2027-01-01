"""The page as the script writes it: fields, empty cells, charts and the table."""

import json
import re
import unittest
from dataclasses import fields

from support import GERMAN, PLUGIN, content_of, data_of, made_of, render

from calculating import EXAMPLE
from rendering import labels
from rendering.entries import SECTIONS, limits


class FieldsTest(unittest.TestCase):
    def test_every_figure_of_the_example_has_its_field(self):
        made = made_of(render())
        names = [name for name, _ in made["figures"]]

        self.assertEqual(len(names), len(fields(EXAMPLE)))
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual(made["choices"], [])
        self.assertEqual(
            sorted(entry.of for _, entries in SECTIONS for entry in entries),
            sorted(field.name for field in fields(EXAMPLE)),
        )

    def test_the_fields_start_with_the_example(self):
        figures = dict(made_of(render())["figures"])

        self.assertEqual(figures["income"], "5,000")
        self.assertEqual(figures["equity"], "100,000")
        self.assertEqual(figures["rate"], "3.5")
        self.assertEqual(figures["years"], "15")
        self.assertEqual(figures["laterRate"], "5")

    def test_figures_are_written_in_the_format_of_the_file(self):
        figures = dict(made_of(render(number_format=GERMAN))["figures"])

        self.assertEqual(figures["equity"], "100.000")
        self.assertEqual(figures["rate"], "3,5")

    def test_every_field_has_its_label(self):
        content = content_of(render())

        self.assertEqual(content.count("<label"), len(fields(EXAMPLE)))
        for label in (labels.INCOME, labels.LIVING, labels.RUNNING, labels.EQUITY, labels.RATE, labels.LATER_RATE):
            self.assertIn(label, content)
        for section in (labels.SECTION_MONTH, labels.SECTION_PURCHASE, labels.SECTION_LOAN):
            self.assertIn(section, content)

    def test_the_limits_of_the_fields_are_handed_to_the_script(self):
        data = data_of(render())

        self.assertEqual(data["fields"], json.loads(json.dumps(limits())))
        self.assertEqual(set(data["fields"]), {name for name, _ in made_of(render())["figures"]})
        self.assertEqual(data["fields"]["years"]["lowest"], 1)
        self.assertEqual(data["fields"]["years"]["highest"], 60)
        self.assertTrue(data["fields"]["years"]["isWhole"])
        self.assertEqual(data["fields"]["rate"]["highest"], 100)
        self.assertEqual(data["fields"]["income"]["lowest"], 0)


class PageTest(unittest.TestCase):
    def test_the_page_has_its_tabs(self):
        content = content_of(render())

        tabs = (
            labels.TAB_SUMMARY,
            labels.TAB_MONTH,
            labels.TAB_PURCHASE,
            labels.TAB_LOAN,
            labels.TAB_RATES,
            labels.TAB_YEARS,
        )
        at = [content.index('<pp-tab label="%s">' % tab) for tab in tabs]
        self.assertEqual(at, sorted(at))

    def test_the_summary_starts_with_the_rule_step_by_step(self):
        content = content_of(render())

        start = content.index('<pp-tab label="%s">' % labels.TAB_SUMMARY)
        rule = content[start : content.index("<h2>%s</h2>" % labels.SUMMARY_MONTH)]
        self.assertTrue(rule.startswith('<pp-tab label="Summary"><h2>%s</h2>' % labels.RULE_TITLE))
        self.assertEqual(labels.RULE_TITLE, "How the highest purchase price is calculated")
        self.assertIn("<p>%s</p>" % labels.RULE_INTRODUCTION, rule)
        at = [rule.index("<p><strong>%s</strong><br>" % step) for step in ("1. Payment per month", "2. Loan")]
        at.append(rule.index("<p><strong>3. Highest purchase price</strong><br>"))
        self.assertEqual(at, sorted(at))
        figure = '<span data-property-row="figures" data-property="%s">\u2013</span>'
        loan = (figure % "paymentPerYear", figure % "loanRate", figure % "loan")
        self.assertIn("<br>%s \u00f7 %s = <strong>%s</strong></p>" % loan, rule)
        self.assertIn(
            "(%s + %s) \u00f7 (1 + %s) = <strong>%s</strong>"
            % (figure % "loan", figure % "equity", figure % "costsRate", figure % "price"),
            rule,
        )
        self.assertIn("35 %% of your net income (yours: %s)" % (figure % "paymentShare"), rule)
        self.assertNotIn("{", rule)

    def test_the_cells_are_empty_until_the_script_fills_them(self):
        content = content_of(render())

        cells = re.findall(r"<span data-property-row=\"[^\"]*\" data-property=\"[^\"]*\">([^<]*)</span>", content)
        self.assertGreater(len(cells), 20)
        self.assertEqual(set(cells), {labels.MISSING})
        self.assertIn("<tbody></tbody>", content)

    def test_every_notice_is_hidden(self):
        content = content_of(render())

        self.assertEqual(content.count("data-property-notice="), 6)
        self.assertEqual(len(made_of(render())["notices"]), 6)
        self.assertIn(labels.NOTHING_LEFT, content)
        self.assertIn(labels.NO_RESULT, content)

    def test_the_charts_have_their_titles_and_the_currency(self):
        charts = dict(made_of(render(currency="CHF"))["charts"])

        self.assertEqual(list(charts), ["month", "purchase", "loan", "rates"])
        self.assertEqual(json.loads(charts["month"])["title"], labels.MONTH_TITLE)
        self.assertEqual(json.loads(charts["loan"])["unit"], "CHF")
        self.assertEqual(json.loads(charts["purchase"])["categories"], [labels.MONEY_FROM, labels.MONEY_FOR])
        self.assertEqual(
            [series["label"] for series in json.loads(charts["rates"])["series"]],
            [labels.RATES_SERIES, labels.RATES_ENTERED],
        )

    def test_the_currency_and_the_format_are_handed_to_the_script(self):
        data = data_of(render(number_format=GERMAN, currency="CHF"))

        self.assertEqual(data["currency"], "CHF")
        self.assertEqual(data["format"], {"decimalSeparator": ",", "groupingSeparator": "."})
        self.assertEqual(data["missing"], labels.MISSING)

    def test_the_calculation_comes_before_the_script_that_uses_it(self):
        html = render()

        budget = (PLUGIN / "calculating" / "budget.js").read_text(encoding="utf-8")
        cells = (PLUGIN / "rendering" / "cells.js").read_text(encoding="utf-8")
        self.assertLess(html.index(budget), html.index(cells))
        self.assertIn((PLUGIN / "rendering" / "page.css").read_text(encoding="utf-8"), html)

    def test_a_text_is_escaped(self):
        self.assertIn("EUR &amp; more", render(currency="EUR & more"))


if __name__ == "__main__":
    unittest.main()
