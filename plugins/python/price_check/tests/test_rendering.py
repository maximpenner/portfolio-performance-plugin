import re
import unittest
from dataclasses import replace
from datetime import date, timedelta

from support import buy, document_with, example_of_the_document, load_document, priced, sell

from parse import Format
from render import Formatter

from calculating import Missing, calculate
from rendering import labels, render_page
from rendering.missing_tab import what_is_missing

FORMATTER = Formatter(load_document().gui.format)


def content_of(html: str) -> str:
    """What the plugin put into the page, without the styles before it and the scripts of the elements after it."""
    return html[html.index("<body>") : html.index("<script>")]


def render(securities, transactions=(), today: str = "2024-12-31") -> str:
    document = document_with(securities, transactions, today)
    return content_of(render_page(calculate(document), document.gui))


def tab_of(html: str, label: str) -> str:
    """The content of one tab."""
    start = html.index('<pp-tab label="%s">' % label)
    return html[start : html.index("</pp-tab>", start)]


def tiles_of(html: str) -> dict:
    found = re.findall(r'<div class="pp-tile-label">(.*?)</div><div class="pp-tile-value">(.*?)</div>', html)
    return {label: re.sub(r"<[^>]+>", "", value) for label, value in found}


def headings_of(table: str) -> list:
    return re.findall(r"<th(?: [^>]*)?>(.*?)</th>", table)


def rows_of(table: str) -> list:
    """The cells of every row of the body of a table, as text."""
    body = table[table.index("<tbody>") : table.index("</tbody>")]
    return [
        [re.sub(r"<[^>]+>", "", cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row)]
        for row in re.findall(r"<tr>(.*?)</tr>", body)
    ]


def missing_of(security, *transactions, today: str = "2024-12-31") -> str:
    coverage = calculate(document_with([security], transactions, today)).securities[0]
    return what_is_missing(coverage, FORMATTER)


class PageTest(unittest.TestCase):
    def test_the_page_has_four_tabs(self):
        html = render([priced("2024-12-30")])

        self.assertEqual(
            re.findall(r'<pp-tab label="([^"]*)">', html),
            ["Overview", "Missing Prices", "Prices per Year", "Long Gaps"],
        )
        self.assertTrue(html.startswith("<body><pp-tabs><pp-tab"))

    def test_a_file_without_securities_says_so(self):
        self.assertEqual(render([]), '<body><p class="pp-muted">The file has no securities.</p>')

    def test_the_page_is_complete(self):
        document = load_document()
        html = render_page(calculate(document), document.gui)

        self.assertTrue(html.startswith('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'))
        self.assertIn("<title>Price Check</title>", html)
        self.assertTrue(html.endswith("</body></html>"))


class OverviewTest(unittest.TestCase):
    def test_the_example_document(self):
        document = load_document()
        tab = tab_of(content_of(render_page(calculate(document), document.gui)), "Overview")

        self.assertEqual(tiles_of(tab), {"Securities": "1", "Prices": "4", "Securities with missing prices": "1"})
        self.assertEqual(
            headings_of(tab),
            [
                "Security",
                "Shares held",
                "Prices",
                "Average per year",
                "First price",
                "Last price",
                "Days since last price",
                "Largest gap (days)",
                "Gap from",
                "Gap to",
                "Long gaps",
            ],
        )
        self.assertEqual(
            rows_of(tab),
            [
                [
                    "Example &lt;AG&gt;",
                    "1.5",
                    "4",
                    # three gaps in the 728 days from the first price to the last
                    "1.5",
                    "01/02/2023",
                    "12/30/2024",
                    "1",
                    "363",
                    "01/02/2024",
                    "12/30/2024",
                    "2",
                ]
            ],
        )
        self.assertIn('<table class="pp-table pp-sortable">', tab)
        for text in labels.OVERVIEW_INTRODUCTION:
            self.assertIn('<p class="pp-muted">%s</p>' % text, tab)

    def test_the_introduction_names_the_days_that_count(self):
        self.assertIn("more than 7 days is a long gap", labels.OVERVIEW_INTRODUCTION[1])
        self.assertIn("The tab Missing Prices lists", labels.OVERVIEW_INTRODUCTION[2])
        self.assertIn("more than 7 days before the first price", labels.MISSING_INTRODUCTION)
        self.assertIn("more than 7 days after the last price", labels.MISSING_INTRODUCTION)

    def test_a_security_without_prices_and_without_shares(self):
        tab = tab_of(render([priced()]), "Overview")

        self.assertEqual(rows_of(tab), [["Example ETF", "", "0", "", "", "", "", "", "", "", "0"]])

    def test_securities_with_missing_prices_stand_out(self):
        tab = tab_of(render([priced()]), "Overview")

        self.assertIn('<div class="pp-tile-value"><span class="pp-negative">1</span></div>', tab)

    def test_a_file_with_nothing_missing_has_a_zero_that_does_not_stand_out(self):
        tab = tab_of(render([priced("2024-12-30", "2024-12-31")]), "Overview")

        self.assertEqual(tiles_of(tab)["Securities with missing prices"], "0")
        self.assertNotIn("pp-negative", tab)
        self.assertNotIn("pp-notice", tab)

    def test_figures_and_days_are_sorted_by_what_they_are(self):
        first = date(2015, 1, 1)
        days = [(first + timedelta(days=index)).isoformat() for index in range(1234)]
        security = priced(*days)
        tab = tab_of(render([security], [buy("2015-01-01", "1234.5", security)], today="2018-05-18"), "Overview")

        self.assertIn('<td class="pp-number" data-sort="1234.5">1,234.5</td>', tab)
        self.assertIn('<td class="pp-number" data-sort="1234">1,234</td>', tab)
        self.assertIn('<td class="pp-number" data-sort="365.25">365.3</td>', tab)
        self.assertIn('<td data-sort="2015-01-01">01/01/2015</td>', tab)
        self.assertIn('<td data-sort="2018-05-18">05/18/2018</td>', tab)
        self.assertEqual(tiles_of(tab)["Prices"], "1,234")

    def test_figures_are_written_as_the_language_of_the_file_writes_them(self):
        document = document_with([priced(*["2024-12-%02d" % number for number in range(1, 31)])])
        german = Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy")
        html = content_of(render_page(calculate(document), replace(document.gui, format=german)))

        self.assertEqual(rows_of(tab_of(html, "Overview"))[0][3:6], ["365,3", "01.12.2024", "30.12.2024"])

    def test_the_sentences_and_the_names_of_the_columns_may_take_several_lines(self):
        document = load_document()
        html = render_page(calculate(document), document.gui)

        self.assertIn('<div class="price-check-overview"><table class="pp-table pp-sortable">', html)
        self.assertIn('<div class="price-check-missing"><table class="pp-table pp-sortable">', html)
        styles = html[: html.index("<body>")]
        self.assertIn(".price-check-missing td:nth-child(2) {\n    white-space: normal;", styles)
        self.assertIn(".price-check-overview th.pp-number {\n    white-space: normal;", styles)
        self.assertEqual(content_of(html).count("price-check-overview"), 1)
        self.assertEqual(content_of(html).count("price-check-missing"), 1)

    def test_the_securities_are_listed_by_name(self):
        tab = tab_of(render([priced(name="Zeta"), priced(name="alpha"), priced(name="Beta")]), "Overview")

        self.assertEqual([row[0] for row in rows_of(tab)], ["alpha", "Beta", "Zeta"])
        self.assertEqual(tiles_of(tab)["Securities"], "3")


class MissingPricesTest(unittest.TestCase):
    def test_only_securities_with_missing_prices_are_listed(self):
        complete = priced("2024-12-30", "2024-12-31", name="Complete")
        tab = tab_of(render([priced(name="Zeta"), complete, priced(name="alpha")]), "Missing Prices")

        self.assertEqual(headings_of(tab), ["Security", "What is missing"])
        self.assertEqual(rows_of(tab), [["alpha", "No prices."], ["Zeta", "No prices."]])
        self.assertIn('<p class="pp-muted">%s</p>' % labels.MISSING_INTRODUCTION, tab)
        self.assertNotIn("pp-notice", tab)

    def test_a_file_with_nothing_missing_says_so(self):
        tab = tab_of(render([priced("2024-12-30", "2024-12-31")]), "Missing Prices")

        self.assertIn('<div class="pp-notice pp-notice-info">No prices are missing', tab)
        self.assertIn('<p class="pp-muted">%s</p>' % labels.MISSING_INTRODUCTION, tab)
        self.assertNotIn("<table", tab)

    def test_the_example_document(self):
        document = load_document()
        tab = tab_of(content_of(render_page(calculate(document), document.gui)), "Missing Prices")

        self.assertEqual(rows_of(tab), [["Example &lt;AG&gt;", "Long gaps while you held shares: 2."]])


class WhatIsMissingTest(unittest.TestCase):
    def test_nothing(self):
        security = priced("2024-12-30")

        self.assertEqual(missing_of(security), "")
        self.assertEqual(missing_of(security, buy("2024-12-30", "1", security)), "")

    def test_no_prices(self):
        security = priced()

        self.assertEqual(missing_of(security), "No prices.")
        self.assertEqual(missing_of(security, buy("2024-01-10", "1", security)), "No prices, although you held shares.")
        sold = [buy("2024-01-10", "1", security), sell("2024-01-11", "1", security)]
        self.assertEqual(missing_of(security, *sold), "No prices, although you held shares.")

    def test_at_the_start(self):
        security = priced("2024-12-30")

        self.assertEqual(
            missing_of(security, buy("2024-01-10", "1", security)),
            "You held shares from 01/10/2024, but the first price is from 12/30/2024.",
        )

    def test_in_between(self):
        security = priced("2024-01-10", "2024-03-10", "2024-06-10", "2024-12-30")

        self.assertEqual(
            missing_of(security, buy("2024-04-10", "1", security)), "Long gaps while you held shares: 2."
        )

    def test_at_the_end(self):
        security = priced("2024-01-10")

        self.assertEqual(
            missing_of(security, buy("2024-01-10", "1", security)),
            "You hold shares, but the last price is from 01/10/2024.",
        )
        self.assertEqual(
            missing_of(security, buy("2024-01-10", "1", security), sell("2024-03-10", "1", security)),
            "You held shares until 03/10/2024, but the last price is from 01/10/2024.",
        )

    def test_every_place_has_its_sentence(self):
        security = priced("2022-03-01", "2023-03-01")
        coverage = calculate(document_with([security], [buy("2021-01-10", "1", security)])).securities[0]

        self.assertEqual(set(coverage.missing), set(Missing) - {Missing.ALL})
        self.assertEqual(
            what_is_missing(coverage, FORMATTER),
            "You held shares from 01/10/2021, but the first price is from 03/01/2022. "
            "Long gaps while you held shares: 1. "
            "You hold shares, but the last price is from 03/01/2023.",
        )


class ExampleOfTheDocumentTest(unittest.TestCase):
    """docs/price-check.md, "An example"."""

    def setUp(self):
        document = example_of_the_document()
        self.html = content_of(render_page(calculate(document), document.gui))

    def test_the_overview(self):
        self.assertEqual(
            rows_of(tab_of(self.html, "Overview")),
            [
                [
                    "Example ETF",
                    "4",
                    "6",
                    "10.7",
                    "01/02/2024",
                    "06/21/2024",
                    "9",
                    "85",
                    "03/28/2024",
                    "06/21/2024",
                    "3",
                ]
            ],
        )

    def test_the_missing_prices(self):
        self.assertEqual(
            rows_of(tab_of(self.html, "Missing Prices")),
            [
                [
                    "Example ETF",
                    "You held shares from 12/20/2023, but the first price is from 01/02/2024. "
                    "Long gaps while you held shares: 2. "
                    "You hold shares, but the last price is from 06/21/2024.",
                ]
            ],
        )

    def test_the_prices_per_year(self):
        tab = tab_of(self.html, "Prices per Year")

        self.assertEqual(headings_of(tab), ["Security", "All years", "Average per year", "2024", "2023"])
        self.assertEqual(rows_of(tab), [["Example ETF", "6", "10.7", "6", "0"]])
        self.assertIn('<span class="pp-negative">0</span>', tab)

    def test_the_long_gaps(self):
        self.assertEqual(
            rows_of(tab_of(self.html, "Long Gaps")),
            [
                ["Example ETF", "03/28/2024", "06/21/2024", "85", "Yes"],
                ["Example ETF", "01/19/2024", "03/28/2024", "69", "No"],
                ["Example ETF", "01/05/2024", "01/19/2024", "14", "Yes"],
            ],
        )


class YearsTest(unittest.TestCase):
    def test_a_column_for_every_year_the_latest_first(self):
        old = priced("2021-03-01", "2021-03-02", "2023-03-01", name="Old")
        new = priced("2024-03-01", name="New")
        tab = tab_of(render([old, new]), "Prices per Year")

        self.assertEqual(
            headings_of(tab), ["Security", "All years", "Average per year", "2024", "2023", "2022", "2021"]
        )
        # the old one has two gaps in 730 days, the new one no gap
        self.assertEqual(rows_of(tab), [["New", "1", "", "1", "", "", ""], ["Old", "3", "1.0", "", "1", "", "2"]])
        self.assertNotIn("pp-negative", tab)
        for text in labels.YEARS_INTRODUCTION:
            self.assertIn('<p class="pp-muted">%s</p>' % text, tab)

    def test_a_year_with_shares_but_without_a_price_stands_out(self):
        security = priced("2021-03-01", "2024-03-01")
        transactions = [buy("2020-06-01", "1", security), sell("2022-06-01", "1", security)]
        tab = tab_of(render([security], transactions), "Prices per Year")

        self.assertEqual(headings_of(tab)[3:], ["2024", "2023", "2022", "2021", "2020"])
        # 2023 has neither a price nor shares, 2022 and 2020 have shares for months
        self.assertEqual(rows_of(tab), [["Example ETF", "2", "0.3", "1", "", "0", "1", "0"]])
        self.assertEqual(tab.count('<td class="pp-number" data-sort="0"><span class="pp-negative">0</span></td>'), 2)

    def test_a_year_with_shares_on_a_few_days_does_not_stand_out(self):
        security = priced("2021-03-01", "2024-03-01")
        transactions = [buy("2020-12-25", "1", security), sell("2021-06-01", "1", security)]
        tab = tab_of(render([security], transactions), "Prices per Year")

        self.assertEqual(headings_of(tab)[3:], ["2024", "2023", "2022", "2021"])
        self.assertNotIn("pp-negative", tab)
        self.assertIn("more than 7 of its days", labels.YEARS_INTRODUCTION[2])

    def test_the_numbers_are_sorted_as_numbers(self):
        days = [(date(2024, 1, 1) + timedelta(days=index)).isoformat() for index in range(366)]
        tab = tab_of(render([priced(*days)]), "Prices per Year")

        self.assertEqual(tab.count('<td class="pp-number" data-sort="366">366</td>'), 2)
        # a price on every day
        self.assertIn('<td class="pp-number" data-sort="365.25">365.3</td>', tab)

    def test_the_introduction_says_what_the_average_is(self):
        self.assertIn("from the first price to the last", labels.YEARS_INTRODUCTION[1])
        self.assertIn("about 250", labels.YEARS_INTRODUCTION[1])

    def test_without_any_price_and_any_shares_there_is_no_table(self):
        tab = tab_of(render([priced()]), "Prices per Year")

        self.assertEqual(tab, '<pp-tab label="Prices per Year"><p class="pp-muted">%s</p>' % labels.NO_YEARS)


class GapsTest(unittest.TestCase):
    def test_the_long_gaps_the_longest_first(self):
        one = priced("2024-03-01", "2024-03-11", "2024-04-11", "2024-04-12", name="One")
        two = priced("2024-01-01", "2024-01-21", name="Two")
        tab = tab_of(render([one, two], [buy("2024-03-05", "1", one), sell("2024-03-06", "1", one)]), "Long Gaps")

        self.assertEqual(headings_of(tab), ["Security", "Price before", "Next price", "Days", "Shares held in the gap"])
        self.assertEqual(
            rows_of(tab),
            [
                ["One", "03/11/2024", "04/11/2024", "31", "No"],
                ["Two", "01/01/2024", "01/21/2024", "20", "No"],
                ["One", "03/01/2024", "03/11/2024", "10", "Yes"],
            ],
        )
        self.assertIn('<td data-sort="2024-03-11">03/11/2024</td>', tab)
        self.assertIn('<td class="pp-number" data-sort="31">31</td>', tab)
        for text in labels.GAPS_INTRODUCTION:
            self.assertIn('<p class="pp-muted">%s</p>' % text, tab)

    def test_the_introduction_names_the_days_and_how_many_gaps_are_listed(self):
        self.assertIn("Every gap of more than 7 days", labels.GAPS_INTRODUCTION[0])
        self.assertIn("more than 10 long gaps is listed with its 10 longest", labels.GAPS_INTRODUCTION[0])

    def test_without_a_long_gap_the_tab_says_so(self):
        tab = tab_of(render([priced("2024-03-01", "2024-03-08")]), "Long Gaps")

        self.assertNotIn("<table", tab)
        self.assertIn(
            '<div class="pp-notice pp-notice-info">No security has a gap of more than 7 days between two prices.</div>',
            tab,
        )


if __name__ == "__main__":
    unittest.main()
