import json
import re
import unittest
from dataclasses import replace
from datetime import date

from support import PLUGIN, load_document

from parse import Format

from calculating import calculate
from rendering import labels, render_page

GERMAN = Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy")


def render(document=None, number_format=None, **changes) -> str:
    """:param changes: of the results"""
    document = document or load_document()
    gui = document.gui if number_format is None else replace(document.gui, format=number_format)
    return render_page(replace(calculate(document), **changes), gui)


def content_of(html: str) -> str:
    """Only the content, without its data: the scripts after it name the elements as well."""
    body = html[html.index("<body>") : html.index("<script>")]
    return re.sub(r'<script type="application/json".*?</script>', "", body)


def data_of(html: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="progression-data">(.*?)</script>', html).group(1))


def chart_of(html: str) -> dict:
    return json.loads(re.search(r'<pp-chart><script type="application/json">(.*?)</script>', html).group(1))


class PageTest(unittest.TestCase):
    def test_the_time_filter_comes_first_and_starts_with_all_days(self):
        content = content_of(render())

        self.assertTrue(content.startswith('<body><pp-period from="2023-01-02" to="2024-08-01"></pp-period>'))

    def test_the_chart_has_the_net_worth_of_every_day(self):
        chart = chart_of(render())

        self.assertEqual((chart["type"], chart["yLabel"], chart["unit"]), ("line", "Net worth", "EUR"))
        self.assertEqual((chart["categories"][0], chart["categories"][-1]), ("01/02/2023", "08/01/2024"))
        (series,) = chart["series"]
        self.assertEqual((series["values"][0], series["values"][-1]), (1000.0, 1180.75))
        self.assertEqual(len(series["values"]), len(chart["categories"]))

    def test_the_first_day_belongs_to_the_first_figure(self):
        self.assertEqual(data_of(render())["firstDay"], "2023-01-02")

    def test_the_script_gets_the_days_with_a_transaction(self):
        self.assertEqual(data_of(render(booked=(0, 3, 577)))["booked"], [0, 3, 577])

    def test_dates_and_separators_of_the_language(self):
        html = render(number_format=GERMAN)

        self.assertEqual(chart_of(html)["categories"][0], "02.01.2023")
        self.assertEqual(data_of(html)["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_the_script_finds_its_elements(self):
        html = render()
        content = content_of(html)
        script = (PLUGIN / "rendering" / "page.js").read_text(encoding="utf-8")

        used = set(re.findall(r"part\('(\w+)'\)", script))
        self.assertEqual(used, set(re.findall(r'data-progression="(\w+)"', content)))
        for tag in ("<pp-period ", "<pp-chart>"):
            self.assertEqual(content.count(tag), 1, tag)
        for calculation in ("window.progressionExtremes", "window.progressionExponential"):
            self.assertLess(html.index(calculation + " ="), html.index(calculation + ".of("))

    def test_the_script_fills_every_text_with_what_it_names(self):
        script = (PLUGIN / "rendering" / "page.js").read_text(encoding="utf-8")
        texts = data_of(render())["texts"]

        named = set(re.findall(r"texts\.(?:inChart\.|below\.)?(\w+)", script)) - {"inChart", "below"}
        # both points of the chart are written by one line of the script
        self.assertIn("texts.inChart[name]", script)
        self.assertEqual(
            named | {"highest", "lowest"}, {*texts, *texts["inChart"], *texts["below"]} - {"inChart", "below"}
        )
        filled = set(re.findall(r"(\w+): ", script))
        for text in re.findall(r"\{(\w+)\}", json.dumps(texts)):
            self.assertIn(text, filled)

    def test_what_is_not_counted_is_named(self):
        self.assertNotIn("Not counted", content_of(render()))

        net_worth = replace(calculate(load_document()).net_worth, not_counted=("Cash USD", "Dollar Fund"))
        self.assertIn("no exchange rate for them: Cash USD, Dollar Fund.", content_of(render(net_worth=net_worth)))

    def test_a_first_transaction_too_long_ago_is_named(self):
        self.assertIn("The first transaction is from the year 24.", content_of(render(left_out_since=date(24, 3, 1))))

    def test_without_transactions(self):
        html = render(replace(load_document(), transactions=()))

        self.assertIn("The file has no transactions", content_of(html))
        self.assertNotIn(labels.EXPLANATION[0], content_of(html))
        self.assertNotIn("<pp-", content_of(html))
        self.assertNotIn("window.progression", html)


if __name__ == "__main__":
    unittest.main()
