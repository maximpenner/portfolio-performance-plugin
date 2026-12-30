"""The loss pots: buys and sells whose taxes were worked out by hand, and every year against the rules of the law.

The calculation runs in the page. It needs ``node`` or ``gjs``, see
``plugins/shared/testing/page_scripts.py``; without either the tests are skipped.
"""

import copy
import json
import random
import unittest

import loss_pots_example as trades
from loss_pots_example import ENTERED
from support import SELL, run

from page_scripts import needs_engine

from calculating import calculate
from rendering.page_data import page_data

TAX_RATE = 0.26375


def results_of(file, entered):
    data = json.loads(json.dumps(page_data(calculate(file), file.file, file.gui)))
    return run(("ppTaxResults", "calculate", (data, copy.deepcopy(entered))))[0]


def rounded(*figures):
    # 0 in place of -0.0
    return tuple(round(figure, 2) + 0 for figure in figures)


@needs_engine
class TradesTest(unittest.TestCase):
    """The example of docs/loss-pots.md: loss_pots_example.py has it, and what each year comes to."""

    @classmethod
    def setUpClass(cls):
        cls.results = results_of(trades.example(), ENTERED)

    def years(self, portfolio, results=None):
        """Year -> the losses at its start, its gains, the losses from elsewhere, the tax, and the losses at its end."""
        return {
            year["year"]: rounded(
                year["carried"]["company"], year["carried"]["other"],
                year["companyGains"], year["otherGains"], year["external"], year["tax"],
                year["company"], year["other"],
            )
            for year in self.shares(portfolio, results or self.results)
        }  # fmt: skip

    @staticmethod
    def shares(portfolio, results):
        years = [year for bank in results["banks"] for year in bank["years"]]
        return [share for year in years for share in year["shares"] if share["portfolio"] == portfolio]

    def steps(self, portfolio, of_year):
        """Of each event: what is taxable, the change of the losses, the tax, and the losses after it."""
        (year,) = [one for one in self.shares(portfolio, self.results) if one["year"] == of_year]
        return [
            rounded(step["taxable"], step["change"], step["tax"], step["company"], step["other"])
            for step in year["steps"]
            # a Vorabpauschale of zero is one of them too
            if step["taxable"] != 0
        ]

    def test_the_years_of_each_bank(self):
        # None is the tax return
        self.assertEqual([bank["portfolio"] for bank in self.results["banks"]], ["FIRST", "SECOND", None])
        for portfolio, expected in trades.YEARS.items():
            self.assertEqual(self.years(portfolio), expected, portfolio)

    def test_a_gain_on_company_shares_uses_the_losses_on_them_and_a_loss_on_a_fund_is_added_to_the_others(self):
        self.assertEqual(self.steps("FIRST", 2022), [(400, -400, 0, 100, 180), (-280, 280, 0, 100, 460)])

    def test_a_year_is_one_whole(self):
        self.assertEqual(
            self.steps("FIRST", 2023),
            [
                # 100 of the stock losses, then all 460 of the others; 40 are left to be taxed
                (600, -560, 10.55, 0, 0),
                # a loss on a stock: the gain before it was too large, so its tax and 60 of the other losses come back
                (-100, 60, -10.55, 0, 60),
                # a dividend is no gain on company shares
                (30, -30, 0, 0, 30),
                (420, -30, 102.86, 0, 0),
                # the box spreads: first the tax of the year comes back, the rest is carried over
                (-520, 130, -102.86, 0, 130),
            ],
        )

    def test_a_vorabpauschale_uses_the_losses_and_a_loss_on_company_shares_lowers_no_gain_of_a_fund(self):
        self.assertEqual(
            self.steps("FIRST", 2024),
            [(124.95, -124.95, 0, 0, 5.05), (-400, 400, 0, 400, 5.05), (1275.05, -5.05, 334.96, 400, 0)],
        )
        (row,) = [row for row in self.results["rows"] if row["id"] == "2023/FIRST/SIGMA"]
        names = ("lumpSum", "taxable", "losses", "exempted", "tax")
        self.assertEqual([row[name] for name in names], [178.5, 124.95, 124.95, 0, 0])

    def test_in_a_tax_return_the_losses_of_the_year_come_first(self):
        # so no tax comes back
        self.assertEqual(
            self.steps("ABROAD", 2023), [(-140, 140, 0, 0, 140), (-120, 120, 0, 0, 260), (300, -260, 10.55, 0, 0)]
        )

    def test_every_sale_is_taxed_once(self):
        steps = [step for bank in self.results["banks"] for year in bank["years"] for step in year["steps"]]
        taxed = sorted((step["place"], step["taxable"]) for step in steps if step["kind"] == "sale")

        self.assertEqual(taxed, list(enumerate(self.results["sales"])))
        self.assertEqual(len(taxed), len([one for one in trades.BOOKINGS if one.kind is SELL]))

    def test_an_exemption_order_is_no_part_of_it(self):
        # of a security, of a bank and of the tax return
        orders = {"2023/FIRST/SIGMA": 50, "2024/FIRST": 1000, "abroad/2023": 25}
        results = results_of(trades.example(), {**ENTERED, "exemptionOrders": orders})
        for portfolio, expected in trades.YEARS.items():
            self.assertEqual(self.years(portfolio, results), expected, portfolio)

    def test_without_the_box_spreads(self):
        entered = copy.deepcopy(ENTERED)
        del entered["lossPots"]["2023/FIRST"]
        years = self.years("FIRST", results_of(trades.example(), entered))

        # the tax does not come back, and the Vorabpauschale in January 2024 is taxed too
        self.assertEqual(years[2023][5:], (102.86, 0, 0))
        self.assertEqual(years[2024][5:], (369.25, 400, 0))

    def test_without_an_entry_a_year_starts_with_what_the_one_before_left(self):
        entered = copy.deepcopy(ENTERED)
        del entered["lossPots"]["2025/FIRST"]
        years = self.years("FIRST", results_of(trades.example(), entered))
        self.assertEqual(years[2025], (400, 0, 800, 0, 0, 105.5, 0, 0))

        # and the first one with nothing
        years = self.years("FIRST", results_of(trades.example(), {"fundTypes": ENTERED["fundTypes"]}))
        self.assertEqual(years[2022], (0, 0, 400, -280, 0, 31.65, 0, 0))

    def test_a_zero_is_an_entry_too(self):
        # the bank certified both for the tax return: 100 of stock losses and 460 of others were left
        entered = copy.deepcopy(ENTERED)
        entered["lossPots"]["2023/FIRST"] = {"company": 0, "other": 0}
        years = self.years("FIRST", results_of(trades.example(), entered))
        self.assertEqual(years[2023], (0, 0, 500, 450, 0, 250.56, 0, 0))

    def test_another_type_makes_another_loss(self):
        # as a fund 30 % of its gain are free of tax, and it uses the other pot
        entered = {"lossPots": {"2022/FIRST": {"company": 500, "other": 180}}}
        years = self.years("FIRST", results_of(trades.example(), entered))
        self.assertEqual(years[2022], (500, 180, 0, 0, 0, 0, 500, 180))


@needs_engine
class SeveralBanksAbroadTest(unittest.TestCase):
    """One tax return for them, and what each of them has of it."""

    @staticmethod
    def years(accounts, *events, to=2025):
        """
        :param accounts: of each its name, its first year and what is entered
        :param events: of each the year, the account, the pot and the amount
        """
        made = [{"portfolio": name, "from": first, "entered": entered} for name, first, entered in accounts]
        happened = [
            {"year": year, "portfolio": name, "isCompanyShare": pot == "company", "taxable": taxable}
            for year, name, pot, taxable in events
        ]
        return run(("ppTaxCalls", "ofYears", (made, to, happened, True)))[0]

    def pots(self, year):
        return {
            share["portfolio"]: rounded(share["taxed"], share["company"], share["other"]) for share in year["shares"]
        }

    def test_a_loss_at_one_lowers_the_gain_at_the_other(self):
        first, second = self.years(
            [("P", 2024, {}), ("Q", 2024, {})],
            (2024, "Q", "other", 300), (2024, "P", "other", -400), (2025, "Q", "other", 250),
        )  # fmt: skip
        self.assertEqual(self.pots(first), {"P": (0, 0, 100), "Q": (0, 0, 0)})
        # the rest is carried over, and used there in the next year
        self.assertEqual(self.pots(second), {"P": (0, 0, 0), "Q": (150, 0, 0)})
        self.assertEqual([share["left"] for share in second["shares"]],
                         [{"company": 0, "other": 100}, {"company": 0, "other": 0}])

    def test_each_uses_its_own_losses_first_and_the_rest_comes_from_all_in_proportion(self):
        entered = [("P", 2025, {2025: {"other": 300}}), ("Q", 2025, {2025: {"other": 200}}), ("R", 2025, {})]
        (year,) = self.years(entered, (2025, "Q", "other", 100), (2025, "R", "other", 200))
        # 300 and 100 are left before the gain of 200 at the third one
        self.assertEqual(self.pots(year), {"P": (0, 0, 150), "Q": (0, 0, 50), "R": (0, 0, 0)})

    def test_a_loss_of_the_year_at_one_spares_the_stock_losses_of_the_other(self):
        (year,) = self.years(
            [("P", 2025, {2025: {"company": 100}}), ("Q", 2025, {})],
            (2025, "P", "company", 100), (2025, "Q", "other", -100),
        )  # fmt: skip
        # on its own the first one would have used them
        self.assertEqual(self.pots(year), {"P": (0, 100, 0), "Q": (0, 0, 0)})

    def test_one_has_its_years_from_its_first_on_and_its_own_external_losses(self):
        years = self.years(
            [("P", 2024, {}), ("Q", 2025, {2025: {"external": 30}})], (2025, "P", "other", 50), (2025, "Q", "other", 20)
        )
        self.assertEqual([[share["portfolio"] for share in year["shares"]] for year in years], [["P"], ["P", "Q"]])
        last = years[-1]
        self.assertEqual((last["external"], [share["external"] for share in last["shares"]]), (30, [0, 30]))
        self.assertEqual([[step.get("kind") for step in share["steps"]] for share in last["shares"]],
                         [[None], ["external", None]])
        self.assertEqual((last["taxed"], self.pots(last)), (40, {"P": (20, 0, 0), "Q": (20, 0, 0)}))

    def test_together_they_are_the_tax_return(self):
        chance = random.Random(7)
        shared = given_back = 0

        for _ in range(60):
            accounts = [
                (name, chance.choice((2022, 2023)), {
                    year: {
                        pot: chance.randint(0, 100) for pot in ("company", "other", "external") if chance.random() < 0.2
                    }
                    for year in (2023, 2024, 2025)
                })
                for name in "PQR"[: chance.randint(1, 3)]
            ]  # fmt: skip
            events = [
                (chance.randint(2023, 2025), chance.choice(accounts)[0], chance.choice(("company", "other")),
                 chance.randint(-100, 100))
                for _ in range(chance.randint(1, 15))
            ]  # fmt: skip
            before = {}

            for year in self.years(accounts, *events):
                shares = year["shares"]
                for amounts_of in (
                    lambda one: (one["taxed"], one["external"], one["company"], one["other"]),
                    lambda one: (one["gains"]["company"], one["gains"]["other"]),
                    lambda one: (one["carried"]["company"], one["carried"]["other"]),
                ):
                    for whole, *parts in zip(amounts_of(year), *map(amounts_of, shares)):
                        self.assertAlmostEqual(sum(parts), whole, places=6)

                # the tax return knows nothing of its parts
                expected = by_the_law(year["carried"], year["gains"], True)
                for found, must in zip((year["taxed"], year["company"], year["other"]), expected):
                    self.assertAlmostEqual(found, must, places=6)

                for share in shares:
                    alone = by_the_law(share["carried"], share["gains"], True)
                    for place, pot in enumerate(("company", "other"), start=1):
                        brought = share["carried"][pot] + max(0, -share["gains"][pot])
                        self.assertGreaterEqual(share[pot], 0)
                        self.assertLessEqual(share[pot], brought + 1e-6)
                        shared += share[pot] < alone[place] - 1e-6
                        given_back += share[pot] > alone[place] + 1e-6
                    # each goes on with what it had
                    self.assertEqual(share["left"], before.get(share["portfolio"], {"company": 0, "other": 0}))
                    before[share["portfolio"]] = {pot: share[pot] for pot in ("company", "other")}

        self.assertGreater(shared, 20)
        self.assertGreater(given_back, 5)


@needs_engine
class PublishedExamplesTest(unittest.TestCase):
    """The examples in the letter of the Federal Ministry of Finance of 14 May 2025."""

    # no. 119, in 2024: gains and losses on shares, and all others, mostly on futures and options
    BANK_A = (("share", 5000), ("share", -1000), ("other", -2000))
    BANK_B = (("other", 10000), ("other", -2000), ("share", -4000))

    def year(self, *events, is_abroad=False):
        made = [{"isCompanyShare": kind == "share", "taxable": taxable} for kind, taxable in events]
        return run(("ppTaxLossPots", "yearOf", ({"company": 0, "other": 0}, made, is_abroad)))[0]

    def test_two_banks_each_on_its_own(self):
        for events, expected in ((self.BANK_A, (2000, 0, 0)), (self.BANK_B, (8000, 4000, 0))):
            year = self.year(*events)
            self.assertEqual((year["taxed"], year["company"], year["other"]), expected)

    def test_both_in_one_tax_return(self):
        year = self.year(*self.BANK_A, *self.BANK_B, is_abroad=True)
        self.assertEqual((year["taxed"], year["company"], year["other"]), (6000, 0, 0))


def by_the_law(carried, gains, is_abroad):
    """What is taxed of a year and what is left in both pots, one step after the other as the law puts them."""
    company, other = gains["company"], gains["other"]
    company_pot, other_pot = carried["company"], carried["other"]

    if company < 0:
        company_pot -= company
        company = 0
    if is_abroad and other < 0:
        # letter of 14 May 2025, no. 118: the losses of the year before those carried over
        used = min(company, -other)
        company -= used
        other += used
    # no. 229: first the pot for shares
    used = min(company, company_pot)
    company -= used
    company_pot -= used
    if other < 0:
        other_pot -= other
        other = 0
    used = min(company + other, other_pot)
    return company + other - used, company_pot, other_pot - used


@needs_engine
class YearTest(unittest.TestCase):
    """What a year comes to, for losses and gains made up by chance."""

    @staticmethod
    def amounts(chance, low):
        return {name: chance.choice([0, chance.randint(low, 100)]) for name in ("company", "other")}

    def test_as_the_law_says(self):
        chance = random.Random(5)
        cases = [
            (self.amounts(chance, 0), self.amounts(chance, -100), chance.random() < 0.5) for _ in range(2000)
        ]
        found = run(*(("ppTaxLossPots", "setOff", case) for case in cases))
        kinds = set()

        for case, one in zip(cases, found):
            taxed, company, other = by_the_law(*case)
            self.assertEqual((one["taxed"], one["company"], one["other"]), (taxed, company, other), case)
            kinds.add((taxed > 0, company > 0, other > 0, case[2]))
        # everything is possible but a loss that is left beside a gain it could lower
        self.assertEqual(len(kinds), 12)

    def test_the_events_add_up_to_the_year(self):
        chance = random.Random(6)
        cases = []
        for _ in range(500):
            events = [
                {"isCompanyShare": chance.random() < 0.5, "taxable": chance.randint(-60, 60)}
                for _ in range(chance.randint(1, 6))
            ]
            cases.append((self.amounts(chance, 0), events, chance.random() < 0.5))
        brought_back = 0

        for case, year in zip(cases, run(*(("ppTaxLossPots", "yearOf", case) for case in cases))):
            carried, events, is_abroad = case
            gains = {
                name: sum(event["taxable"] for event in events if event["isCompanyShare"] is is_company)
                for name, is_company in (("company", True), ("other", False))
            }
            taxed, company, other = by_the_law(carried, gains, is_abroad)
            steps = year["steps"]

            self.assertEqual((year["taxed"], year["company"], year["other"]), (taxed, company, other))
            self.assertEqual((steps[-1]["company"], steps[-1]["other"]), (company, other))
            self.assertEqual(year["gains"], gains)
            self.assertEqual(taxed, sum(step["taxed"] for step in steps))

            before = sum(carried.values())
            for event, step in zip(events, steps):
                self.assertEqual(step["company"] + step["other"], before + step["change"])
                self.assertEqual(event["taxable"] + step["change"], step["taxed"])
                before += step["change"]
                brought_back += step["taxed"] < 0

        self.assertGreater(brought_back, 50)


if __name__ == "__main__":
    unittest.main()
