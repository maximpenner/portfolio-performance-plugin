"""What is calculated in the page: ``margin.js``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import PLUGIN

from page_scripts import needs_engine, run_scripts

SCRIPTS = [PLUGIN / "calculating" / "margin.js"]


def account(securities, loan, initial_rate, maintenance_rate):
    return {
        "securities": securities,
        "loan": loan,
        "initialRate": initial_rate,
        "maintenanceRate": maintenance_rate,
    }


def results_of(*accounts):
    """For each account its figures, its state, and by their names the two points a fall of prices leads to."""
    figures = run_scripts(SCRIPTS, [("ppLeverageMargin", "figuresOf", (one,)) for one in accounts])
    states = run_scripts(SCRIPTS, [("ppLeverageMargin", "stateOf", (one,)) for one in figures])
    limits = run_scripts(SCRIPTS, [("ppLeverageMargin", "limitsOf", (one,)) for one in accounts])

    return [
        (of_account, state, {point["name"]: point for point in points})
        for of_account, state, points in zip(figures, states, limits)
    ]


@needs_engine
class FiguresTest(unittest.TestCase):
    def test_the_example_of_the_document(self):
        ((figures, state, limits),) = results_of(account(100000, 40000, 0.5, 0.25))

        expected = {
            "netLiquidation": 60000,
            "initialMargin": 50000,
            "maintenanceMargin": 25000,
            "availableFunds": 10000,
            "excessLiquidity": 35000,
            "cushion": 0.5833,
            "leverage": 1.6667,
            "buyingPower": 20000,
            "fallUntilSold": 0.4667,
        }
        for name, value in expected.items():
            self.assertAlmostEqual(figures[name], value, 4, name)
        self.assertEqual(state, "fine")
        self.assertAlmostEqual(limits["blocked"]["fall"], 0.2)
        self.assertEqual([point["isReached"] for point in limits.values()], [False, False])


@needs_engine
class LimitsTest(unittest.TestCase):
    def test_the_state_and_the_charts_agree_where_exactly_nothing_is_left(self):
        # the loan is all that the initial margin leaves; some rates have no exact binary fraction
        rates = range(1, 100)
        amounts = (100, 33300, 123400)
        accounts = [
            account(amount, amount * (100 - rate) / 100, rate / 100, rate / 200) for rate in rates for amount in amounts
        ]

        for entered, (figures, state, limits) in zip(accounts, results_of(*accounts)):
            self.assertEqual(figures["availableFunds"], 0, entered)
            self.assertEqual(figures["buyingPower"], 0, entered)
            self.assertNotEqual(state, "fine", entered)
            self.assertTrue(limits["blocked"]["isReached"], entered)

    def test_the_same_where_positions_are_sold(self):
        accounts = [account(100000, 1000 * (100 - rate), 1, rate / 100) for rate in range(1, 100)]

        for entered, (figures, state, limits) in zip(accounts, results_of(*accounts)):
            self.assertEqual(figures["excessLiquidity"], 0, entered)
            self.assertEqual((state, limits["sold"]["isReached"]), ("sold", True), entered)

    def test_a_little_beside_the_limit(self):
        above, below = results_of(account(100000, 49999.99, 0.5, 0.25), account(100000, 50000.01, 0.5, 0.25))

        self.assertEqual((above[1], above[2]["blocked"]["isReached"]), ("fine", False))
        self.assertEqual((below[1], below[2]["blocked"]["isReached"]), ("blocked", True))

    def test_without_a_loan_a_fall_leads_to_neither(self):
        ((figures, state, limits),) = results_of(account(100000, 0, 0.5, 0.25))

        self.assertEqual((figures["fallUntilSold"], state, limits), (None, "fine", {}))


if __name__ == "__main__":
    unittest.main()
