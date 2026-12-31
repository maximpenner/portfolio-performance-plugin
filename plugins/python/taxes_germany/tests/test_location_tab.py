"""The tab "Location": where the bank of each securities account is."""

import unittest
from dataclasses import replace

from example import ETF, P, example
from page_parts import columns_of, lines_of, render, tab_of, table_after, text_of
from support import BUY, SELL, booking, document, load_document


def tab(file) -> str:
    return tab_of(render(file), "Location")


class LocationTest(unittest.TestCase):
    def test_a_choice_for_each_securities_account(self):
        table = table_after(tab(example()), "Choose where the bank of each securities account is")
        lines = lines_of(table)

        self.assertEqual(
            (columns_of(table), [line[0] for line in lines]),
            (["Securities account", "Location"], ["Depot P", "Depot Q"]),
        )
        self.assertEqual(
            lines[1][1],
            '<select class="pp-select" data-tax-location="Q" aria-label="Location: Depot Q">'
            '<option value="germany">in Germany</option><option value="abroad">abroad</option></select>',
        )
        self.assertIn("Every bank counts as one in Germany until you choose \u201cabroad\u201d.", tab(example()))

    def test_also_for_one_that_holds_nothing_any_more(self):
        bookings = [booking(BUY, "2024-03-01", "5", ETF, P), booking(SELL, "2024-04-01", "5", ETF, P)]
        self.assertIn('data-tax-location="P"', tab(document(bookings, "2024-06-01")))

    def test_without_transactions(self):
        shown = tab(replace(load_document(), transactions=()))
        self.assertEqual(text_of(shown), "The file has no transactions with securities.")


if __name__ == "__main__":
    unittest.main()
