"""What the page calculates: ``calculating/budget.js``.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import unittest

from support import PLUGIN, data_of, entries_of, made_of, render

from page_scripts import needs_engine, run_scripts

SCRIPTS = (PLUGIN / "calculating" / "budget.js",)
CALCULATION = "ppPrivateProperty"


def budgets_of(*entries) -> list:
    return run_scripts(SCRIPTS, [[CALCULATION, "budgetOf", [entry]] for entry in entries])


def budget_of(**changes) -> dict:
    return budgets_of(entries_of(**changes))[0]


def month_by_month(loan: float, payment: float, entries: dict) -> list:
    """The loan followed payment by payment, as a bank does: for each year the debt at its start, the interest and
    the repayment in it, and the debt at its end."""
    debt = loan
    years = []
    for year in range(1, int(entries["debtFree"]) + 1):
        rate = entries["rate"] if year <= entries["years"] else entries["laterRate"]
        start = debt
        interest = 0.0
        for _ in range(12):
            of_month = debt * rate / 100 / 12
            interest += of_month
            debt -= payment - of_month
        years.append((start, interest, start - debt, debt))
    return years


def loan_for(payment: float, entries: dict) -> float:
    """The loan that a payment pays back in time, found by trying: the one with no debt left after the last year."""
    low, high = 0.0, payment * 12 * entries["debtFree"]
    for _ in range(200):
        middle = (low + high) / 2
        if month_by_month(middle, payment, entries)[-1][3] > 0:
            high = middle
        else:
            low = middle
    return low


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
        self.assert_figures(
            self.budget["figures"],
            {"income": 5000, "living": 2800, "running": 500, "left": 1700, "payment": 1700, "notSpent": 0},
        )
        self.assertAlmostEqual(self.budget["figures"]["paymentShare"], 0.34)

    def test_all_payments_are_the_loan_and_its_interest(self):
        figures = self.budget["figures"]

        self.assertEqual(figures["debtFree"], 30)
        self.assertAlmostEqual(1700 * 12 * 30 - figures["interestOfAllYears"], figures["loan"], places=6)
        self.assertAlmostEqual((figures["loan"] + figures["equity"]) / 1.10, figures["price"])

    def test_the_loan_and_the_price(self):
        self.assert_figures(
            self.budget["figures"],
            {
                "loan": 365067.49,
                "equity": 100000,
                "budget": 465067.49,
                "price": 422788.62,
                "purchaseCosts": 42278.86,
                "transferTax": 21139.43,
                "notary": 8455.77,
                "agent": 12683.66,
            },
        )
        self.assertAlmostEqual(self.budget["figures"]["equityShare"], 0.2365, places=4)
        self.assertAlmostEqual(self.budget["figures"]["loanShare"], 0.8635, places=4)

    def test_the_loan_over_the_years(self):
        figures = self.budget["figures"]

        self.assert_figures(
            figures,
            {
                "firstInterest": 1064.78,
                "firstRepayment": 635.22,
                "remainingDebt": 214973.91,
                "interestWhileFixed": 155906.43,
                "interestOfAllYears": 246932.51,
            },
        )
        self.assertAlmostEqual(figures["repaymentRate"], 635.22 * 12 / 365067.49, places=6)
        self.assertAlmostEqual(figures["remainingShare"], 214973.91 / 365067.49, places=6)
        self.assertEqual(len(self.budget["tables"]["years"]), 30)
        self.assertEqual(self.budget["notices"], ["limit-budget"])

    def test_the_highest_price_by_each_rule(self):
        self.assert_figures(
            self.budget["figures"],
            {"budgetPrice": 422788.62, "incomePrice": 432549.79, "equityPrice": 1000000},
        )

    def test_the_loan_is_the_one_found_by_trying(self):
        self.assertAlmostEqual(self.budget["figures"]["loan"], loan_for(1700, entries_of()), places=4)


@needs_engine
class FormulasTest(unittest.TestCase):
    def debts_of(self, *loans_and_payments) -> list:
        return run_scripts(SCRIPTS, [[CALCULATION, "debtOf", list(entry)] for entry in loans_and_payments])

    def test_without_interest_the_loan_is_all_payments(self):
        loan = {"payment": 1000, "years": 10, "fixedYears": 5, "rate": 0, "laterRate": 0}
        at_start, halfway, at_end = self.debts_of((loan, 0), (loan, 60), (loan, 120))

        self.assertEqual((at_start, halfway, at_end), (120000, 60000, 0))

    def test_with_one_rate_the_loan_is_that_of_the_formula(self):
        loan = {"payment": 1000, "years": 20, "fixedYears": 20, "rate": 4, "laterRate": 9}
        at_start, longer = self.debts_of((loan, 0), (dict(loan, fixedYears=40), 0))

        monthly = 0.04 / 12
        self.assertAlmostEqual(at_start, 1000 * (1 - (1 + monthly) ** -240) / monthly, places=6)
        # a fixed interest period that is longer than the loan changes nothing
        self.assertEqual(longer, at_start)

    def test_a_higher_rate_afterwards_makes_the_loan_smaller(self):
        loan = {"payment": 1000, "years": 20, "fixedYears": 10, "rate": 3, "laterRate": 3}
        same, higher = self.debts_of((loan, 0), (dict(loan, laterRate=6), 0))

        self.assertLess(higher, same)

    def test_the_price_that_a_loan_and_the_equity_pay(self):
        price, without = run_scripts(
            SCRIPTS, [[CALCULATION, "priceFor", [300000, 30000, 10]], [CALCULATION, "priceFor", [300000, 0, 0]]]
        )

        self.assertAlmostEqual(price, 300000)
        self.assertEqual(without, 300000)

    def test_the_price_and_its_costs_are_what_can_be_paid(self):
        for changes in ({}, {"transferTax": 6.5, "agent": 0.0}, {"equity": 20000.0}, {"rate": 0.5, "debtFree": 20.0}):
            figures = budget_of(**changes)["figures"]
            with self.subTest(changes=changes):
                self.assertAlmostEqual(figures["price"] + figures["purchaseCosts"], figures["budget"], places=6)
                self.assertAlmostEqual(
                    figures["transferTax"] + figures["notary"] + figures["agent"], figures["purchaseCosts"], places=6
                )
                self.assertAlmostEqual(figures["firstInterest"] + figures["firstRepayment"], figures["payment"])
                self.assertAlmostEqual(figures["repaymentRate"] * figures["loan"] / 12, figures["firstRepayment"])


@needs_engine
class YearsTest(unittest.TestCase):
    CASES = (
        {},
        {"laterRate": 0.0},
        {"laterRate": 12.0},
        {"years": 40.0},
        {"rate": 0.0},
        {"debtFree": 10.0},
        {"debtFree": 1.0, "rate": 7.0},
        {"living": 2000.0},
        {"equity": 20000.0},
    )

    @classmethod
    def setUpClass(cls):
        cls.budgets = budgets_of(*[entries_of(**case) for case in cls.CASES])

    def test_the_years_are_those_of_a_loan_followed_month_by_month(self):
        for case, budget in zip(self.CASES, self.budgets):
            entries = entries_of(**case)
            figures = budget["figures"]
            rows = budget["tables"]["years"]
            expected = month_by_month(figures["loan"], figures["payment"], entries)

            self.assertEqual(len(rows), entries["debtFree"])
            for row, (debt, interest, repayment, remaining) in zip(rows, expected):
                with self.subTest(case=case, year=row["year"]):
                    self.assertAlmostEqual(row["debt"], debt, places=4)
                    self.assertAlmostEqual(row["interest"], interest, places=4)
                    self.assertAlmostEqual(row["repayment"], repayment, places=4)
                    self.assertAlmostEqual(row["remaining"], remaining, places=4)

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
                    self.assertAlmostEqual(row["interest"] + row["repayment"], budget["figures"]["payment"] * 12)
                    if at:
                        self.assertEqual(row["debt"], rows[at - 1]["remaining"])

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
                self.assertEqual(budget["figures"]["interestOfAllYears"], budget["sums"]["interest"])

    def test_the_loan_is_paid_back_with_the_last_payment(self):
        for case, budget in zip(self.CASES, self.budgets):
            rows = budget["tables"]["years"]
            with self.subTest(case=case):
                self.assertEqual(rows[0]["debt"], budget["figures"]["loan"])
                self.assertEqual(rows[-1]["remaining"], 0)
                self.assertGreater(rows[-1]["debt"], 0)
                self.assertAlmostEqual(budget["sums"]["repayment"], budget["figures"]["loan"], places=6)

    def test_a_loan_that_ends_with_the_fixed_interest_has_no_debt_left_then(self):
        shorter, same = budgets_of(entries_of(debtFree=10.0), entries_of(debtFree=15.0))

        for budget in (shorter, same):
            self.assertEqual(budget["figures"]["remainingDebt"], 0)
            self.assertEqual(budget["figures"]["remainingShare"], 0)
            self.assertEqual(budget["figures"]["interestWhileFixed"], budget["figures"]["interestOfAllYears"])

    def test_the_chart_of_the_loan_has_the_end_of_each_year(self):
        for case, budget in zip(self.CASES, self.budgets):
            rows = budget["tables"]["years"]
            chart = budget["charts"]["loan"]
            with self.subTest(case=case):
                self.assertEqual(chart["categories"], list(range(len(rows) + 1)))
                self.assertEqual(chart["series"][0], [budget["figures"]["loan"]] + [row["remaining"] for row in rows])
                self.assertEqual(chart["series"][1][0], 0)
                self.assertAlmostEqual(chart["series"][1][-1], budget["sums"]["interest"], places=6)

    def test_the_chart_of_the_payments_splits_the_payment_of_each_year(self):
        for case, budget in zip(self.CASES, self.budgets):
            rows = budget["tables"]["years"]
            chart = budget["charts"]["payments"]
            repayment, interest = chart["series"]
            with self.subTest(case=case):
                self.assertEqual(chart["categories"], list(range(1, len(rows) + 1)))
                self.assertEqual(repayment, [row["repayment"] / 12 for row in rows])
                self.assertEqual(interest, [row["interest"] / 12 for row in rows])
                for parts in zip(repayment, interest):
                    self.assertAlmostEqual(sum(parts), budget["figures"]["payment"])

    def test_the_repayment_grows_while_the_rate_stays(self):
        repayment, interest = self.budgets[3]["charts"]["payments"]["series"]

        self.assertEqual(repayment, sorted(repayment))
        self.assertEqual(interest, sorted(interest, reverse=True))
        # when the rate goes up, more of the payment is interest again
        repayment, interest = self.budgets[0]["charts"]["payments"]["series"]
        self.assertGreater(interest[15], interest[14])

    def test_no_loan_without_money_for_it(self):
        budget = budget_of(living=6000.0)

        self.assertEqual(budget["figures"]["payment"], 0)
        self.assertEqual(budget["figures"]["loan"], 0)
        self.assertAlmostEqual(budget["figures"]["price"], 100000 / 1.1)
        self.assertEqual(budget["tables"]["years"], [])
        self.assertEqual(budget["charts"]["payments"], {"categories": [], "series": [[], []]})
        self.assertIsNone(budget["figures"]["repaymentRate"])
        self.assertIsNone(budget["figures"]["remainingShare"])
        self.assertEqual(budget["notices"], ["nothing-left"])


@needs_engine
class ChartsTest(unittest.TestCase):
    def test_the_money_that_comes_is_the_money_that_goes(self):
        budget = budget_of()

        series = budget["charts"]["purchase"]["series"]
        self.assertIsNone(budget["charts"]["purchase"]["categories"])
        self.assertEqual(len(series), 6)
        self.assertAlmostEqual(sum(bar[0] for bar in series), sum(bar[1] for bar in series), places=6)
        self.assertEqual([series[0][0], series[1][0]], [100000, budget["figures"]["loan"]])
        self.assertEqual(series[2][1], budget["figures"]["price"])


@needs_engine
class RulesTest(unittest.TestCase):
    """The three rules of thumb: the lowest price counts."""

    def test_the_rule_with_the_lowest_price_counts(self):
        cases = (
            ("budget", {}),
            ("income", {"living": 2000.0}),
            ("equity", {"equity": 20000.0}),
            # what is left is just 35 percent of the income
            ("budget", {"living": 2750.0}),
        )
        for (rule, changes), budget in zip(cases, budgets_of(*(entries_of(**changes) for _, changes in cases))):
            figures = budget["figures"]
            with self.subTest(changes=changes):
                self.assertEqual(budget["notices"], ["limit-" + rule])
                self.assertEqual(figures["price"], figures[rule + "Price"])
                self.assertEqual(
                    figures["price"], min(figures[name] for name in ("budgetPrice", "incomePrice", "equityPrice"))
                )
                # whatever the rule, the three belong together
                self.assertAlmostEqual(figures["loan"], loan_for(figures["payment"], entries_of(**changes)), places=4)
                self.assertAlmostEqual((figures["loan"] + figures["equity"]) / 1.1, figures["price"])
                self.assertAlmostEqual(figures["payment"] + figures["notSpent"], figures["left"])

    def test_the_payment_takes_at_most_35_percent_of_the_income(self):
        figures = budget_of(living=1000.0)["figures"]

        self.assertAlmostEqual(figures["payment"], 1750)
        self.assertAlmostEqual(figures["paymentShare"], 0.35)
        self.assertAlmostEqual(figures["notSpent"], 1750)

    def test_the_equity_pays_at_least_the_purchase_costs(self):
        figures = budget_of(equity=20000.0)["figures"]

        self.assertAlmostEqual(figures["price"], 200000)
        self.assertAlmostEqual(figures["purchaseCosts"], 20000)
        self.assertAlmostEqual(figures["loan"], 200000)
        self.assertAlmostEqual(figures["payment"], 931.33, places=2)

    def test_the_equity_sets_no_limit_without_purchase_costs(self):
        budget = budget_of(equity=0.0, transferTax=0.0, notary=0.0, agent=0.0)

        self.assertIsNone(budget["figures"]["equityPrice"])
        self.assertAlmostEqual(budget["figures"]["price"], 365067.49, places=2)
        self.assertEqual(budget["notices"], ["limit-budget"])

    def test_the_sooner_free_of_debt_the_lower_the_price(self):
        budgets = budgets_of(*(entries_of(debtFree=years) for years in (10.0, 20.0, 30.0, 40.0)))

        prices = [budget["figures"]["price"] for budget in budgets]
        self.assertEqual(prices, sorted(prices))
        self.assertEqual(len(set(prices)), 4)
        # without interest the loan is what is paid in all the years
        self.assertAlmostEqual(budget_of(rate=0.0, debtFree=10.0)["figures"]["loan"], 1700 * 12 * 10)

    def test_the_rate_afterwards_counts_only_if_the_loan_lasts_longer(self):
        short, short_high, long, long_high = budgets_of(
            entries_of(debtFree=15.0),
            entries_of(debtFree=15.0, laterRate=12.0),
            entries_of(debtFree=16.0),
            entries_of(debtFree=16.0, laterRate=12.0),
        )

        self.assertEqual(short["figures"], short_high["figures"])
        self.assertLess(long_high["figures"]["price"], long["figures"]["price"])

    def test_the_higher_the_borrowing_rate_the_lower_the_price(self):
        budgets = budgets_of(*(entries_of(rate=rate) for rate in (0.5, 2.0, 3.5, 8.0)))

        prices = [budget["figures"]["price"] for budget in budgets]
        self.assertEqual(prices, sorted(prices, reverse=True))
        self.assertEqual(len(set(prices)), 4)
        self.assertAlmostEqual(prices[-1], (loan_for(1700, entries_of(rate=8.0)) + 100000) / 1.1, places=4)

    def test_the_rule_that_counts_can_change_with_the_borrowing_rate(self):
        # with a low rate the equity sets the limit, with a higher one the income
        changes = {"living": 1000.0, "equity": 40000.0}
        low, high = budgets_of(entries_of(rate=0.5, **changes), entries_of(rate=6.0, **changes))

        self.assertEqual(low["notices"], ["limit-equity"])
        self.assertAlmostEqual(low["figures"]["price"], 400000)
        self.assertEqual(high["notices"], ["limit-income"])
        self.assertAlmostEqual(
            high["figures"]["price"], (loan_for(1750, entries_of(rate=6.0, **changes)) + 40000) / 1.1, places=4
        )

    def test_no_price_without_years_or_without_equity_for_the_costs(self):
        no_years, never, no_equity, fine = budgets_of(
            entries_of(years=0.0), entries_of(debtFree=0.0), entries_of(equity=0.0), entries_of(income=0.0)
        )

        self.assertIsNone(no_years)
        self.assertIsNone(never)
        self.assertIsNone(no_equity)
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
            [
                "not-kept",
                "no-result",
                "nothing-left",
                "limit-budget",
                "limit-income",
                "limit-equity",
            ],
        )


if __name__ == "__main__":
    unittest.main()
