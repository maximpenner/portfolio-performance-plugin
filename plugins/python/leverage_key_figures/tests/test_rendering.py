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

FIELDS = ("securities", "loan", "initialRate", "maintenanceRate", "currency", "fall")
# of the result of figuresOf() in margin.js, in the order of the table
FIGURES = [
    "securities",
    "loan",
    "netLiquidation",
    "equityWithLoan",
    "initialMargin",
    "maintenanceMargin",
    "availableFunds",
    "excessLiquidity",
    "cushion",
    "leverage",
    "buyingPower",
    "fallUntilSold",
]
TILES = ["netLiquidation", "leverage", "excessLiquidity", "cushion", "availableFunds", "fallUntilSold"]


def render(example=EXAMPLE, number_format=None) -> str:
    gui = load_document().gui
    return render_page(example, gui if number_format is None else replace(gui, format=number_format))


def content_of(html: str) -> str:
    """Only the content: the scripts after it mention the elements in their comments."""
    return html[: html.index('<script type="application/json" id="leverage-figure-data">')]


def data_of(html: str) -> dict:
    """What the page hands to its script."""
    block = re.search(r'<script type="application/json" id="leverage-figure-data">(.*?)</script>', html, re.DOTALL)
    return json.loads(block.group(1))


def field_of(html: str, name: str) -> str:
    """The tag of a field of the account."""
    return re.search(r'<input [^>]*data-margin-(?:figure|text)="%s"[^>]*>' % name, content_of(html)).group(0)


def charts_of(html: str) -> dict:
    """The charts by name, each as what it was made with."""
    found = re.findall(
        r'<div data-margin-chart="([^"]*)"><pp-chart><script type="application/json">(.*?)</script>',
        content_of(html),
        re.DOTALL,
    )
    return {name: json.loads(made) for name, made in found}


def script_of(name: str) -> str:
    folder = "calculating" if name == "margin.js" else "rendering"
    return (PLUGIN / folder / name).read_text(encoding="utf-8")


def drawings_of(script: str) -> dict:
    """The calls that hand figures to the charts, by the name of the chart."""
    call = re.compile(r"^        draw\(\n            '(\w+)',\n(.*?)^        \);", re.MULTILINE | re.DOTALL)
    return dict(call.findall(script))


class ExampleTest(unittest.TestCase):
    def test_example_is_an_account_that_is_fine_and_has_two_different_margins(self):
        equity = EXAMPLE.securities - EXAMPLE.loan
        initial = EXAMPLE.securities * EXAMPLE.initial_rate / 100
        maintenance = EXAMPLE.securities * EXAMPLE.maintenance_rate / 100

        self.assertEqual((equity, initial, maintenance), (D("60000"), D("50000"), D("25000")))
        # something is left of both, and not the same
        self.assertGreater(equity - initial, 0)
        self.assertGreater(equity - maintenance, equity - initial)
        self.assertEqual(EXAMPLE.currency, "EUR")
        self.assertEqual(EXAMPLE.fall, D("20"))


class AccountTest(unittest.TestCase):
    def test_every_entry_has_a_field_with_the_example_in_it(self):
        html = render()

        expected = {
            "securities": "100,000.00",
            "loan": "40,000.00",
            "initialRate": "50.00",
            "maintenanceRate": "25.00",
            "currency": "EUR",
            "fall": "20.00",
        }
        self.assertEqual(tuple(expected), FIELDS)
        for name, text in expected.items():
            self.assertIn('value="%s"' % text, field_of(html, name), name)

        self.assertEqual(len(re.findall(r"<input ", content_of(html))), len(expected))

    def test_figures_are_written_the_way_portfolio_performance_writes_them(self):
        html = render(number_format=GERMAN)

        self.assertIn('value="100.000,00"', field_of(html, "securities"))
        self.assertIn('value="25,00"', field_of(html, "maintenanceRate"))

    def test_a_figure_keeps_the_decimals_it_has(self):
        html = render(replace(EXAMPLE, maintenance_rate=D("26.125"), loan=D("0")))

        self.assertIn('value="26.125"', field_of(html, "maintenanceRate"))
        self.assertIn('value="0.00"', field_of(html, "loan"))

    def test_every_field_has_a_label_and_a_hint(self):
        html = content_of(render())

        for name in FIELDS:
            self.assertIn('id="leverage-%s"' % name, html)
            self.assertIn('<label for="leverage-%s">' % name, html)
        self.assertEqual(html.count('class="pp-field-hint"'), len(FIELDS))

    def test_every_field_for_a_figure_is_one_the_script_checks(self):
        valid = script_of("figure_cells.js").split("const IS_VALID = {")[1].split("\n    };")[0]
        checked = set(re.findall(r"^        (\w+): ", valid, re.MULTILINE))

        html = content_of(render())
        self.assertEqual(set(re.findall(r'data-margin-figure="([^"]*)"', html)), checked)
        self.assertEqual(checked | {"currency"}, set(FIELDS))


class DataTest(unittest.TestCase):
    def test_script_gets_the_example_as_figures_and_as_text(self):
        data = data_of(render(number_format=GERMAN))

        self.assertEqual(data["example"]["securities"], {"value": "100000", "text": "100.000,00"})
        self.assertEqual(data["example"]["initialRate"], {"value": "50", "text": "50,00"})
        self.assertEqual(data["example"]["currency"], "EUR")
        self.assertEqual(sorted(data["example"]), sorted(FIELDS))
        self.assertEqual(data["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_script_gets_the_texts_that_stand_in_place_of_a_figure(self):
        data = data_of(render())

        self.assertEqual(data["texts"], {"missing": labels.MISSING, "never": labels.NEVER, "reached": labels.REACHED})
        # each of them is used
        script = script_of("figure_cells.js")
        for name in data["texts"]:
            self.assertIn("data.texts.%s" % name, script)

    def test_text_of_a_field_is_the_text_the_script_resets_it_to(self):
        html = render(number_format=GERMAN)
        example = data_of(html)["example"]

        for name in FIELDS:
            text = example[name] if name == "currency" else example[name]["text"]
            self.assertIn('value="%s"' % text, field_of(html, name), name)

    def test_another_account_reaches_the_script(self):
        example = replace(EXAMPLE, securities=D("2500.5"), currency="USD", fall=D("35"))
        data = data_of(render(example))

        self.assertEqual(data["example"]["currency"], "USD")
        self.assertEqual(data["example"]["securities"], {"value": "2500.5", "text": "2,500.50"})
        self.assertEqual(data["example"]["fall"], {"value": "35", "text": "35.00"})


class FiguresTest(unittest.TestCase):
    def cells(self, html: str, row: str) -> list:
        return re.findall(r'<span data-margin-row="%s" data-margin="([^"]*)">' % row, content_of(html))

    def test_tiles_show_the_account_as_entered_and_the_table_both_rows(self):
        html = render()

        self.assertEqual(self.cells(html, "now"), TILES + FIGURES)
        self.assertEqual(self.cells(html, "after-fall"), FIGURES)

    def test_table_names_every_figure_and_says_what_it_is(self):
        html = content_of(render())
        rows = re.findall(r"<tr><td>([^<]*)</td>.*?<td>([^<]*)</td></tr>", html)

        self.assertEqual(
            [name for name, _ in rows],
            [
                labels.GROSS_POSITION,
                labels.LOAN,
                labels.NET_LIQUIDATION,
                labels.EQUITY_WITH_LOAN,
                labels.INITIAL_MARGIN,
                labels.MAINTENANCE_MARGIN,
                labels.AVAILABLE_FUNDS,
                labels.EXCESS_LIQUIDITY,
                labels.CUSHION,
                labels.LEVERAGE,
                labels.BUYING_POWER,
                labels.FALL_UNTIL_SOLD,
            ],
        )
        self.assertEqual(rows[7][1], labels.EXCESS_LIQUIDITY_MEANING)
        self.assertTrue(all(meaning for _, meaning in rows))

    def test_every_cell_is_one_the_script_can_fill(self):
        figures = script_of("figure_cells.js").split("const FIGURES = {")[1].split("\n    };")[0]
        written = set(re.findall(r"^        (\w+): ", figures, re.MULTILINE))

        self.assertEqual(written, set(FIGURES))

    def test_every_figure_is_one_the_calculation_returns(self):
        returned = script_of("margin.js").split("        return {\n            securities:")[1].split("};")[0]

        self.assertEqual(["securities"] + re.findall(r"^            (\w+): ", returned, re.MULTILINE), FIGURES)

    def test_cells_are_empty_until_the_script_fills_them(self):
        html = content_of(render())

        empty = r'<span data-margin-row="[^"]*" data-margin="[^"]*">%s</span>' % labels.MISSING
        self.assertEqual(len(re.findall(empty, html)), len(TILES) + 2 * len(FIGURES))

    def test_notices_are_hidden_until_the_script_shows_them(self):
        html = content_of(render())

        notices = (
            ("not-kept", "warning", labels.NOT_KEPT),
            ("no-result", "warning", labels.NO_RESULT),
            ("sold", "error", labels.SOLD),
            ("warned", "warning", labels.WARNED),
            ("blocked", "info", labels.BLOCKED),
        )
        for name, kind, text in notices:
            tag = re.search(r'<div [^>]*data-margin-notice="%s"[^>]*>' % name, html).group(0)
            self.assertIn(" hidden", tag)
            self.assertIn("pp-notice-%s" % kind, tag)
            self.assertIn(text, html)

    def test_every_state_of_the_calculation_has_its_notice(self):
        state_of = script_of("margin.js").split("    function stateOf(")[1].split("\n    }\n")[0]
        states = set(re.findall(r"'(\w+)'", state_of))
        self.assertEqual(states, {"sold", "warned", "blocked", "fine"})

        html = content_of(render())
        for state in states - {"fine"}:
            self.assertIn('data-margin-notice="%s"' % state, html)
        self.assertIn("['sold', 'warned', 'blocked']", script_of("figure_cells.js"))


class ChartsTest(unittest.TestCase):
    def test_three_charts_without_figures(self):
        charts = charts_of(render())

        self.assertEqual(sorted(charts), ["leverage", "liquidity", "parts"])
        self.assertEqual(
            {name: made["type"] for name, made in charts.items()},
            {"parts": "bar", "liquidity": "line", "leverage": "line"},
        )
        for made in charts.values():
            self.assertTrue(all(series["values"] == [] for series in made["series"]))

    def test_bars_are_stacked_and_stand_for_the_two_margins(self):
        parts = charts_of(render())["parts"]

        self.assertTrue(parts["stacked"])
        self.assertEqual(parts["categories"], [labels.PARTS_KEEP, labels.PARTS_OPEN])
        self.assertEqual(
            [series["label"] for series in parts["series"]],
            [labels.PARTS_LOAN, labels.PARTS_MARGIN, labels.PARTS_FREE],
        )
        # the script leaves the two names along the axis as they are
        self.assertRegex(script_of("figure_cells.js"), r"draw\(\s*'parts',\s*null,")

    def test_lines_follow_the_fall_of_prices(self):
        charts = charts_of(render())

        self.assertEqual(charts["liquidity"]["categories"], [])
        self.assertEqual(
            [series["label"] for series in charts["liquidity"]["series"]],
            [labels.EXCESS_LIQUIDITY, labels.AVAILABLE_FUNDS],
        )
        self.assertEqual(
            [series["label"] for series in charts["leverage"]["series"]], [labels.LEVERAGE, labels.LEVERAGE_LIMIT]
        )

    def test_every_axis_says_what_it_shows_and_in_which_unit(self):
        charts = charts_of(render())

        self.assertEqual(charts["parts"]["xLabel"], labels.PARTS_X)
        for name in ("liquidity", "leverage"):
            self.assertEqual(charts[name]["xLabel"], "Fall of prices (%)")
        self.assertEqual(charts["liquidity"]["yLabel"], "Amount")
        self.assertEqual(charts["leverage"]["yLabel"], "Leverage")

        # the currency is entered in the page; the script names it for the two charts of amounts
        for made in charts.values():
            self.assertNotIn("unit", made)
        drawings = drawings_of(script_of("figure_cells.js"))
        self.assertEqual(sorted(drawings), sorted(charts))
        self.assertEqual(
            {name: "now.currency" in drawing for name, drawing in drawings.items()},
            {"parts": True, "liquidity": True, "leverage": False},
        )

    def test_arrows_mark_both_limits_in_both_line_charts(self):
        html = render()

        limits = script_of("margin.js").split("    function limitsOf(")[1].split("\n    }\n")[0]
        names = dict(re.findall(r"\['(\w+)', account\.(\w+)\]", limits))
        self.assertEqual(names, {"blocked": "initialRate", "sold": "maintenanceRate"})

        # each has its texts
        marks = data_of(html)["marks"]
        self.assertEqual(set(marks), set(names))
        for texts in marks.values():
            self.assertEqual(texts["ahead"].count("{fall}"), 1)
            self.assertNotIn("{", texts["reached"])

        # each is on the line of the figure that is used up there, or where the leverage gets to
        drawn = {}
        for name, drawing in drawings_of(script_of("figure_cells.js")).items():
            series = re.search(r"marksOf\(limits, \{ (.*?) \}\)", drawing)
            if series:
                lines = [line["label"] for line in charts_of(html)[name]["series"]]
                # of "state ... ? 0 : 1" the last one: the point is still ahead
                found = re.findall(r"(\w+): (?:[^,]*: )?(\d)", series[1])
                drawn[name] = {limit: lines[int(index)] for limit, index in found}
        self.assertEqual(
            drawn,
            {
                "liquidity": {"sold": labels.EXCESS_LIQUIDITY, "blocked": labels.AVAILABLE_FUNDS},
                "leverage": {"sold": labels.LEVERAGE_LIMIT, "blocked": labels.LEVERAGE},
            },
        )

    def test_charts_write_figures_the_way_portfolio_performance_writes_them(self):
        charts = charts_of(render(number_format=GERMAN))

        for made in charts.values():
            self.assertEqual(made["format"], {"decimalSeparator": ",", "groupingSeparator": "."})


class PageTest(unittest.TestCase):
    def test_page_is_complete(self):
        html = render()

        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertIn("<title>%s</title>" % labels.TITLE, html)
        # no heading with the name: Portfolio Performance shows it above the page
        self.assertNotIn("<h1", html)
        for heading in (labels.ACCOUNT_HEADING, labels.FIGURES_HEADING, labels.TABLE_HEADING):
            self.assertIn("<h2>%s</h2>" % heading, html)

    def test_scripts_come_in_the_order_in_which_they_use_each_other(self):
        html = render()

        shared = html.index("window.ppFields = function")
        calculation = html.index("window.ppLeverageMargin = ")
        cells = html.index("const calculation = window.ppLeverageMargin")

        self.assertEqual(html.count("window.ppFields = function"), 1)
        self.assertLess(shared, cells)
        self.assertLess(calculation, cells)
        self.assertIn("customElements.define('pp-chart'", html)
        self.assertIn("[data-margin-row] {", html)

    def test_what_a_figure_is_may_take_several_lines(self):
        html = render()

        self.assertIn('<div class="leverage-figures"><table', html)
        self.assertIn(".leverage-figures td:last-child {", html)

    def test_page_reads_nothing_but_the_language(self):
        # another file open in Portfolio Performance: the same page
        document = load_document()
        other = replace(document.gui, today=date(2030, 1, 1))

        self.assertEqual(render_page(EXAMPLE, document.gui), render_page(EXAMPLE, other))


if __name__ == "__main__":
    unittest.main()
