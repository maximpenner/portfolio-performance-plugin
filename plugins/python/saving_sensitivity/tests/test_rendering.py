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
    def test_every_entry_has_its_field_that_starts_with_the_example(self):
        made = made_of(render())

        self.assertEqual(
            dict(made["figures"]),
            {"initial": "10,000", "saving": "500", "increase": "0", "interest": "5", "years": "20"},
        )
        self.assertEqual(
            {name: selected for name, selected, _ in made["choices"]},
            {"savingInterval": "monthly", "timing": "arrears", "interestInterval": "monthly"},
        )
        self.assertEqual(
            sorted(entry.of for _, entries in SECTIONS for entry in entries),
            sorted(field.name for field in fields(EXAMPLE)),
        )

    def test_every_field_has_its_label(self):
        content = content_of(render())

        self.assertEqual(content.count("<label"), len(fields(EXAMPLE)))
        for _, entries in SECTIONS:
            for entry in entries:
                self.assertIn(">%s</label>" % entry.label, content)

    def test_figures_are_written_in_the_format_of_the_file(self):
        self.assertEqual(dict(made_of(render(number_format=GERMAN))["figures"])["initial"], "10.000")

    def test_the_limits_of_the_fields_are_handed_to_the_script(self):
        data = data_of(render())

        self.assertEqual(data["fields"], json.loads(json.dumps(limits())))
        self.assertEqual(data["fields"]["years"], {"lowest": 1, "highest": 60, "isWhole": True})
        self.assertEqual(data["fields"]["interest"], {"lowest": 0, "highest": 100, "isWhole": False})


class PageTest(unittest.TestCase):
    def test_the_page_has_its_tabs(self):
        tabs = re.findall(r'<pp-tab label="([^"]*)"(?: group="([^"]*)")?>', content_of(render()))

        self.assertEqual(
            [label for label, _ in tabs],
            [
                labels.TAB_SUMMARY,
                labels.TAB_YEARS,
                labels.TAB_SAVING,
                labels.TAB_INTEREST,
                labels.TAB_INITIAL,
                labels.TAB_DURATION,
                labels.TAB_INCREASE,
                labels.TAB_TIMING,
            ],
        )
        self.assertEqual([group for _, group in tabs], ["", ""] + [labels.GROUP_SENSITIVITY] * 6)

    def test_the_cells_are_empty_until_the_script_fills_them(self):
        content = content_of(render())

        cells = re.findall(r"<span data-saving-row=\"[^\"]*\" data-saving=\"[^\"]*\">([^<]*)</span>", content)
        self.assertGreater(len(cells), 10)
        self.assertEqual(set(cells), {labels.MISSING})
        self.assertIn("<tbody></tbody>", content)

    def test_each_figure_stands_beside_its_name(self):
        content = content_of(render())
        place = r'<span data-saving-row="figures" data-saving="([^"]*)">'

        self.assertEqual(
            re.findall(r'<div class="pp-tile-label">([^<]*)</div><div class="pp-tile-value">' + place, content),
            [
                ("Final sum", "finalSum"),
                ("Paid in", "paidIn"),
                ("Interest earned", "interest"),
                ("Share of interest", "interestShare"),
                ("Effective interest per year", "effectiveRate"),
            ],
        )
        self.assertEqual(
            re.findall("<dt>([^<]*)</dt><dd>" + place, content),
            [
                ("Initial sum", "initial"),
                ("Number of payments", "payments"),
                ("Saving rate in the last year", "lastSaving"),
                ("All savings", "savings"),
                ("Paid in", "paidIn"),
                ("Interest each time it is credited", "interestPerPeriod"),
                ("Effective interest per year", "effectiveRate"),
                ("Paid in", "paidIn"),
                ("Interest earned", "interest"),
                ("Final sum", "finalSum"),
                ("Interest, in percent of the final sum", "interestShare"),
            ],
        )

    def test_every_notice_is_hidden(self):
        self.assertEqual(made_of(render())["notices"], ["not-kept", "no-result"])

    def test_every_axis_says_what_it_shows(self):
        charts = {name: json.loads(made) for name, made in made_of(render(currency="CHF"))["charts"]}

        self.assertEqual(len(charts), 8)
        for name, chart in charts.items():
            with self.subTest(name=name):
                self.assertTrue(chart["title"])
                self.assertTrue(chart["yLabel"])
                # either its name, or the names of what stands along it
                self.assertTrue(chart.get("xLabel") or chart["categories"])
                self.assertEqual(chart["unit"], "CHF")
        self.assertEqual(charts["saving"]["xLabel"], "Saving rate (CHF)")
        for name in ("saving", "interest", "initial", "years", "increase"):
            self.assertEqual([series["label"] for series in charts[name]["series"]], ["Final sum", "Paid in"], name)
        self.assertEqual([series["label"] for series in charts["timing"]["series"]], ["In advance", "In arrears"])
        self.assertEqual(charts["timing"]["categories"], ["Monthly", "Quarterly", "Yearly"])

    def test_the_currency_and_the_format_are_handed_to_the_script(self):
        data = data_of(render(number_format=GERMAN, currency="CHF"))

        self.assertEqual(data["currency"], "CHF")
        self.assertEqual(data["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_the_calculation_comes_before_the_script_that_uses_it(self):
        html = render()

        savings = (PLUGIN / "calculating" / "savings.js").read_text(encoding="utf-8")
        cells = (PLUGIN / "rendering" / "cells.js").read_text(encoding="utf-8")
        self.assertLess(html.index(savings), html.index(cells))

    def test_a_text_is_escaped(self):
        self.assertIn("EUR &amp; more", render(currency="EUR & more"))


if __name__ == "__main__":
    unittest.main()
