import json
import re
import unittest
from dataclasses import replace

from support import PLUGIN, document, load_document

from parse import Format

from calculating import Group, calculate
from rendering import labels, render_page

GERMAN = Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy")
SCRIPT = (PLUGIN / "rendering" / "page.js").read_text(encoding="utf-8")


def render(number_format=None, source=None, **changes) -> str:
    """:param changes: of the results"""
    opened = source or load_document()
    gui = opened.gui if number_format is None else replace(opened.gui, format=number_format)
    return render_page(replace(calculate(opened), **changes), gui)


def content_of(html: str) -> str:
    """Only the content, without its data and without the scripts after it."""
    body = re.sub(r'<script type="application/json".*?</script>', "", html[html.index("<body>") :])
    return body[: body.index("<script>")] if "<script>" in body else body


def data_of(html: str) -> dict:
    found = re.search(r'<script type="application/json" id="transaction-statistics-data">(.*?)</script>', html)
    return json.loads(found.group(1))


class PageTest(unittest.TestCase):
    def test_the_time_filter_comes_first_and_starts_with_everything(self):
        self.assertTrue(
            content_of(render()).startswith('<body><pp-period from="2023-01-02" to="2024-08-01"></pp-period>')
        )

    @staticmethod
    def views_of(html):
        return re.search(r'id="statistics-view"[^>]*>(.*?)</select>', content_of(html)).group(1)

    def test_withdrawals_are_shown_at_first_if_there_are_any(self):
        flow = calculate(load_document()).flows[0]
        taxes, withdrawal = replace(flow, group=Group.TAXES), replace(flow, group=Group.WITHDRAWALS)

        views = self.views_of(render(flows=(taxes, withdrawal)))
        self.assertEqual(re.findall(r">([^<]+)</option>", views), [view[0] for view in labels.VIEWS])
        self.assertIn("selected>Withdrawals<", views)
        self.assertIn("selected>Taxes<", self.views_of(render(flows=(taxes,))))

    def test_every_group_can_be_shown(self):
        self.assertEqual({group for view in labels.VIEWS for group in view[1]}, set(Group))

    def test_the_accounts_to_choose_from(self):
        accounts = re.search(r'id="statistics-account"[^>]*>(.*?)</select>', content_of(render())).group(1)

        names = [(str(place), name) for place, name in enumerate(data_of(render())["accounts"])]
        self.assertEqual(
            re.findall(r'<option value="(\d*)">([^<]+)<', accounts), [("", labels.ALL_ACCOUNTS), *names]
        )

    def test_the_script_gets_each_booking(self):
        data = data_of(render(GERMAN))

        first = data["bookings"][0]
        self.assertEqual((first["at"], first["day"], first["group"]), ("2023-01-02T00:00", "02.01.2023", "deposits"))
        self.assertEqual((first["amount"], first["type"], first["security"]), (1000.0, "Deposit", ""))
        self.assertEqual(data["accounts"][first["account"]], "Cash EUR")
        self.assertTrue(first["code"].startswith("ppta-"))
        self.assertIn("2024-02-01T09:30", [entry["at"] for entry in data["bookings"]])
        self.assertEqual(data["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_a_short_file_starts_with_months_and_a_long_one_with_years(self):
        self.assertIn('<option value="month" selected>', content_of(render()))

        flows = calculate(load_document()).flows
        early = replace(flows[0].transaction, date_time=flows[0].transaction.date_time.replace(year=2020))
        html = content_of(render(flows=(replace(flows[0], transaction=early), *flows[1:])))
        self.assertIn('<option value="year" selected>', html)

    def test_the_script_finds_its_elements(self):
        content = content_of(render())
        listed = re.search(r"\['time'.*?\]", SCRIPT).group(0)
        used = set(re.findall(r"part\('(\w+)'\)", SCRIPT)) | set(re.findall(r"'(\w+)'", listed))
        used |= {"total", "median", "average", "largest"}

        self.assertEqual(used, set(re.findall(r'data-statistics="(\w+)"', content)))
        for id_ in re.findall(r"getElementById\('(statistics-\w+)'\)", SCRIPT):
            self.assertEqual(content.count('id="%s"' % id_), 1, id_)

    def test_the_script_finds_every_text(self):
        texts = data_of(render())["texts"]
        used = set(re.findall(r"\btexts\.(\w+)", SCRIPT)) | {"month", "quarter"}

        self.assertEqual(used, set(texts))
        self.assertEqual((len(texts["months"]), len(texts["weekdays"])), (12, 7))
        self.assertEqual(set(texts["measures"]), {value for value, _ in labels.MEASURES})

    def test_the_columns_of_the_calendar(self):
        table = re.search(r'data-statistics="calendar".*?</table>', content_of(render())).group(0)

        self.assertEqual(
            re.findall(r"<th[^>]*>([^<]+)</th>", table), [labels.YEAR, *labels.MONTHS, labels.TOTAL]
        )

    def test_the_calculation_comes_before_the_script_that_uses_it(self):
        html = render()

        self.assertLess(html.index("window.transactionStatistics = "), html.index("= window.transactionStatistics;"))

    def test_notices_only_if_there_is_something_to_say(self):
        self.assertNotIn(labels.NOT_COUNTED[:20], content_of(render()))
        self.assertIn(labels.NOT_COUNTED % "GBP, USD", content_of(render(not_counted=("GBP", "USD"))))

    def test_a_file_without_money(self):
        html = render(source=document())

        self.assertIn(labels.NO_TRANSACTIONS, html)
        self.assertNotIn("transaction-statistics-data", html)
        self.assertNotIn("<script>(", html)
        self.assertNotIn("<pp-period", html)


if __name__ == "__main__":
    unittest.main()
