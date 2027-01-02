import json
import re
import unittest
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal as D

import support

from parse import Format, TransactionKind
from render import (
    Cell,
    ChartAxis,
    ChartLine,
    ChartMark,
    ChartPlace,
    ChartSeries,
    Column,
    Formatter,
    Markup,
    SankeyBand,
    SankeyBlock,
    button,
    chart,
    copy_text,
    code,
    details,
    dialog,
    element,
    fields,
    long_text_input,
    markup,
    net_worth_notices,
    page,
    paragraph,
    period_filter,
    sankey,
    section,
    select,
    slider,
    table,
    tabs,
    text_input,
)
from render import transaction_cells as cells



class MarkupTest(unittest.TestCase):
    def test_text_is_escaped_and_markup_is_not(self):
        self.assertEqual(markup("<b>", Markup("<i>")), "&lt;b&gt;<i>")
        self.assertEqual(element("td", "1 < 2", class_="pp-number"), '<td class="pp-number">1 &lt; 2</td>')

    def test_attributes(self):
        self.assertEqual(
            element("tr", data_pp_action="show", hidden=True, title=None), '<tr data-pp-action="show" hidden></tr>'
        )


class FormatterTest(unittest.TestCase):
    def test_american(self):
        formatter = Formatter(Format(".", ",", "MM/dd/yyyy"))
        self.assertEqual(formatter.amount(D("1234567.895"), "EUR"), "1,234,567.90 EUR")
        self.assertEqual(formatter.shares(D("10.500")), "10.5")
        self.assertEqual(formatter.date(date(2024, 12, 31)), "12/31/2024")
        self.assertEqual(formatter.date_time(datetime(2024, 2, 1, 9, 30)), "02/01/2024 09:30")
        self.assertEqual(formatter.date_time(datetime(2024, 2, 1)), "02/01/2024")

    def test_german(self):
        formatter = Formatter(Format(",", ".", "dd.MM.yyyy"))
        self.assertEqual(formatter.amount(D("1234567.895"), "EUR"), "1.234.567,90 EUR")
        self.assertEqual(formatter.amount(D("-0.005")), "-0,01")
        self.assertEqual(formatter.shares(D("0.00636567")), "0,00636567")
        self.assertEqual(formatter.date(date(2024, 12, 31)), "31.12.2024")

    def test_a_figure_in_a_field_has_the_decimals_it_has(self):
        formatter = Formatter(Format(",", ".", "dd.MM.yyyy"))
        self.assertEqual(formatter.plain(D("1234.5")), "1.234,50")
        self.assertEqual(formatter.plain(D("0.123400")), "0,1234")
        self.assertEqual(formatter.plain(D("26.375"), fewest=0), "26,375")
        self.assertEqual(formatter.plain(D("1E+2"), fewest=0), "100")
        # Portfolio Performance stores no more than eight
        self.assertEqual(formatter.plain(D(1) / 3), "0,33333333")

    def test_separators_and_patterns_of_other_languages(self):
        # Switzerland groups with an apostrophe, France with a narrow space
        self.assertEqual(Formatter(Format(".", "\u2019", "dd.MM.yyyy")).number(D("1234.5")), "1\u2019234.50")
        self.assertEqual(Formatter(Format(",", "\u202f", "dd/MM/yyyy")).number(D("1234.5")), "1\u202f234,50")
        # Hungary ends the date with a full stop; a percent sign is no code of Python
        self.assertEqual(Formatter(Format(",", ".", "yyyy. MM. dd.")).date(date(2024, 3, 9)), "2024. 03. 09.")
        self.assertEqual(Formatter(Format(",", ".", "dd%MM%yyyy")).date(date(2024, 3, 9)), "09%03%2024")

    def test_pattern_that_is_no_numeric_date_falls_back_to_the_iso_date(self):
        for pattern in ("", "dd.MM", "dd.MM.yy", "d MMM yyyy", "yyyy-MM-dd-dd"):
            self.assertEqual(Formatter(Format(".", ",", pattern)).date(date(2024, 3, 9)), "2024-03-09", pattern)


class ElementsTest(unittest.TestCase):
    def test_table_marks_numeric_columns(self):
        html = table([Column("Year"), Column("Sum", numeric=True)], [[2024, "1.00"]], footer=["Total", "1.00"])
        self.assertIn('<th class="pp-number">Sum</th>', html)
        self.assertIn("<tfoot><tr><td>Total</td>", html)
        self.assertIn('<table class="pp-table">', html)

    def test_table_that_can_be_sorted_is_marked(self):
        html = table([Column("Year")], [[2024]], sortable=True)
        self.assertIn('<table class="pp-table pp-sortable">', html)

    def test_cell_carries_what_it_is_sorted_by(self):
        figure = Column("Sum", numeric=True)
        columns = [Column("Day"), Column("Time"), figure, figure, Column("Count"), Column("Rest")]
        row = [
            Cell("03/09/2024", sort=date(2024, 3, 9)),
            Cell("03/09/2024 14:05", sort=datetime(2024, 3, 9, 14, 5)),
            Cell("1,234.50 EUR", sort=D("1234.5")),
            # written out, not as 1E+3
            Cell("1,000.00 EUR", sort=D("1E+3")),
            Cell("seven", sort=7),
            Cell("<none>", sort=None),
        ]
        html = table(columns, [row])

        self.assertIn('<td data-sort="2024-03-09">03/09/2024</td>', html)
        self.assertIn('<td data-sort="2024-03-09T14:05:00">03/09/2024 14:05</td>', html)
        self.assertIn('<td class="pp-number" data-sort="1234.5">1,234.50 EUR</td>', html)
        self.assertIn('<td class="pp-number" data-sort="1000">1,000.00 EUR</td>', html)
        self.assertIn('<td data-sort="7">seven</td>', html)
        self.assertIn('<td data-sort="">&lt;none&gt;</td>', html)

    def test_tabs_can_stand_under_the_name_of_a_group(self):
        html = tabs([("One", "a"), ("Two", "b", "Group"), ("Three", "c", "Group"), ("Four", "<d>", None)])
        self.assertEqual(
            html,
            '<pp-tabs><pp-tab label="One">a</pp-tab><pp-tab label="Two" group="Group">b</pp-tab>'
            '<pp-tab label="Three" group="Group">c</pp-tab><pp-tab label="Four">&lt;d&gt;</pp-tab></pp-tabs>',
        )

    def test_page_contains_only_the_files_it_needs(self):
        plain = page("Title", tabs([("One", "text")]))
        self.assertIn("<pp-tabs>", plain)
        self.assertIn("customElements.define('pp-tabs'", plain)
        self.assertNotIn("customElements.define('pp-timeline'", plain)
        self.assertNotIn("customElements.define('pp-chart'", plain)

    def test_page_brings_a_library_only_if_a_script_of_the_plugin_calls_it(self):
        calling = page("Title", paragraph("text"), scripts=["const mine = window.ppFields({});"])
        self.assertEqual(1, calling.count("window.ppFields = function"))
        # the library first: the script of the plugin uses it
        self.assertLess(calling.index("window.ppFields = function"), calling.index("const mine ="))

        other = page("Title", paragraph("text"), scripts=["const mine = {};"])
        self.assertNotIn("window.ppFields = function", other)

    def test_input_has_no_closing_tag_and_shows_its_state(self):
        html = text_input("12,50", numeric=True, invalid=True, placeholder="0,00")
        self.assertTrue(html.startswith("<input "))
        self.assertNotIn("</input>", html)
        self.assertIn('class="pp-input pp-number pp-invalid"', html)
        self.assertIn('value="12,50"', html)

    def test_long_text_has_a_field_with_one_line_in_an_element_with_the_texts_of_its_window(self):
        self.assertEqual(
            '<pp-long-text heading="Remark"><textarea class="pp-input" rows="1" data-line="a"></textarea>'
            "</pp-long-text>",
            long_text_input("Remark", data_line="a"),
        )
        html = long_text_input("A & B", "first\n<second>", label="Mehr", close_label="Zu")
        self.assertIn('<pp-long-text heading="A &amp; B" label="Mehr" close-label="Zu">', html)
        self.assertIn(">first\n&lt;second&gt;</textarea>", html)
        # a browser drops a line break right after the start of a <textarea>
        self.assertIn(">\n\nbegins below</textarea>", long_text_input("Remark", "\nbegins below"))
        # the script knows the element in every page: what is typed into its window is typed into the field
        whole = page("Title", html)
        self.assertIn("customElements.define('pp-long-text'", whole)
        self.assertIn("this.field.value = this.area.value;", whole)
        self.assertIn("this.field.dispatchEvent(new Event(name, { bubbles: true }));", whole)
        # the first words also of lines that a script set before the field was part of the page
        self.assertIn("field.value = '';\n                field.value = text;", whole)
        # and the window has no button of its own
        self.assertIn("pp-dialog[hidden] {", whole)

    def test_fields_have_their_name_before_and_their_remark_behind_them(self):
        html = fields(
            [
                ("fees", "Fees", text_input("9,00", numeric=True, id="fees"), "Of the <whole> trade."),
                ("name", "Name", text_input(id="name"), ""),
            ]
        )
        self.assertTrue(html.startswith('<div class="pp-fields"><label for="fees">Fees</label><input '))
        self.assertIn(' id="fees"><span class="pp-field-hint">Of the &lt;whole&gt; trade.</span>', html)
        # a field without a remark keeps its place in the third column
        self.assertTrue(html.endswith(' id="name"><span class="pp-field-hint"></span></div>'))

    def test_select_marks_the_selected_entry(self):
        html = select([("a", "First"), ("b", "Second")], selected="b")
        self.assertIn('<option value="a">First</option>', html)
        self.assertIn('<option value="b" selected>Second</option>', html)

    def test_button_does_not_submit(self):
        self.assertEqual('<button type="button" class="pp-button">Go</button>', button("Go"))

    def test_code_shows_html_as_text(self):
        self.assertEqual('<pre class="pp-code">&lt;b&gt;</pre>', code("<b>"))

    def test_section_is_closed_unless_opened(self):
        html = section("Name", "text", data_id="a")
        self.assertEqual(
            '<details class="pp-section" data-id="a"><summary>Name</summary>'
            '<div class="pp-section-content">text</div></details>',
            html,
        )
        self.assertIn('<details class="pp-section" open>', section("Name", "text", opened=True))

    def test_dialog_holds_its_texts_and_its_content(self):
        self.assertEqual(
            '<pp-dialog label="More" heading="A &amp; B"><p>text</p></pp-dialog>',
            dialog("More", "A & B", paragraph("text")),
        )
        self.assertIn(' close-label="Schlie\u00dfen">', dialog("More", "All", "text", close_label="Schlie\u00dfen"))

    def test_details_are_closed_unless_opened(self):
        self.assertEqual('<details class="pp-details"><summary>More</summary>text</details>', details("More", "text"))
        self.assertIn("<details class=\"pp-details\" open>", details("More", "text", opened=True))


class SliderTest(unittest.TestCase):
    def test_slider_has_its_range_and_its_value(self):
        self.assertEqual(
            '<input type="range" min="-80" max="80" step="5" value="0" class="pp-slider" id="market">',
            slider(0, -80, 80, step=5, id="market"),
        )


class PeriodFilterTest(unittest.TestCase):
    def test_starts_with_its_two_days(self):
        self.assertEqual(
            '<pp-period from="2018-01-02" to="2024-07-15" id="time"></pp-period>',
            period_filter(date(2018, 1, 2), date(2024, 7, 15), id="time"),
        )
        self.assertEqual("<pp-period></pp-period>", period_filter())

    def test_page_brings_its_files_only_with_the_filter(self):
        html = page("Title", period_filter())
        # what the element reads its fields with comes first
        self.assertLess(html.index("window.ppPeriodTimes ="), html.index("customElements.define('pp-period'"))
        self.assertIn(".pp-period-moment {", html)

        self.assertNotIn("ppPeriodTimes", page("Title", paragraph("text")))


class NetWorthNoticesTest(unittest.TestCase):
    DAYS = (date(2024, 1, 1),)

    def test_nothing_to_say(self):
        self.assertEqual([], net_worth_notices(self.DAYS, None, ()))

    def test_no_transaction(self):
        (only,) = net_worth_notices((), None, ())
        self.assertIn("The file has no transactions", only)

    def test_what_is_missing(self):
        left_out, not_counted = net_worth_notices(self.DAYS, date(24, 3, 1), ("Cash USD", "A & B"))
        self.assertIn("The first transaction is from the year 24.", left_out)
        self.assertIn("no exchange rate for them: Cash USD, A &amp; B.", not_counted)


class ChartTest(unittest.TestCase):
    def data_of(self, html):
        return json.loads(re.search(r'<script type="application/json">(.*?)</script>', html, re.S).group(1))

    def test_chart_holds_its_figures_as_json(self):
        html = chart(
            "bar",
            [2023, 2024],
            [ChartSeries("Fees", [D("1.50"), None]), ChartSeries("Taxes", [D("2"), D("3")], color="#123456")],
            title="Costs",
            x_label="Year",
            y_label="Costs per year",
            unit="EUR",
            number_format=Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy"),
            stacked=True,
        )
        self.assertTrue(html.startswith("<pp-chart>"))

        data = self.data_of(html)
        self.assertEqual("bar", data["type"])
        self.assertEqual(["2023", "2024"], data["categories"])
        self.assertEqual({"label": "Fees", "values": [1.5, None]}, data["series"][0])
        self.assertEqual({"label": "Taxes", "values": [2.0, 3.0], "color": "#123456"}, data["series"][1])
        self.assertEqual({"decimalSeparator": ",", "groupingSeparator": "."}, data["format"])
        self.assertEqual(("Costs", "EUR", 2, True), (data["title"], data["unit"], data["decimals"], data["stacked"]))
        self.assertEqual(("Year", "Costs per year"), (data["xLabel"], data["yLabel"]))
        self.assertNotIn("filled", data)

    def test_chart_without_labels_of_its_axes_names_none(self):
        data = self.data_of(chart("pie", ["a"], [ChartSeries("A", [D(1)])]))

        self.assertNotIn("xLabel", data)
        self.assertNotIn("yLabel", data)

    def test_marks_name_their_line_and_the_place_on_it(self):
        series = [ChartSeries("A", [D(1), D(2)])]

        data = self.data_of(chart("line", ["a", "b"], series, marks=[ChartMark(0, D("0.5"), "Here")]))
        self.assertEqual([{"series": 0, "at": 0.5, "text": "Here"}], data["marks"])

        self.assertNotIn("marks", self.data_of(chart("line", ["a", "b"], series)))

    def test_lines_go_from_place_to_place(self):
        series = [ChartSeries("A", [D(1), D(2)])]
        start, end = ChartPlace(0, D("1.5")), ChartPlace(0.5, D(2))

        plain, arrow = self.data_of(
            chart(
                "line", ["a", "b"], series,
                lines=[ChartLine(start, end, dashed=True), ChartLine(end, start, "Down", arrow="end", series=1)],
            )
        )["lines"]
        places = {"from": {"at": 0.0, "value": 1.5}, "to": {"at": 0.5, "value": 2.0}}
        self.assertEqual({"series": 0, "dashed": True, **places}, plain)
        self.assertEqual(
            {"series": 1, "text": "Down", "arrow": "end", "from": places["to"], "to": places["from"]}, arrow
        )

        self.assertNotIn("lines", self.data_of(chart("line", ["a", "b"], series)))

    def test_a_series_can_have_the_axis_on_the_right(self):
        series = [ChartSeries("A", [D(1)]), ChartSeries("B", [D(200)], on_right=True)]

        data = self.data_of(chart("line", ["a"], series, right_axis=ChartAxis("Weight", "kg", 1)))
        self.assertEqual({"label": "Weight", "unit": "kg", "decimals": 1}, data["rightAxis"])
        self.assertEqual({"label": "A", "values": [1.0]}, data["series"][0])
        self.assertEqual({"label": "B", "values": [200.0], "axis": "right"}, data["series"][1])

        data = self.data_of(chart("line", ["a"], series, right_axis=ChartAxis()))
        self.assertEqual({"decimals": 2}, data["rightAxis"])

        self.assertNotIn("rightAxis", self.data_of(chart("line", ["a"], series[:1])))

    def test_the_axes_can_start_at_zero(self):
        series = [ChartSeries("A", [D(1)])]

        self.assertIs(True, self.data_of(chart("line", ["a"], series, start_at_zero=True))["startAtZero"])
        self.assertNotIn("startAtZero", self.data_of(chart("line", ["a"], series)))

    def test_text_cannot_end_the_data_block(self):
        html = chart("pie", ["</script><b>"], [ChartSeries("A & B", [D(1)])])
        self.assertEqual(1, html.count("</script>"))
        self.assertNotIn("<b>", html)
        self.assertEqual(["</script><b>"], self.data_of(html)["categories"])

    def test_page_brings_chart_js_only_with_a_chart(self):
        with_chart = page("Title", chart("line", ["a"], [ChartSeries("A", [D(1)])]))
        self.assertIn("customElements.define('pp-chart'", with_chart)
        self.assertIn("Chart.js v", with_chart)
        # the page works without the internet: nothing is fetched from a server
        self.assertIsNone(re.search(r'<(script|link)[^>]*\s(src|href)=', with_chart))
        self.assertNotIn("customElements.define('pp-timeline'", with_chart)


class SankeyTest(unittest.TestCase):
    @staticmethod
    def data_of(html):
        return json.loads(re.search(r'<script type="application/json">(.*?)</script>', html).group(1))

    def test_blocks_and_bands_as_the_element_reads_them(self):
        html = sankey(
            [2023, 2024],
            [SankeyBlock("a", 0, "A", D("1.5"), group="G", color="blue", trace="t", details=[("Shares", "3")])],
            [SankeyBand("B", start_block="a", start=D("0.5")), SankeyBand("C", end_block="a", end=D(1), trace="t")],
            title="Title",
            legend=[("A", "blue")],
            unit="EUR",
            number_format=Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy"),
        )
        self.assertTrue(html.startswith("<pp-sankey>"))

        data = self.data_of(html)
        self.assertEqual(["2023", "2024"], data["columns"])
        self.assertEqual(
            [{"id": "a", "column": 0, "label": "A", "value": 1.5, "group": "G", "color": "blue", "trace": "t",
              "details": [["Shares", "3"]]}],
            data["blocks"],
        )
        self.assertEqual(
            [{"label": "B", "color": "gray", "from": "a", "start": 0.5},
             {"label": "C", "color": "gray", "to": "a", "end": 1.0, "trace": "t"}],
            data["bands"],
        )
        self.assertEqual([{"label": "A", "color": "blue"}], data["legend"])
        self.assertEqual(("Title", "EUR", 2), (data["title"], data["unit"], data["decimals"]))
        self.assertEqual({"decimalSeparator": ",", "groupingSeparator": "."}, data["format"])
        self.assertNotIn("height", data)
        for name in ("lanes", "lines", "fewestTurns"):
            self.assertNotIn(name, data)

    def test_the_places_of_the_groups(self):
        data = self.data_of(sankey(["a"], [], [], lanes=("B", "A"), lines=("A", "B"), fewest_turns=True))

        self.assertEqual((["B", "A"], ["A", "B"], True), (data["lanes"], data["lines"], data["fewestTurns"]))

    def test_page_brings_its_libraries_in_their_order(self):
        html = page("Title", sankey(["a"], [], []))
        parts = (
            "d3js.org/d3-array", "github.com/d3/d3-sankey", "window.ppSankeyLayout = ", "window.ppSankeyOrder = ",
            "define('pp-sankey'",
        )
        places = [html.index(part) for part in parts]

        self.assertEqual(sorted(places), places)
        self.assertNotIn("customElements.define('pp-sankey'", page("Title", paragraph("Text")))


class CopyTextTest(unittest.TestCase):
    def test_a_button_with_the_text_that_is_copied(self):
        html = copy_text("<ppta-1>")

        self.assertEqual(
            html, '<button type="button" class="pp-copy" title="Click to copy">&lt;ppta-1&gt;</button>'
        )
        # what makes a click copy it is part of every page
        self.assertIn("closest('.pp-copy')", page("Title", html))


class TransactionCellsTest(unittest.TestCase):
    def setUp(self):
        self.transactions = {t.uuid: t for t in support.load_document().transactions}
        self.formatter = Formatter(Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy"))

    def test_every_type_has_a_name_of_its_own(self):
        self.assertEqual(set(cells.KIND_LABELS), set(TransactionKind))
        self.assertEqual(len(set(cells.KIND_LABELS.values())), len(TransactionKind))

    def test_every_kind_has_a_color_of_the_palette(self):
        style = (support.SHARED / "web" / "pp-elements.css").read_text(encoding="utf-8")
        script = (support.SHARED / "web" / "pp-elements.js").read_text(encoding="utf-8")
        named = re.findall(r"'(\w+)'", re.search(r"const COLOR_NAMES = \[(.*?)\]", script).group(1))
        palette = re.findall(r"^    --ppe-(\w+): #[0-9a-f]{6};$", style, re.MULTILINE)

        self.assertEqual(palette, named)
        self.assertEqual(set(cells.KIND_COLORS), set(TransactionKind))
        self.assertLessEqual(set(cells.KIND_COLORS.values()), set(palette))

    def test_a_purchase(self):
        purchase = self.transactions["t3"]

        self.assertEqual(cells.date(purchase, self.formatter), Cell("10.01.2023", sort=datetime(2023, 1, 10)))
        self.assertEqual(cells.kind(purchase), "Buy")
        self.assertEqual(cells.security(purchase), purchase.security.name)
        self.assertEqual(cells.shares(purchase, self.formatter), Cell("10", sort=D(10)))
        self.assertEqual(cells.amount(purchase, self.formatter), Cell("505,00 EUR", sort=D(505)))
        self.assertEqual((cells.portfolio(purchase), cells.account(purchase)), ("Depot", "Cash EUR"))

    def test_a_time_of_day_is_written(self):
        self.assertEqual(cells.date(self.transactions["t6"], self.formatter).content, "01.02.2024 09:30")

    def test_what_a_transaction_does_not_have_is_empty(self):
        deposit = self.transactions["t1"]

        self.assertEqual(
            (cells.security(deposit), cells.shares(deposit, self.formatter), cells.portfolio(deposit)), ("", "", "")
        )

    def test_a_transfer_names_both_accounts_and_what_arrived(self):
        transfer = self.transactions["t7"]

        self.assertEqual(cells.account(transfer), "Cash EUR \u2192 Cash USD")
        # sorted by what was sent
        self.assertEqual(
            cells.amount(transfer, self.formatter), Cell("100,00 EUR \u2192 108,00 USD", sort=D(100))
        )

    def test_a_transfer_in_one_currency_names_its_amount_once(self):
        transfer = replace(self.transactions["t7"], target_amount=None)

        self.assertEqual(cells.amount(transfer, self.formatter).content, "100,00 EUR")
        self.assertEqual(cells.money(None, self.formatter), "")

    def test_a_route_without_a_start_is_empty(self):
        account = self.transactions["t1"].account

        self.assertEqual(cells.route(None, account), "")
        self.assertEqual(cells.route(account, None), "Cash EUR")

    def test_a_transaction_is_named_after_its_security_or_else_its_account(self):
        purchase, deposit = self.transactions["t3"], self.transactions["t1"]

        self.assertEqual(cells.subject(purchase), purchase.security.name)
        self.assertEqual(cells.subject(deposit), "Cash EUR")
        # a file can have a delivery whose security is missing
        self.assertEqual(cells.subject(replace(self.transactions["t12"], security=None)), "Depot")
        self.assertEqual(cells.subject(replace(deposit, account=None)), "")

    def test_details_of_a_sale(self):
        sale = replace(self.transactions["t6"], note="See the letter", source="letter.pdf")

        self.assertEqual(
            cells.details(sale, D(5), D(7), "ppta-t6", self.formatter, below_note=[("Refers to", "a letter")]),
            [
                ("Type", "Sell"),
                ("Date", "01.02.2024 09:30"),
                ("Security", sale.security.name),
                ("ISIN", sale.security.isin),
                ("Securities account", "Depot"),
                ("Cash account", "Cash EUR"),
                ("Shares", "10"),
                ("Amount", "588,00 EUR"),
                ("Fees", "5,00 EUR"),
                ("Taxes", "7,00 EUR"),
                ("Note", "See the letter"),
                ("Refers to", "a letter"),
                ("Source", "letter.pdf"),
                # the third entry makes it a button that copies
                ("Reference", "ppta-t6", "copy"),
            ],
        )

    def test_details_name_both_ends_of_a_transfer(self):
        cash = cells.details(self.transactions["t7"], D(0), D(0), "ppta-t7", self.formatter)
        self.assertEqual(
            cash[2:-1],
            [
                ("Cash account", "Cash EUR"),
                ("To cash account", "Cash USD"),
                ("Amount", "100,00 EUR"),
                ("Amount received", "108,00 USD"),
            ],
        )

        depot = self.transactions["t6"].portfolio
        moved = replace(self.transactions["t12"], target_portfolio=replace(depot, name="Other depot"))
        self.assertIn(
            ("To securities account", "Other depot"), cells.details(moved, D(0), D(0), "ppta-t12", self.formatter)
        )

    def test_details_leave_out_what_a_transaction_does_not_have(self):
        self.assertEqual(
            cells.details(self.transactions["t1"], D(0), D(0), "ppta-t1", self.formatter),
            [
                ("Type", "Deposit"),
                ("Date", "02.01.2023"),
                ("Cash account", "Cash EUR"),
                ("Amount", "1.000,00 EUR"),
                ("Reference", "ppta-t1", "copy"),
            ],
        )

    def test_details_name_fees_and_taxes_only_if_there_are_any(self):
        purchase = self.transactions["t3"]

        only_fees = cells.details(purchase, D(5), D(0), "ppta-t3", self.formatter)
        self.assertEqual([line for line in only_fees if line[0] in ("Fees", "Taxes")], [("Fees", "5,00 EUR")])

        only_taxes = cells.details(purchase, D(0), D(7), "ppta-t3", self.formatter)
        self.assertEqual([line for line in only_taxes if line[0] in ("Fees", "Taxes")], [("Taxes", "7,00 EUR")])

    def test_details_of_a_dividend_have_its_ex_date(self):
        dividend = self.transactions["t4"]

        self.assertIn(("Ex-date", "30.05.2023"), cells.details(dividend, D(0), D(0), "ppta-t4", self.formatter))


if __name__ == "__main__":
    unittest.main()
