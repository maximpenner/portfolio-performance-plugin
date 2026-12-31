import json
import re
import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from support import load_document

from builders import EURO, booking, security

from parse import Format, TransactionKind

from calculating import calculate
from rendering import render_page

GERMAN = Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy")


def render(document=None, number_format=None, **changes) -> str:
    """:param changes: of the results"""
    document = document or load_document()
    gui = document.gui if number_format is None else replace(document.gui, format=number_format)
    return render_page(replace(calculate(document), **changes), gui, document.file)


def content_of(html: str) -> str:
    """Only the content, without its data: the scripts after it name the elements as well."""
    body = html[html.index("<body>") : html.index("<script>")]
    return re.sub(r'<script type="application/json".*?</script>', "", body)


def data_of(html: str) -> dict:
    block = re.search(r'<script type="application/json" id="nw-in-fiat-and-assets-data">(.*?)</script>', html)
    return json.loads(block.group(1))


def chart_of(html: str) -> dict:
    return json.loads(re.search(r'<pp-chart><script type="application/json">(.*?)</script>', html).group(1))


class PageTest(unittest.TestCase):
    def test_the_chart_has_the_net_worth_on_the_left_and_room_for_the_asset_on_the_right(self):
        chart = chart_of(render())

        self.assertEqual((chart["categories"][0], chart["categories"][-1]), ("01/02/2023", "08/01/2024"))
        self.assertEqual((chart["yLabel"], chart["unit"]), ("Net worth", "EUR"))
        self.assertEqual(chart["rightAxis"]["label"], "Net worth in units of the asset")

        left, right = chart["series"]
        self.assertEqual((left["label"], left["values"][0]), ("In EUR (left axis)", 1000.0))
        self.assertEqual(len(left["values"]), len(chart["categories"]))
        self.assertNotIn("axis", left)
        # page.js fills it
        self.assertEqual((right["axis"], right["values"]), ("right", []))

    def test_every_asset_can_be_chosen(self):
        html = render()

        self.assertIn('<option value="S1">Example &lt;AG&gt;</option>', content_of(html))
        asset = data_of(html)["assets"]["S1"]
        self.assertEqual(asset["series"], "In Example <AG> (right axis)")
        self.assertIn("There are prices from 01/02/2023 to 12/30/2024.", asset["remark"])
        self.assertEqual((asset["start"], asset["prices"][0], asset["prices"][-1]), (0, 50.0, 58.5))

    def test_dates_and_separators_of_the_language(self):
        html = render(number_format=GERMAN)

        self.assertEqual(chart_of(html)["categories"][0], "02.01.2023")
        self.assertEqual(data_of(html)["format"], {"decimalSeparator": ",", "groupingSeparator": "."})
        self.assertIn("There are prices from 02.01.2023", data_of(html)["assets"]["S1"]["remark"])

    def test_the_choice_is_kept_for_the_file(self):
        document = load_document()

        self.assertEqual(data_of(render())["file"], "small")
        with_path = replace(document, file=replace(document.file, path="/home/me/small.xml"))
        self.assertEqual(data_of(render(with_path))["file"], "/home/me/small.xml")

    def test_prices_are_written_with_eight_digits(self):
        asset = replace(calculate(load_document()).assets[0], prices=(D(1) / D(3), D("12345.678912345")))

        self.assertEqual(data_of(render(assets=(asset,)))["assets"]["S1"]["prices"], [0.33333333, 12345.679])

    def test_the_script_finds_its_elements(self):
        html = render()
        content = content_of(html)

        ids = ('id="nw-in-fiat-and-assets-choice"', 'id="nw-in-fiat-and-assets-zero"')
        for part in (*ids, 'data-asset="prices"', 'data-asset="not-kept"', "<pp-chart>"):
            self.assertEqual(content.count(part), 1, part)
        calculation, use = "window.nwInFiatAndAssetsConversion =", "window.nwInFiatAndAssetsConversion.unitsOf"
        self.assertLess(html.index(calculation), html.index(use))

    def test_the_axes_start_at_zero_only_if_that_is_chosen(self):
        html = render()

        self.assertRegex(content_of(html), r'<label for="nw-in-fiat-and-assets-zero">Start both y-axes at 0</label>')
        self.assertNotIn("checked", content_of(html))
        self.assertNotIn("startAtZero", chart_of(html))

    def test_securities_that_cannot_be_chosen_are_named(self):
        self.assertNotIn("cannot be chosen", content_of(render()))

        content = content_of(render(without_price=("Index A", "B & C")))
        self.assertIn("Securities that cannot be chosen", content)
        self.assertIn("Index A, B &amp; C", content)

    def test_what_is_not_counted_is_named(self):
        self.assertNotIn("Not counted", content_of(render()))

        net_worth = replace(calculate(load_document()).net_worth, not_counted=("Cash USD", "Dollar Fund"))
        self.assertIn("no exchange rate for them: Cash USD, Dollar Fund.", content_of(render(net_worth=net_worth)))

    def test_a_first_transaction_too_long_ago_is_named(self):
        self.assertNotIn("100 years", content_of(render()))
        self.assertIn("The first transaction is from the year 24.", content_of(render(left_out_since=date(24, 3, 1))))


class NothingToShowTest(unittest.TestCase):
    def test_without_transactions(self):
        html = render(replace(load_document(), transactions=()))

        self.assertIn("The file has no transactions", content_of(html))
        self.assertNotIn("<pp-chart>", content_of(html))
        self.assertNotIn("nwInFiatAndAssetsConversion", html)

    def test_without_an_asset_only_the_net_worth_is_drawn(self):
        deposit = booking(TransactionKind.DEPOSIT, "2024-01-01", "5", EURO)
        html = render(replace(load_document(), transactions=(deposit,), securities=(security(),)))

        self.assertIn("No security in the file has a price", content_of(html))
        self.assertNotIn("<select", content_of(html))
        self.assertEqual(len(chart_of(html)["series"]), 1)
        self.assertNotIn("rightAxis", chart_of(html))
        self.assertNotIn("nwInFiatAndAssetsConversion", html)


if __name__ == "__main__":
    unittest.main()
