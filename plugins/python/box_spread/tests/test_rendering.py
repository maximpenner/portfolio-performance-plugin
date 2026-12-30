import json
import re
import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from support import PLUGIN, load_document

from parse import Format

from calculating import EXAMPLE
from rendering import labels, render_page

GERMAN = Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy")


def render(example=EXAMPLE, number_format=None) -> str:
    gui = load_document().gui
    return render_page(example, gui if number_format is None else replace(gui, format=number_format))


def content_of(html: str) -> str:
    """Only the content: the scripts after it mention the elements in their comments."""
    return html[: html.index('<script type="application/json" id="box-spread-loan-data">')]


def data_of(html: str) -> dict:
    """What the page hands to its script."""
    block = re.search(r'<script type="application/json" id="box-spread-loan-data">(.*?)</script>', html, re.DOTALL)
    return json.loads(block.group(1))


def field_of(html: str, name: str) -> str:
    """The tag of the field of a condition."""
    return re.search(r'<input [^>]*data-loan-(?:figure|text|day)="%s"[^>]*>' % name, content_of(html)).group(0)


def curve_of(html: str) -> dict:
    """What the chart was made with."""
    (made,) = re.findall(
        r'<pp-chart><script type="application/json">(.*?)</script>', content_of(html), re.DOTALL
    )
    return json.loads(made)


class ExampleTest(unittest.TestCase):
    def test_example_is_the_loan_the_document_works_out(self):
        self.assertEqual(EXAMPLE.upper_strike - EXAMPLE.lower_strike, D("1000"))
        self.assertEqual(EXAMPLE.multiplier, D("10"))
        self.assertEqual(EXAMPLE.fees, D("6"))
        self.assertEqual(EXAMPLE.currency, "EUR")
        self.assertEqual((EXAMPLE.expiry - EXAMPLE.start).days, 154)
        self.assertEqual(EXAMPLE.fill_price, D("987.5"))
        self.assertEqual(EXAMPLE.price_step, D("0.1"))


class ConditionsTest(unittest.TestCase):
    def test_every_condition_has_a_field_with_the_example_in_it(self):
        html = render()

        expected = {
            "upperStrike": "5,200.00",
            "lowerStrike": "4,200.00",
            "multiplier": "10.00",
            "fees": "6.00",
            "currency": "EUR",
            "fillPrice": "987.50",
            "priceStep": "0.10",
            "start": "2027-01-15",
            "expiry": "2027-06-18",
        }
        for name, text in expected.items():
            self.assertIn('value="%s"' % text, field_of(html, name), name)

        self.assertEqual(len(re.findall(r"<input ", content_of(html))), len(expected))

    def test_figures_are_written_the_way_portfolio_performance_writes_them(self):
        html = render(number_format=GERMAN)

        self.assertIn('value="5.200,00"', field_of(html, "upperStrike"))
        self.assertIn('value="987,50"', field_of(html, "fillPrice"))
        self.assertIn('value="0,10"', field_of(html, "priceStep"))

    def test_a_day_is_a_date_field_whatever_the_language(self):
        html = render(number_format=GERMAN)

        for name in ("start", "expiry"):
            self.assertIn('type="date"', field_of(html, name))
        # the browser wants year-month-day and shows the day in its own way
        self.assertIn('value="2027-01-15"', field_of(html, "start"))

    def test_a_figure_keeps_the_decimals_it_has(self):
        html = render(replace(EXAMPLE, fill_price=D("1234.625"), multiplier=D("100")))

        self.assertIn('value="1,234.625"', field_of(html, "fillPrice"))
        self.assertIn('value="100.00"', field_of(html, "multiplier"))

    def test_every_field_has_a_label_and_a_hint(self):
        html = content_of(render())

        names = ("upperStrike", "lowerStrike", "multiplier", "fees", "currency", "start", "expiry", "fillPrice")
        for name in names + ("priceStep",):
            self.assertIn('id="box-spread-%s"' % name, html)
            self.assertIn('<label for="box-spread-%s">' % name, html)
        self.assertEqual(html.count('class="pp-field-hint"'), 9)


class DataTest(unittest.TestCase):
    def test_script_gets_the_example_as_figures_and_as_text(self):
        data = data_of(render(number_format=GERMAN))

        self.assertEqual(data["example"]["upperStrike"], {"value": "5200", "text": "5.200,00"})
        self.assertEqual(data["example"]["fillPrice"], {"value": "987.5", "text": "987,50"})
        self.assertEqual(data["example"]["currency"], "EUR")
        self.assertEqual(data["example"]["start"], "2027-01-15")
        self.assertEqual(data["example"]["expiry"], "2027-06-18")
        self.assertEqual(data["format"], {"decimalSeparator": ",", "groupingSeparator": "."})
        self.assertEqual(data["missing"], labels.MISSING)

    def test_text_of_a_field_is_the_text_the_script_resets_it_to(self):
        html = render(number_format=GERMAN)
        example = data_of(html)["example"]

        for name in ("upperStrike", "lowerStrike", "multiplier", "fees", "fillPrice", "priceStep"):
            self.assertIn('value="%s"' % example[name]["text"], field_of(html, name), name)
        for name in ("currency", "start", "expiry"):
            self.assertIn('value="%s"' % example[name], field_of(html, name), name)

    def test_other_conditions_reach_the_script(self):
        example = replace(EXAMPLE, start=date(2027, 1, 4), fees=D("12.5"), currency="USD")
        data = data_of(render(example))

        self.assertEqual(data["example"]["currency"], "USD")
        self.assertEqual(data["example"]["start"], "2027-01-04")
        self.assertEqual(data["example"]["fees"], {"value": "12.5", "text": "12.50"})


class LoanTest(unittest.TestCase):
    def cells(self, html: str, row: str) -> list:
        return re.findall(r'<span data-loan-row="%s" data-loan="([^"]*)">' % row, content_of(html))

    def test_loan_has_its_key_figures_and_three_rows_of_the_table(self):
        html = render()

        # the tiles, and the row of the table
        self.assertEqual(
            self.cells(html, "as-entered"),
            ["days", "proceeds", "faceValue", "interest", "rate", "fillPrice", "proceeds", "interest", "rate"],
        )
        for row in ("step-down", "step-up"):
            self.assertEqual(self.cells(html, row), ["fillPrice", "proceeds", "interest", "rate"])

    def test_every_cell_is_one_the_script_can_fill(self):
        script = (PLUGIN / "rendering" / "loan_cells.js").read_text(encoding="utf-8")
        figures = script.split("const FIGURES = {")[1].split("};")[0]
        written = set(re.findall(r"^        (\w+): ", figures, re.MULTILINE))

        html = content_of(render())
        self.assertEqual(set(re.findall(r'data-loan-row="[^"]*" data-loan="([^"]*)"', html)), written)

    def test_cells_are_empty_until_the_script_fills_them(self):
        html = content_of(render())

        self.assertEqual(
            len(re.findall(r'<span data-loan-row="[^"]*" data-loan="[^"]*">%s</span>' % labels.MISSING, html)), 17
        )

    def test_notices_are_hidden_until_the_script_shows_them(self):
        html = content_of(render())

        for name, text in (("not-kept", labels.NOT_KEPT), ("no-result", labels.NO_RESULT)):
            tag = re.search(r'<div [^>]*data-loan="%s"[^>]*>' % name, html).group(0)
            self.assertIn(" hidden", tag)
            self.assertIn(text, html)


class CurveTest(unittest.TestCase):
    def test_line_chart_without_figures(self):
        curve = curve_of(render())

        self.assertEqual(curve["type"], "line")
        self.assertEqual(curve["categories"], [])
        self.assertEqual([series["values"] for series in curve["series"]], [[], []])

    def test_script_finds_the_chart(self):
        html = render()

        self.assertIn('<div data-loan="curve"><pp-chart>', content_of(html))
        self.assertIn("""document.querySelector('[data-loan="curve"] pp-chart')""", html)

    def test_chart_has_its_texts(self):
        curve = curve_of(render())

        self.assertEqual(curve["title"], labels.CURVE_TITLE)
        self.assertEqual([series["label"] for series in curve["series"]], [labels.CURVE_SERIES, labels.CURVE_ENTERED])
        self.assertNotIn("labels", curve)

    def test_every_axis_says_what_it_shows_and_in_which_unit(self):
        curve = curve_of(render())

        # of the categories: the unit is part of the text
        self.assertEqual(curve["xLabel"], "Interest rate per year (%)")
        # of the values: the element adds the unit in brackets
        self.assertEqual((curve["yLabel"], curve["unit"]), ("Fill price", "points"))

    def test_chart_writes_figures_the_way_portfolio_performance_writes_them(self):
        curve = curve_of(render(number_format=GERMAN))

        self.assertEqual(curve["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_page_brings_the_files_of_the_chart(self):
        html = render()

        self.assertIn("customElements.define('pp-chart'", html)
        # of loan_cells.js: the way a chart gets other figures
        self.assertIn("update(config) {", html)


class PageTest(unittest.TestCase):
    def test_page_is_complete(self):
        html = render()

        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertIn("<title>%s</title>" % labels.TITLE, html)
        # no heading with the name: Portfolio Performance shows it above the page
        self.assertNotIn("<h1", html)
        for heading in (labels.CONDITIONS_HEADING, labels.RESULT_HEADING, labels.STEPS_HEADING):
            self.assertIn("<h2>%s</h2>" % heading, html)

    def test_calculation_comes_before_the_script_that_uses_it(self):
        html = render()

        calculation = html.index("window.ppBoxSpreadLoan = ")
        self.assertLess(calculation, html.index("const calculation = window.ppBoxSpreadLoan"))
        self.assertIn("[data-loan-row] {", html)

    def test_shared_script_for_the_fields_comes_before_the_script_that_uses_it(self):
        html = render()

        self.assertEqual(html.count("window.ppFields = function"), 1)
        # the last one: the shared script names the call in its comment
        self.assertLess(html.index("window.ppFields = function"), html.rindex("const fields = window.ppFields({"))

    def test_page_reads_nothing_but_the_language(self):
        # another file open in Portfolio Performance: the same page
        document = load_document()
        other = replace(document.gui, today=date(2030, 1, 1))

        self.assertEqual(render_page(EXAMPLE, document.gui), render_page(EXAMPLE, other))


if __name__ == "__main__":
    unittest.main()
