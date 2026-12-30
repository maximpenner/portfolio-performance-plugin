"""The tab "Checks": whether the tranches add up. What needs attention is listed by its script."""

import re
import unittest
from dataclasses import replace

from example import example
from page_parts import columns_of, lines_of, render, tab_of, table_after, text_lines_of
from support import load_document

from parse import StatedPosition


def tab(file) -> str:
    return tab_of(render(file), "Checks")


class StepsTest(unittest.TestCase):
    def setUp(self):
        self.table = table_after(tab(example()), "After each transaction")

    def test_the_last_transaction_is_on_top_and_keeps_its_number(self):
        self.assertEqual(
            columns_of(self.table),
            ["No.", "Date", "Transaction", "Security", "Securities account", "Shares", "Booked", "In tranches"]
            + ["Check"],
        )
        lines = text_lines_of(self.table)
        self.assertEqual(
            [line[:3] for line in lines],
            [
                ["4", "05/20/2025", "Sell"],
                ["3", "06/10/2024", "Transfer (outbound)"],
                ["", "", "Transfer (inbound)"],
                ["2", "09/12/2023", "Buy"],
                ["1", "03/10/2023", "Buy"],
            ],
        )

    def test_what_each_securities_account_holds_afterwards(self):
        self.assertEqual(
            [line[4:] for line in text_lines_of(self.table)],
            [
                ["Depot Q", "\u221230", "30", "30", "OK"],
                ["Depot P", "\u221260", "90", "90", "OK"],
                ["Depot Q", "+60", "60", "60", "OK"],
                ["Depot P", "+50", "150", "150", "OK"],
                ["Depot P", "+100", "100", "100", "OK"],
            ],
        )

    def test_a_file_without_transactions(self):
        shown = tab(replace(load_document(), transactions=(), statement_of_assets=None))
        self.assertIn("The file has no transactions with securities.", shown)


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.document = load_document()

    def with_stated(self, *shares):
        statement = self.document.statement_of_assets
        (position,) = statement.positions
        positions = tuple(StatedPosition(position.portfolio, position.security, count) for count in shares)
        return tab(replace(self.document, statement_of_assets=replace(statement, positions=positions)))

    def test_the_result_against_portfolio_performance(self):
        shown = tab(self.document)
        table = table_after(shown, "Result against Portfolio Performance")

        self.assertIn("both on 12/31/2024.", shown)
        self.assertEqual(
            columns_of(table),
            ["Securities account", "Security", "In tranches", "Portfolio Performance", "Check"],
        )
        self.assertEqual(text_lines_of(table), [["Depot", "Example &lt;AG&gt;", "1.5", "1.5", "OK"]])

    def test_a_difference(self):
        shown = self.with_stated(2)
        (line,) = lines_of(table_after(shown, "Result against Portfolio Performance"))

        self.assertEqual(line[2:], ["1.5", "2", '<span class="pp-negative">Differs</span>'])
        self.assertEqual(shown.count(">Differs<"), 1)

    def test_a_security_portfolio_performance_does_not_count(self):
        (line,) = text_lines_of(table_after(self.with_stated(), "Result against Portfolio Performance"))
        self.assertEqual(line[2:], ["1.5", "0", "Differs"])

    def test_nothing_to_compare_with(self):
        shown = tab(replace(self.document, statement_of_assets=None))
        self.assertIn("Portfolio Performance handed over no figures of its own to compare with.", shown)

        nothing = replace(self.document.statement_of_assets, positions=())
        shown = tab(replace(self.document, transactions=(), statement_of_assets=nothing))
        self.assertIn("Neither side holds any shares.", shown)


class FindingsTest(unittest.TestCase):
    def test_the_script_writes_the_lines(self):
        shown = tab(example())

        table = table_after(shown, '<div data-tax-part="findings" hidden>')
        self.assertEqual((columns_of(table), lines_of(table)), (["Finding", "About", "More"], []))
        self.assertIn(">Nothing was found.<", shown)
        self.assertEqual(
            re.findall(r'data-tax-part="forget" hidden>([^<]*)<', shown), ["Remove entries that belong to nothing"]
        )


if __name__ == "__main__":
    unittest.main()
