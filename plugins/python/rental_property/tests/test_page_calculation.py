"""What the page calculates: ``calculating/plan.js``.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
"""

import unittest

from support import PLUGIN, data_of, entries_of, made_of, render

from page_scripts import needs_engine, run_scripts

SCRIPTS = (PLUGIN / "calculating" / "plan.js",)
CALCULATION = "ppRentalProperty"


def plans_of(*entries) -> list:
    return run_scripts(SCRIPTS, [[CALCULATION, "planOf", [entry]] for entry in entries])


def plan_of(**changes) -> dict:
    return plans_of(entries_of(**changes))[0]


def remaining(loan: float, rate: float, repayment: float, periods: int, years: int) -> float:
    """The debt after some years of equal payments, by the formula instead of period by period."""
    growth = (1 + rate / periods) ** (periods * years)
    return loan * growth - loan * (rate + repayment) / periods * (growth - 1) / (rate / periods)


@needs_engine
class ExampleTest(unittest.TestCase):
    """The example of the document, figure by figure."""

    @classmethod
    def setUpClass(cls):
        cls.plan = plan_of()

    def assert_figures(self, found: dict, expected: dict):
        for name, value in expected.items():
            self.assertAlmostEqual(found[name], value, places=2, msg=name)

    def test_the_purchase(self):
        self.assert_figures(
            self.plan["figures"],
            {
                "price": 400000,
                "purchaseCosts": 40000,
                "totalCost": 440000,
                "equity": 100000,
                "loan": 340000,
                "paymentPerMonth": 1558.33,
                "paymentPerYear": 18700,
            },
        )
        self.assertAlmostEqual(self.plan["figures"]["equityShare"], 0.25)
        self.assertAlmostEqual(self.plan["figures"]["loanShare"], 0.85)

    def test_the_first_year(self):
        first = self.plan["tables"]["years"][0]

        self.assert_figures(
            first,
            {
                "year": 2027,
                "value": 400000,
                "debt": 340000,
                "rent": 14400,
                "upkeep": 4000,
                "interest": 11789.85,
                "repayment": 6910.15,
                "payment": 18700,
                "depreciation": 6600,
                "taxable": -7989.85,
                "tax": -3355.74,
                "cashFlow": -4944.26,
            },
        )
        self.assert_figures(self.plan["figures"], {"cashFlowPerMonth": -412.02, "depreciation": 6600})
        self.assertAlmostEqual(self.plan["figures"]["grossYield"], 0.036)
        self.assertAlmostEqual(self.plan["figures"]["netYield"], 10400 / 440000)
        self.assertAlmostEqual(self.plan["figures"]["priceToRent"], 400000 / 14400)

    def test_the_sale_and_the_result(self):
        self.assert_figures(
            self.plan["figures"],
            {
                "salePrice": 464387.58,
                "remainingDebt": 206104.58,
                "saleTax": 0,
                "payout": 258283.00,
                "cashFlows": -80249.60,
                "gain": 78033.40,
                "gainPerYear": 78033.40 / 15,
                "gainPerMonth": 78033.40 / 180,
            },
        )
        self.assertAlmostEqual(self.plan["figures"]["returnOnEquity"], 0.03122, places=5)
        self.assertAlmostEqual(self.plan["figures"]["valueRise"], 1.01**15 - 1)
        self.assertEqual(self.plan["notices"], [])

    def test_the_sums(self):
        self.assert_figures(
            self.plan["sums"],
            {
                "rent": 231795.30,
                "upkeep": 64387.58,
                "interest": 146604.58,
                "repayment": 133895.42,
                "taxable": -78196.87,
                "tax": -32842.68,
                "cashFlow": -80249.60,
            },
        )

    def test_the_remaining_debt_is_that_of_the_formula(self):
        monthly, yearly = plans_of(entries_of(), entries_of(payments="yearly"))

        self.assertAlmostEqual(monthly["figures"]["remainingDebt"], remaining(340000, 0.035, 0.02, 12, 15), places=4)
        self.assertAlmostEqual(yearly["figures"]["remainingDebt"], remaining(340000, 0.035, 0.02, 1, 15), places=4)
        self.assertAlmostEqual(yearly["figures"]["remainingDebt"], 208789.37, places=2)
        # a year of yearly payments has the interest of the debt at its start
        self.assertAlmostEqual(yearly["tables"]["years"][0]["interest"], 340000 * 0.035)


@needs_engine
class YearsTest(unittest.TestCase):
    CASES = (
        {},
        {"payments": "yearly"},
        {"loss": "ignored"},
        {"years": 7.0, "valueChange": 3.0},
        {"years": 40.0, "repayment": 5.0},
        {"equity": 600000.0},
        {"depreciation": 10.0, "rentChange": -2.0, "upkeepChange": 4.0, "valueChange": -1.0},
        {"rate": 0.0, "repayment": 0.0},
        {"rate": 0.0, "repayment": 10.0},
        {"land": 0.0, "area": 0.0, "taxRate": 0.0},
    )

    @classmethod
    def setUpClass(cls):
        cls.plans = plans_of(*[entries_of(**case) for case in cls.CASES])

    def test_the_figures_of_a_year_fit_each_other(self):
        for case, plan in zip(self.CASES, self.plans):
            rows = plan["tables"]["years"]
            for at, row in enumerate(rows):
                with self.subTest(case=case, year=row["year"]):
                    self.assertAlmostEqual(row["payment"], row["interest"] + row["repayment"], places=6)
                    self.assertAlmostEqual(
                        row["taxable"], row["rent"] - row["upkeep"] - row["interest"] - row["depreciation"], places=6
                    )
                    self.assertAlmostEqual(
                        row["cashFlow"], row["rent"] - row["upkeep"] - row["payment"] - row["tax"], places=6
                    )
                    following = rows[at + 1]["debt"] if at + 1 < len(rows) else plan["figures"]["remainingDebt"]
                    self.assertAlmostEqual(following, row["debt"] - row["repayment"], places=6)
                    self.assertGreaterEqual(following, 0)

    def test_the_sums_are_those_of_the_years(self):
        for case, plan in zip(self.CASES, self.plans):
            for name, total in plan["sums"].items():
                with self.subTest(case=case, name=name):
                    self.assertAlmostEqual(total, sum(row[name] for row in plan["tables"]["years"]), places=6)
            self.assertAlmostEqual(plan["figures"]["cashFlows"], plan["sums"]["cashFlow"], places=6)

    def test_the_result_is_what_comes_back_less_what_was_paid(self):
        for case, plan in zip(self.CASES, self.plans):
            figures = plan["figures"]
            with self.subTest(case=case):
                self.assertAlmostEqual(
                    figures["payout"], figures["salePrice"] - figures["remainingDebt"] - figures["saleTax"], places=6
                )
                self.assertAlmostEqual(
                    figures["gain"], figures["payout"] + figures["cashFlows"] - figures["equity"], places=6
                )
                self.assertAlmostEqual(figures["totalCost"], figures["equity"] + figures["loan"], places=6)

    def test_the_return_is_the_rate_at_which_all_payments_are_worth_nothing(self):
        for case, plan in zip(self.CASES, self.plans):
            figures = plan["figures"]
            rate = figures["returnOnEquity"]
            with self.subTest(case=case):
                self.assertIsNotNone(rate)
                flows = [row["cashFlow"] for row in plan["tables"]["years"]]
                flows[-1] += figures["payout"]
                worth = -figures["equity"] + sum(flow / (1 + rate) ** (at + 1) for at, flow in enumerate(flows))
                self.assertAlmostEqual(worth / figures["equity"], 0, places=6)

    def test_the_charts_have_the_figures_of_the_years(self):
        for case, plan in zip(self.CASES, self.plans):
            rows = plan["tables"]["years"]
            charts = plan["charts"]
            years = [str(row["year"]) for row in rows]
            with self.subTest(case=case):
                self.assertEqual(charts["value"]["categories"], years + [str(rows[-1]["year"] + 1)])
                self.assertEqual(
                    charts["value"]["series"],
                    [
                        [row["value"] for row in rows] + [plan["figures"]["salePrice"]],
                        [row["debt"] for row in rows] + [plan["figures"]["remainingDebt"]],
                    ],
                )
                for name in ("loan", "flows", "cashFlow"):
                    self.assertEqual(charts[name]["categories"], years, name)
                self.assertEqual(
                    charts["loan"]["series"], [[row[name] for row in rows] for name in ("interest", "repayment")]
                )
                self.assertEqual(
                    charts["flows"]["series"],
                    [[row[name] for row in rows] for name in ("rent", "payment", "upkeep", "tax")],
                )
                self.assertEqual(charts["cashFlow"]["series"], [[row["cashFlow"] for row in rows]])


@needs_engine
class RulesTest(unittest.TestCase):
    def test_a_loss_lowers_the_tax_only_if_it_counts(self):
        counted, ignored = plans_of(entries_of(), entries_of(loss="ignored"))

        self.assertLess(counted["tables"]["years"][0]["tax"], 0)
        self.assertEqual(ignored["tables"]["years"][0]["tax"], 0)
        self.assertEqual(ignored["tables"]["years"][0]["taxable"], counted["tables"]["years"][0]["taxable"])
        self.assertTrue(all(row["tax"] >= 0 for row in ignored["tables"]["years"]))

    def test_a_profit_is_taxed_either_way(self):
        counted, ignored = plans_of(entries_of(rent=30.0), entries_of(rent=30.0, loss="ignored"))

        first = counted["tables"]["years"][0]
        self.assertGreater(first["taxable"], 0)
        self.assertAlmostEqual(first["tax"], first["taxable"] * 0.42)
        self.assertEqual(counted["tables"]["years"], ignored["tables"]["years"])

    def test_the_rent_the_upkeep_and_the_value_change_from_the_second_year(self):
        rows = plan_of(rentChange=2.0, upkeepChange=3.0, valueChange=-1.0)["tables"]["years"]

        self.assertEqual([rows[0]["rent"], rows[0]["upkeep"], rows[0]["value"]], [14400, 4000, 400000])
        self.assertAlmostEqual(rows[1]["rent"], 14400 * 1.02)
        self.assertAlmostEqual(rows[2]["upkeep"], 4000 * 1.03**2)
        self.assertAlmostEqual(rows[14]["value"], 400000 * 0.99**14)

    def test_the_depreciation_is_on_the_building_and_its_part_of_the_costs(self):
        plan = plan_of(land=200000.0, building=200000.0, depreciation=3.0)

        self.assertAlmostEqual(plan["figures"]["depreciation"], (200000 + 40000 * 0.5) * 0.03)

    def test_the_depreciation_ends_when_nothing_is_left(self):
        plan = plan_of(depreciation=12.0)

        rows = plan["tables"]["years"]
        self.assertAlmostEqual(rows[7]["depreciation"], 330000 * 0.12)
        self.assertAlmostEqual(rows[8]["depreciation"], 330000 * 0.04)
        self.assertEqual(rows[9]["depreciation"], 0)
        self.assertAlmostEqual(plan["sums"]["depreciation"], 330000)

    def test_a_sale_after_up_to_ten_years_is_taxed(self):
        ten, eleven = plans_of(entries_of(years=10.0, valueChange=3.0), entries_of(years=11.0, valueChange=3.0))

        figures = ten["figures"]
        gain = figures["salePrice"] - (440000 - ten["sums"]["depreciation"])
        self.assertGreater(gain, 0)
        self.assertAlmostEqual(figures["saleTax"], gain * 0.42, places=6)
        self.assertEqual(ten["notices"], ["sale-taxed"])
        self.assertEqual(eleven["figures"]["saleTax"], 0)
        self.assertEqual(eleven["notices"], [])

    def test_a_sale_at_a_loss_is_not_taxed(self):
        plan = plan_of(years=5.0, valueChange=-5.0)

        self.assertEqual(plan["figures"]["saleTax"], 0)
        self.assertEqual(plan["notices"], [])

    def test_no_more_equity_counts_than_the_purchase_costs(self):
        plan = plan_of(equity=600000.0)

        self.assertEqual(plan["figures"]["equity"], 440000)
        self.assertEqual(plan["figures"]["loan"], 0)
        self.assertEqual(plan["figures"]["paymentPerMonth"], 0)
        self.assertEqual(plan["sums"]["interest"], 0)
        self.assertEqual(plan["notices"], ["equity-above-cost"])

    def test_a_loan_that_is_paid_back_costs_nothing_more(self):
        plan = plan_of(years=20.0, repayment=10.0)

        rows = plan["tables"]["years"]
        self.assertEqual(plan["figures"]["remainingDebt"], 0)
        self.assertAlmostEqual(plan["sums"]["repayment"], 340000, places=6)
        self.assertEqual(rows[-1]["payment"], 0)
        # the last payment is only what is left, with its interest
        last = [row for row in rows if row["payment"] > 0][-1]
        self.assertLess(last["payment"], rows[0]["payment"])

    def test_without_interest_the_debt_falls_by_the_payments(self):
        plan = plan_of(rate=0.0, repayment=2.0)

        self.assertEqual(plan["sums"]["interest"], 0)
        self.assertAlmostEqual(plan["figures"]["remainingDebt"], 340000 * 0.7)

    def test_the_agent_is_part_of_the_purchase_costs(self):
        plan = plan_of(transferTax=6.5, notary=1.5, agent=0.0)

        self.assertAlmostEqual(plan["figures"]["purchaseCosts"], 400000 * 0.08)

    def test_nothing_is_calculated_without_a_price_or_a_year(self):
        nothing, no_years, one = plans_of(
            entries_of(land=0.0, building=0.0), entries_of(years=0.0), entries_of(years=1.0)
        )

        self.assertIsNone(nothing)
        self.assertIsNone(no_years)
        self.assertEqual(len(one["tables"]["years"]), 1)


@needs_engine
class ReturnTest(unittest.TestCase):
    def rates_of(self, *flows) -> list:
        return run_scripts(SCRIPTS, [[CALCULATION, "returnOf", [flow]] for flow in flows])

    def test_the_rate_of_known_payments(self):
        level, doubled, lost = self.rates_of(
            [-60000] + [2400] * 9 + [122400], [-100, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200], [-100, 0, 50]
        )

        self.assertAlmostEqual(level, 0.102113, places=6)
        self.assertAlmostEqual(doubled, 2 ** (1 / 10) - 1, places=9)
        self.assertAlmostEqual(lost, 0.5**0.5 - 1, places=9)

    def test_no_rate_without_money_going_both_ways(self):
        self.assertEqual(self.rates_of([0, 100, 100], [-100, -5, -5], [-100, 0, 0]), [None, None, None])


@needs_engine
class PageTest(unittest.TestCase):
    """The page asks for nothing that the calculation does not give."""

    @classmethod
    def setUpClass(cls):
        cls.html = render()
        cls.plan = plan_of()

    def test_every_cell_of_the_page_has_its_figure(self):
        cells = made_of(self.html)["cells"]

        self.assertGreater(len(cells), 30)
        for row, name in cells:
            self.assertIn(name, self.plan[row], row)
            self.assertIn(name, data_of(self.html)["cells"])

    def test_every_column_of_the_table_has_its_figure(self):
        columns = data_of(self.html)["tables"]["years"]

        self.assertEqual(len(columns), len(made_of(self.html)["tables"][0][1]))
        for column in columns:
            self.assertIn(column["name"], self.plan["tables"]["years"][0])

    def test_every_chart_has_its_series(self):
        charts = made_of(self.html)["charts"]

        self.assertEqual({name for name, _ in charts}, set(self.plan["charts"]))
        for name, made in charts:
            self.assertEqual(made.count('"label"'), len(self.plan["charts"][name]["series"]), name)

    def test_every_notice_of_the_calculation_has_its_place(self):
        notices = made_of(self.html)["notices"]

        self.assertEqual(notices, ["not-kept", "no-result", "equity-above-cost", "sale-taxed"])


if __name__ == "__main__":
    unittest.main()
