"""The example of docs/vorabpauschale.md, from the transactions to the tax on the sale: every figure the document names.

``example.py`` has the transactions.
"""

import json
import unittest
from dataclasses import replace
from datetime import datetime
from decimal import Decimal

from example import MOVE, TAX, example
from support import run

from page_scripts import needs_engine

from calculating import calculate
from rendering.page_data import page_data


def data_of(file):
    return json.loads(json.dumps(page_data(calculate(file), file.file, file.gui)))


def results_of(file, **entered):
    return run(("ppTaxResults", "calculate", (data_of(file), entered)))[0]


def taxed_of_the_sale(results):
    """What bank Q taxed of it."""
    steps = [step for bank in results["banks"] for year in bank["years"] for step in year["steps"]]
    (sale,) = [step for step in steps if step["kind"] == "sale"]
    return sale


def carried(results, *names):
    """Of each tranche: the Vorabpauschale of its shares and the tax that was paid for it, or other figures."""
    return [
        tuple(round(lot[name], 2) for name in names or ("deducted", "paid"))
        for position in results["positions"]
        for lot in position["lots"]
    ]


@needs_engine
class WorkedExampleTest(unittest.TestCase):
    def test_the_first_year(self):
        results = results_of(example(until=TAX, today="2024-02-01"))
        year = results["rows"][0]

        self.assertEqual((year["id"], year["lumpSum"], year["tax"]), ("2023/P/S", 169.58, 31.31))
        self.assertEqual((year["paid"], year["status"]), (31.31, "paid"))
        # ten months for the first tranche, four for the second
        self.assertEqual(carried(results), [(141.31, 26.09), (28.26, 5.22)])

        # with a part of the exemption order
        (year, *_) = results_of(example(until=TAX, today="2024-02-01"), exemptionOrders={"2023/P/S": 50})["rows"]
        self.assertEqual((year["taxable"], year["exempted"], year["tax"]), (118.7, 50, 18.12))

    def test_the_shares_that_are_moved_take_their_part_along(self):
        results = results_of(example(until=MOVE, today="2024-07-01"))
        # 40 and 50 shares stayed, 60 went
        self.assertEqual(carried(results), [(56.53, 10.44), (28.26, 5.22), (84.79, 15.65)])

    def test_the_second_year_belongs_to_both_banks(self):
        rows = {row["id"]: row for row in results_of(example())["rows"]}

        self.assertEqual((rows["2024/P/S"]["lumpSum"], rows["2024/P/S"]["tax"]), (158.7, 29.29))
        self.assertEqual((rows["2024/Q/S"]["lumpSum"], rows["2024/Q/S"]["tax"]), (105.8, 19.53))
        self.assertEqual(rows["2024/Q/S"]["status"], "open")

    def test_the_sale_deducts_what_counts(self):
        def figures(**entered):
            """Its gain, how much less this is than that on the price, what is taxable, and the tax."""
            sale = taxed_of_the_sale(results_of(example(), **entered))
            gain = sale["taxable"] / 0.7
            return [round(figure, 2) for figure in (gain, 4200 - 3000 - gain, sale["taxable"], sale["tax"])]

        self.assertEqual(figures(), [1104.71, 95.29, 773.3, 203.96])
        # the tax office did not tax the one of 2024
        self.assertEqual(figures(countedLumpSums={"2024/Q/S": 0}), [1157.61, 42.39, 810.32, 213.72])

    def test_the_shares_that_are_left_keep_their_part(self):
        results = results_of(example(), countedLumpSums={"2024/Q/S": 0})
        # of the 60 shares that were moved 30 are left
        self.assertEqual(carried(results)[-1], (42.39, 7.83))

    def test_what_is_still_open_of_the_second_year_and_expected_for_the_third(self):
        amount = replace(TAX.amount, amount=Decimal("29.29"))
        taken = replace(TAX, uuid="2025", date_time=datetime(2025, 1, 15), amount=amount, note="Vorabpauschale 2024")
        results = results_of(example(taken))
        # bank P took its 29.29. Nothing is known of the 19.53 of bank Q, which has a half of its shares left
        self.assertEqual(carried(results, "open"), [(0,), (0,), (9.77,)])
        self.assertEqual(carried(results, "expected"), [(17.0,), (21.25,), (12.75,)])

    def test_what_is_taxed_before_only_moves_the_tax(self):
        """Without an exemption order the tax on the Vorabpauschale and on the sale is that on the whole gain.

        But for a cent: a bank rounds each tax it takes.
        """
        (sold,) = data_of(example())["sales"][0]["lots"]
        for entered in ({}, {"2024/Q/S": 0}, {"2023/P/S": 0, "2024/Q/S": 0}, {"2024/Q/S": 300}):
            results = results_of(example(), countedLumpSums=entered)
            years = run(("ppTaxTranches", "carriedBy", (sold, results["rows"])))[0]["years"]
            before = sum(year["lumpSum"] for year in years) * 0.7 * 0.26375
            tax = taxed_of_the_sale(results)["tax"]

            self.assertAlmostEqual(before + tax, 30 * (140 - 100) * 0.7 * 0.26375, delta=0.01)


if __name__ == "__main__":
    unittest.main()
