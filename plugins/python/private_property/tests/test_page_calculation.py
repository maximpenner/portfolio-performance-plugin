"""What the page calculates: ``calculating/budget.js``.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import math
import unittest

from support import PLUGIN, data_of, entries_of, made_of, render

from page_scripts import needs_engine, run_scripts

SCRIPTS = (PLUGIN / "calculating" / "budget.js",)
CALCULATION = "ppPrivateProperty"


def budgets_of(*entries) -> list:
    return run_scripts(SCRIPTS, [[CALCULATION, "budgetOf", [entry]] for entry in entries])


def budget_of(**changes) -> dict:
    return budgets_of(entries_of(**changes))[0]


@needs_engine
class ExampleTest(unittest.TestCase):
    """The example of the document, figure by figure."""

    @classmethod
    def setUpClass(cls):
        cls.budget = budget_of()

    def assert_figures(self, found: dict, expected: dict):
        for name, value in expected.items():
            self.assertAlmostEqual(found[name], value, places=2, msg=name)

    def test_what_is_left_each_month(self):
        self.assert_figures(self.budget["figures"], {"income": 5000, "living": 2800, "running": 500, "payment": 1700})
        self.assertAlmostEqual(self.budget["figures"]["paymentShare"], 0.34)

    def test_the_figures_of_the_steps(self):
        figures = self.budget["figures"]

        self.assertEqual(figures["paymentPerYear"], 20400)
        self.assertAlmostEqual(figures["loanRate"], 0.055)
        self.assertAlmostEqual(figures["costsRate"], 0.10)
        self.assertAlmostEqual(figures["paymentPerYear"] / figures["loanRate"], figures["loan"])
        self.assertAlmostEqual((figures["loan"] + figures["equity"]) / (1 + figures["costsRate"]), figures["price"])

    def test_the_loan_and_the_price(self):
        self.assert_figures(
            self.budget["figures"],
            {
                "loan": 370909.09,
                "equity": 100000,
                "budget": 470909.09,
                "price": 428099.17,
                "purchaseCosts": 42809.92,
                "transferTax": 21404.96,
                "notary": 8561.98,
                "agent": 12842.98,
            },
        )
        self.assertAlmostEqual(self.budget["figures"]["equityShare"], 0.2336, places=4)
        self.assertAlmostEqual(self.budget["figures"]["loanShare"], 0.8664, places=4)

    def test_the_loan_over_the_years(self):
        figures = self.budget["figures"]

        self.assert_figures(
            figures,
            {
                "firstInterest": 1081.82,
                "firstRepayment": 618.18,
                "remainingDebt": 224841.36,
                "interestWhileFixed": 159932.27,
                "interestOfAllYears": 262545.17,
            },
        )
        self.assertAlmostEqual(figures["paidBackAfter"], 31 + 1 / 12)
        self.assertAlmostEqual(figures["remainingShare"], 224841.36 / 370909.09, places=6)
        self.assertEqual(len(self.budget["tables"]["years"]), 32)
        self.assertEqual(self.budget["notices"], [])

    def test_the_remaining_debt_is_that_of_the_formula(self):
        growth = (1 + 0.035 / 12) ** 180
        expected = 370909.0909 * growth - 1700 * (growth - 1) / (0.035 / 12)

        self.assertAlmostEqual(self.budget["figures"]["remainingDebt"], expected, places=2)

    def test_the_time_until_the_loan_is_paid_back_is_that_of_the_formula(self):
        budget = budget_of(laterRate=3.5)

        months = math.log(1 + 3.5 / 2) / math.log(1 + 0.035 / 12)
        self.assertAlmostEqual(months, 347.34, places=2)
        self.assertEqual(budget["figures"]["paidBackAfter"], math.ceil(months) / 12)


@needs_engine
class FormulasTest(unittest.TestCase):
    def test_the_loan_that_a_payment_pays(self):
        loan, nothing = run_scripts(
            SCRIPTS, [[CALCULATION, "loanFor", [916.67, 3.5, 2]], [CALCULATION, "loanFor", [0, 3.5, 2]]]
        )

        self.assertAlmostEqual(loan, 200000, delta=1)
        self.assertEqual(nothing, 0)

    def test_the_price_that_a_loan_and_the_equity_pay(self):
        price, without = run_scripts(
            SCRIPTS, [[CALCULATION, "priceFor", [300000, 30000, 10]], [CALCULATION, "priceFor", [300000, 0, 0]]]
        )

        self.assertAlmostEqual(price, 300000)
        self.assertEqual(without, 300000)

    def test_the_price_and_its_costs_are_what_can_be_paid(self):
        for changes in ({}, {"transferTax": 6.5, "agent": 0.0}, {"equity": 0.0}, {"rate": 0.5, "repayment": 0.5}):
            figures = budget_of(**changes)["figures"]
            with self.subTest(changes=changes):
                self.assertAlmostEqual(figures["price"] + figures["purchaseCosts"], figures["budget"], places=6)
                self.assertAlmostEqual(
                    figures["transferTax"] + figures["notary"] + figures["agent"], figures["purchaseCosts"], places=6
                )
                self.assertAlmostEqual(figures["firstInterest"] + figures["firstRepayment"], figures["payment"])

    def test_the_first_repayment_is_the_share_entered(self):
        figures = budget_of(rate=4.0, repayment=3.0)["figures"]

        self.assertAlmostEqual(figures["firstRepayment"] * 12, figures["loan"] * 0.03)
        self.assertAlmostEqual(figures["firstInterest"] * 12, figures["loan"] * 0.04)


@needs_engine
class YearsTest(unittest.TestCase):
    CASES = (
        {},
        {"laterRate": 0.0},
        {"laterRate": 12.0},
        {"years": 40.0},
        {"rate": 0.0, "repayment": 5.0},
        {"repayment": 0.0},
        {"living": 6000.0},
    )

    @classmethod
    def setUpClass(cls):
        cls.budgets = budgets_of(*[entries_of(**case) for case in cls.CASES])

    def test_the_figures_of_a_year_fit_each_other(self):
        for case, budget in zip(self.CASES, self.budgets):
            rows = budget["tables"]["years"]
            entries = entries_of(**case)
            for at, row in enumerate(rows):
                with self.subTest(case=case, year=row["year"]):
                    self.assertEqual(row["year"], at + 1)
                    rate = entries["rate"] if row["year"] <= entries["years"] else entries["laterRate"]
                    self.assertAlmostEqual(row["rate"], rate / 100)
                    self.assertAlmostEqual(row["remaining"], row["debt"] - row["repayment"], places=6)
                    if at:
                        self.assertEqual(row["debt"], rows[at - 1]["remaining"])
                    self.assertLessEqual(row["months"], 12)

    def test_the_sums_are_those_of_the_years(self):
        for case, budget in zip(self.CASES, self.budgets):
            rows = budget["tables"]["years"]
            with self.subTest(case=case):
                for name, total in budget["sums"].items():
                    self.assertAlmostEqual(total, sum(row[name] for row in rows), places=6)
                fixed = rows[: int(entries_of(**case)["years"])]
                self.assertAlmostEqual(
                    budget["figures"]["interestWhileFixed"], sum(row["interest"] for row in fixed), places=6
                )

    def test_a_loan_that_is_paid_back_has_no_debt_left(self):
        for case, budget in zip(self.CASES, self.budgets):
            figures = budget["figures"]
            rows = budget["tables"]["years"]
            with self.subTest(case=case):
                if figures["paidBackAfter"] is not None:
                    self.assertEqual(rows[-1]["remaining"], 0)
                    self.assertAlmostEqual(budget["sums"]["repayment"], figures["loan"], places=6)
                    self.assertAlmostEqual(figures["paidBackAfter"] * 12, sum(row["months"] for row in rows))
                    self.assertEqual(figures["interestOfAllYears"], budget["sums"]["interest"])

    def test_the_chart_of_the_loan_has_the_end_of_each_year(self):
        for case, budget in zip(self.CASES, self.budgets):
            rows = budget["tables"]["years"]
            chart = budget["charts"]["loan"]
            with self.subTest(case=case):
                self.assertEqual(chart["categories"], list(range(len(rows) + 1)))
                self.assertEqual(chart["series"][0], [budget["figures"]["loan"]] + [row["remaining"] for row in rows])
                self.assertEqual(chart["series"][1][0], 0)
                self.assertAlmostEqual(chart["series"][1][-1], budget["sums"]["interest"], places=6)

    def test_a_loan_that_grows_ends_after_the_first_such_year(self):
        budget = self.budgets[2]

        rows = budget["tables"]["years"]
        self.assertEqual(len(rows), 16)
        self.assertLess(rows[-1]["repayment"], 0)
        self.assertGreater(rows[-1]["remaining"], rows[-1]["debt"])
        self.assertIsNone(budget["figures"]["paidBackAfter"])
        self.assertIsNone(budget["figures"]["interestOfAllYears"])
        self.assertEqual(budget["notices"], ["not-paid-back"])

    def test_a_loan_without_repayment_stays(self):
        budget = self.budgets[5]

        self.assertAlmostEqual(budget["figures"]["remainingDebt"], budget["figures"]["loan"], places=4)
        self.assertAlmostEqual(budget["figures"]["firstRepayment"], 0)

    def test_no_loan_without_money_for_it(self):
        budget = self.budgets[6]

        self.assertEqual(budget["figures"]["payment"], 0)
        self.assertEqual(budget["figures"]["loan"], 0)
        self.assertAlmostEqual(budget["figures"]["price"], 100000 / 1.1)
        self.assertEqual(budget["tables"]["years"], [])
        self.assertIsNone(budget["figures"]["paidBackAfter"])
        self.assertIsNone(budget["figures"]["remainingShare"])
        self.assertEqual(budget["notices"], ["nothing-left"])


@needs_engine
class ChartsTest(unittest.TestCase):
    def test_the_month_is_split_into_its_parts(self):
        budget = budget_of()

        (parts,) = budget["charts"]["month"]["series"]
        self.assertIsNone(budget["charts"]["month"]["categories"])
        self.assertAlmostEqual(parts[0], 2800)
        self.assertAlmostEqual(parts[1], 500)
        self.assertAlmostEqual(parts[2], 1081.82, places=2)
        self.assertAlmostEqual(sum(parts), 5000)

    def test_the_money_that_comes_is_the_money_that_goes(self):
        budget = budget_of()

        series = budget["charts"]["purchase"]["series"]
        self.assertEqual(len(series), 6)
        self.assertAlmostEqual(sum(bar[0] for bar in series), sum(bar[1] for bar in series), places=6)
        self.assertEqual([series[0][0], series[1][0]], [100000, budget["figures"]["loan"]])
        self.assertEqual(series[2][1], budget["figures"]["price"])

    def test_the_price_for_each_borrowing_rate(self):
        budget = budget_of()

        chart = budget["charts"]["rates"]
        self.assertEqual(chart["categories"][:3], [0.5, 0.75, 1])
        self.assertEqual(chart["categories"][-1], 8)
        at = chart["categories"].index(3.5)
        self.assertAlmostEqual(chart["series"][0][at], budget["figures"]["price"], places=6)
        self.assertEqual(chart["series"][1], [budget["figures"]["price"]] * len(chart["categories"]))
        # the higher the rate, the lower the price
        self.assertEqual(chart["series"][0], sorted(chart["series"][0], reverse=True))
        self.assertAlmostEqual(chart["series"][0][-1], (1700 * 12 / 0.10 + 100000) / 1.1, places=6)

    def test_a_high_rate_entered_is_still_in_the_chart(self):
        self.assertEqual(budget_of(rate=11.5)["charts"]["rates"]["categories"][-1], 13)


@needs_engine
class NoticesTest(unittest.TestCase):
    def test_each_notice_has_its_reason(self):
        large, limit, small, both = budgets_of(
            entries_of(living=2000.0),
            entries_of(living=2750.0),
            entries_of(equity=20000.0),
            entries_of(living=0.0, running=0.0, equity=0.0),
        )

        self.assertEqual(large["notices"], ["large-share"])
        # 35 percent of the income is not above the limit
        self.assertAlmostEqual(limit["figures"]["paymentShare"], 0.35)
        self.assertEqual(limit["notices"], [])
        self.assertEqual(small["notices"], ["equity-below-costs"])
        self.assertEqual(both["notices"], ["large-share", "equity-below-costs"])

    def test_nothing_is_calculated_without_a_loan_that_costs_or_a_price(self):
        free, no_years, nothing, fine = budgets_of(
            entries_of(rate=0.0, repayment=0.0),
            entries_of(years=0.0),
            entries_of(income=0.0, equity=0.0),
            entries_of(income=0.0),
        )

        self.assertIsNone(free)
        self.assertIsNone(no_years)
        self.assertIsNone(nothing)
        self.assertIsNone(fine["figures"]["paymentShare"])
        self.assertEqual(fine["notices"], ["nothing-left"])


@needs_engine
class PageTest(unittest.TestCase):
    """The page asks for nothing that the calculation does not give."""

    @classmethod
    def setUpClass(cls):
        cls.html = render()
        cls.budget = budget_of()

    def test_every_cell_of_the_page_has_its_figure(self):
        cells = made_of(self.html)["cells"]

        self.assertGreater(len(cells), 20)
        for row, name in cells:
            self.assertIn(name, self.budget[row], row)
            self.assertIn(name, data_of(self.html)["cells"])

    def test_every_column_of_the_table_has_its_figure(self):
        columns = data_of(self.html)["tables"]["years"]

        self.assertEqual(len(columns), len(made_of(self.html)["tables"][0][1]))
        for column in columns:
            self.assertIn(column["name"], self.budget["tables"]["years"][0])

    def test_every_chart_has_its_series(self):
        charts = made_of(self.html)["charts"]

        self.assertEqual({name for name, _ in charts}, set(self.budget["charts"]))
        for name, made in charts:
            self.assertEqual(made.count('"label"'), len(self.budget["charts"][name]["series"]), name)

    def test_every_notice_of_the_calculation_has_its_place(self):
        self.assertEqual(
            made_of(self.html)["notices"],
            ["not-kept", "no-result", "nothing-left", "large-share", "equity-below-costs", "not-paid-back"],
        )


if __name__ == "__main__":
    unittest.main()
