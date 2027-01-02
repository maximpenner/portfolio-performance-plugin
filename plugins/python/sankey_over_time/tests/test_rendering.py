import json
import re
import unittest
from dataclasses import replace

from support import PLUGIN, document, example

from parse import Format

from calculating import calculate
from rendering import labels, render_page

GERMAN = Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy")
SCRIPT = (PLUGIN / "rendering" / "page.js").read_text(encoding="utf-8")


def render(number_format=None, source=None, **changes) -> str:
    """:param changes: of the results"""
    opened = source or example()
    gui = opened.gui if number_format is None else replace(opened.gui, format=number_format)
    return render_page(replace(calculate(opened), **changes), gui)


def content_of(html: str) -> str:
    """Only the content, without its data and without the scripts after it."""
    body = re.sub(r'<script type="application/json".*?</script>', "", html[html.index("<body>") :])
    return body[: body.index("<script>")] if "<script>" in body else body


def data_of(html: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="sankey-data">(.*?)</script>', html).group(1))


def diagram_of(html: str) -> dict:
    return json.loads(re.search(r'<pp-sankey><script type="application/json">(.*?)</script>', html).group(1))


class PageTest(unittest.TestCase):
    def test_the_columns_are_the_days_and_today(self):
        html = render(GERMAN)

        self.assertEqual(diagram_of(html)["columns"], ["31.12.2022", "31.12.2023", labels.TODAY])
        self.assertEqual(data_of(html)["days"], ["31.12.2022", "31.12.2023", "30.06.2024"])
        self.assertEqual(data_of(html)["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_the_script_gets_every_figure(self):
        data = data_of(render())

        self.assertEqual((data["accounts"], data["currency"]), (["New Bank", "Old Bank"], "EUR"))
        self.assertEqual(data["securities"], ["Example Fund", "Example AG"])
        self.assertEqual(
            data["holdings"][0],
            {"day": 0, "account": 1, "security": 0, "shares": 100.0, "price": 10.0, "value": 1000.0, "paid": 900.0},
        )
        self.assertIn(
            {
                "day": 2, "security": 0, "source": 1, "target": None, "shares": 70.0, "valueBefore": 840.0,
                "valueAfter": None, "paid": 650.0, "received": 980.0, "hasDeliveries": False,
            },
            data["flows"],
        )

    def test_the_choices_and_what_is_chosen_at_first(self):
        content = content_of(render())

        ids = re.findall(r"getElementById\('(sankey-(?!data)\w+)'\)", SCRIPT)
        self.assertEqual(len(ids), 6)
        for id_ in ids[:3]:
            self.assertIn('<select id="%s"' % id_, content.replace('<select class="pp-select" id', "<select id"))
        for id_ in ids[3:]:
            self.assertIn('<input type="checkbox" id="%s">' % id_, content)
        self.assertIn('<option value="2" selected>2 %</option>', content)
        self.assertIn('<option value="0">%s</option>' % labels.NO_LIMIT, content)

    def test_each_choice_has_its_name_and_its_hint(self):
        # from the name of each choice to the name of the next one
        rows = dict(row.split('">', 1) for row in content_of(render()).split('<label for="')[1:])

        for id_, label, hint in (
            ("sankey-measure", labels.MEASURE, labels.MEASURE_HINT),
            ("sankey-colors", labels.COLORS, labels.COLORS_HINT),
            ("sankey-limit", labels.LIMIT, labels.LIMIT_HINT),
            ("sankey-keep", labels.KEEP_ROOM, labels.KEEP_ROOM_HINT),
            ("sankey-lines", labels.LINES, labels.LINES_HINT),
            ("sankey-turns", labels.FEWEST_TURNS, labels.FEWEST_TURNS_HINT),
        ):
            self.assertTrue(rows[id_].startswith(label + "</label>"), id_)
            self.assertIn('<span class="pp-field-hint">%s</span>' % hint, rows[id_])

    def test_the_script_finds_every_text_and_fills_what_it_names(self):
        texts = data_of(render())["texts"]

        self.assertEqual(set(re.findall(r"\btexts\.(\w+)", SCRIPT)), set(texts))
        given = {"count", "day", "from", "to", "security", "before", "after"}
        for text in texts.values():
            self.assertLessEqual(set(re.findall(r"\{(\w+)\}", text)), given)

    def test_the_calculation_comes_before_the_script_that_uses_it(self):
        html = render()

        self.assertLess(html.index("window.holdingsDiagram ="), html.index("window.holdingsDiagram.of(data, {\n "))

    def test_what_no_column_has_is_listed(self):
        content = content_of(render())
        row = re.search(r"<tbody>(.*?)</tbody>", content).group(1)

        self.assertEqual(
            re.findall(r">([^<>]+)</td>", row),
            ["2024", "Example AG", "Old Bank", "5", "150.00 EUR", "170.00 EUR", "20.00 EUR"],
        )
        self.assertNotIn(labels.PASSED_NONE, content)

        without = content_of(render(passed=()))
        self.assertIn(labels.PASSED_NONE, without)
        self.assertNotIn("<table", without)

    def test_notices_only_if_there_is_something_to_say(self):
        self.assertNotIn("pp-notice", content_of(render()))

        content = content_of(render(left_out_since=202, not_counted=("A", "B"), short=("C",)))
        self.assertIn(labels.LEFT_OUT % (202, 100), content)
        self.assertIn(labels.NOT_COUNTED % "A, B", content)
        self.assertIn(labels.SHORT % "C", content)

    def test_a_file_without_shares(self):
        html = render(source=document())

        self.assertIn(labels.NO_HOLDINGS, html)
        self.assertNotIn("<script>(", html)
        self.assertNotIn("sankey-data", html)
        self.assertNotIn("<pp-sankey>", html)

    def test_a_name_is_text(self):
        names = ("<b>Fund</b></script>", "Example AG")
        html = render(securities=names)

        self.assertNotIn("<b>Fund", html)
        self.assertEqual(data_of(html)["securities"], list(names))


if __name__ == "__main__":
    unittest.main()
