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
        """Year -> the figures of trades.YEARS, up to the running year."""
        return {
            year["year"]: rounded(
                year["carried"]["company"], year["carried"]["other"],
                year["companyNew"], year["otherNew"], year["external"], year["companyUsed"], year["otherUsed"],
                year["taxed"], year["company"], year["other"],
            )
            for year in self.of_bank(portfolio, results or self.results)
            # the year after the running one has a test of its own
            if year["year"] <= max(trades.YEARS[portfolio])
        }  # fmt: skip

    @staticmethod
    def of_bank(portfolio, results):
        (bank,) = [bank for bank in results["banks"] if bank["portfolio"] == portfolio]
        return bank["years"]

    def steps(self, portfolio, of_year, results=None):
        """Of each event: what is taxable, the change of the losses, the tax, and the losses after it."""
        (year,) = [one for one in self.of_bank(portfolio, results or self.results) if one["year"] == of_year]
        return [
            rounded(step["taxable"], step["change"], step["tax"], step["company"], step["other"])
            for step in year["steps"]
            # a Vorabpauschale of zero is one of them too
            if step["taxable"] != 0
        ]

    def test_the_years_of_each_bank(self):
        # also the one abroad, each where its first booking puts it
        self.assertEqual([bank["portfolio"] for bank in self.results["banks"]], ["FIRST", "ABROAD", "SECOND"])
        for portfolio, expected in trades.YEARS.items():
            self.assertEqual(self.years(portfolio), expected, portfolio)

    def test_every_bank_has_the_year_after_the_running_one(self):
        """Its loss pots show what is carried into it, and a Vorabpauschale of the running year has its line there."""
        last = {bank["portfolio"]: bank["years"][-1] for bank in self.results["banks"]}
        years = {name: year["year"] for name, year in last.items()}
        self.assertEqual(years, {"FIRST": 2026, "SECOND": 2026, "ABROAD": 2026})
        self.assertEqual((last["FIRST"]["steps"], last["FIRST"]["taxed"]), ([], 0))
        # it starts with what the running year left
        for bank in self.results["banks"]:
            running, following = bank["years"][-2:]
            self.assertEqual(following["carried"], {"company": running["company"], "other": running["other"]})

    def test_a_gain_on_company_shares_uses_the_losses_on_them_and_a_loss_on_a_fund_is_added_to_the_others(self):
        self.assertEqual(self.steps("FIRST", 2022), [(400, -400, 0, 100, 180), (-280, 280, 0, 100, 460)])

    def test_a_year_is_one_whole(self):
        self.assertEqual(
            self.steps("FIRST", 2023),
            [
                # the box spreads count from the start of the year: with them there are 980 of other losses
                (-520, 520, 0, 100, 980),
                # 100 of the stock losses, then 500 of the others: nothing is left to be taxed
                (600, -600, 0, 0, 480),
                # a loss on a stock: the gain before it was too large, so 100 of the other losses come back
                (-100, 100, 0, 0, 580),
                # a dividend is no gain on company shares
                (30, -30, 0, 0, 550),
                # what is left is carried over
                (420, -420, 0, 0, 130),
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
        # so no tax comes back; those from elsewhere are the first of them
        self.assertEqual(
            self.steps("ABROAD", 2023), [(-120, 120, 0, 0, 120), (-140, 140, 0, 0, 260), (300, -260, 10.55, 0, 0)]
        )

    def test_every_sale_is_taxed_once(self):
        steps = [step for bank in self.results["banks"] for year in bank["years"] for step in year["steps"]]
        taxed = sorted((step["place"], step["taxable"]) for step in steps if step["kind"] == "sale")

        self.assertEqual(taxed, list(enumerate(self.results["sales"])))
        self.assertEqual(len(taxed), len([one for one in trades.BOOKINGS if one.kind is SELL]))

    def test_an_exemption_order_is_no_part_of_it(self):
        # of a security, of a bank and of one abroad
        orders = {"2023/FIRST/SIGMA": 50, "2024/FIRST": 1000, "2023/ABROAD": 25}
        results = results_of(trades.example(), {**ENTERED, "exemptionOrders": orders})
        for portfolio, expected in trades.YEARS.items():
            self.assertEqual(self.years(portfolio, results), expected, portfolio)

    def test_without_the_box_spreads(self):
        entered = copy.deepcopy(ENTERED)
        del entered["lossPots"]["2023/FIRST"]
        results = results_of(trades.example(), entered)
        years = self.years("FIRST", results)

        # 390 are taxed, and the Vorabpauschale in January 2024 is taxed too
        self.assertEqual(years[2023][7:], (390, 0, 0))
        self.assertEqual(years[2024][7:], (1400, 400, 0))
        # the gain in February was too large for the losses: the loss on a stock in May brings its tax back
        self.assertEqual(
            self.steps("FIRST", 2023, results)[:2], [(600, -560, 10.55, 0, 0), (-100, 60, -10.55, 0, 60)]
        )

    def test_without_an_entry_a_year_starts_with_what_the_one_before_left(self):
        entered = copy.deepcopy(ENTERED)
        del entered["lossPots"]["2025/FIRST"]
        years = self.years("FIRST", results_of(trades.example(), entered))
        self.assertEqual(years[2025], (400, 0, 0, 0, 0, 400, 0, 400, 0, 0))

        # and the first one with nothing
        years = self.years("FIRST", results_of(trades.example(), {"fundTypes": ENTERED["fundTypes"]}))
        self.assertEqual(years[2022], (0, 0, 0, 280, 0, 0, 280, 120, 0, 0))

    def test_a_zero_is_an_entry_too(self):
        # the bank certified both for the tax return: 100 of stock losses and 460 of others were left
        entered = copy.deepcopy(ENTERED)
        entered["lossPots"]["2023/FIRST"] = {"company": 0, "other": 0}
        years = self.years("FIRST", results_of(trades.example(), entered))
        self.assertEqual(years[2023], (0, 0, 100, 0, 0, 100, 0, 950, 0, 0))

    def test_another_type_makes_another_loss(self):
        # as a fund 30 % of its gain are free of tax, and it uses the other pot
        entered = {"lossPots": {"2022/FIRST": {"company": 500, "other": 180}}}
        years = self.years("FIRST", results_of(trades.example(), entered))
        # the loss of 400 on the other one is one of 280 too, and lowers the gain of 280
        self.assertEqual(years[2022], (500, 180, 0, 280, 0, 0, 280, 0, 500, 180))


@needs_engine
class YearsTest(unittest.TestCase):
    """The years of a securities account, one after the other. That each account has its own is tested in
    test_page_calculation.py."""

    NOTHING = {"company": 0, "other": 0}

    @staticmethod
    def years(first, entered, *events, to=2025, is_abroad=False):
        """
        :param first: the first year of the account
        :param entered: by year
        :param events: of each the year, the pot and the amount
        """
        happened = [
            {"year": year, "portfolio": "P", "isCompanyShare": pot == "company", "taxable": taxable}
            for year, pot, taxable in events
        ]
        account = {"portfolio": "P", "from": first, "entered": {str(year): one for year, one in entered.items()}}
        return run(("ppTaxCalls", "ofYears", (account, to, happened, is_abroad)))[0]

    @staticmethod
    def pots(year):
        return rounded(year["taxed"], year["company"], year["other"])

    def test_what_a_year_leaves_is_carried_into_the_next_one(self):
        first, second = self.years(2024, {}, (2024, "other", 300), (2024, "other", -400), (2025, "other", 250))
        self.assertEqual((self.pots(first), self.pots(second)), ((0, 0, 100), (150, 0, 0)))
        self.assertEqual((first["left"], first["carried"]), (self.NOTHING, self.NOTHING))
        self.assertEqual((second["left"], second["carried"]), ({"company": 0, "other": 100},) * 2)
        self.assertEqual([(year["year"], year["portfolio"], year["isAbroad"]) for year in (first, second)],
                         [(2024, "P", False), (2025, "P", False)])

    def test_what_is_entered_for_a_year_takes_the_place_of_what_was_carried(self):
        events = ((2024, "company", -400), (2024, "other", -70), (2025, "company", 250), (2025, "other", 100))
        _, second = self.years(2024, {2025: {"company": 30}}, *events)
        # the field shows what was left; the other pot has no entry
        self.assertEqual(second["left"], {"company": 400, "other": 70})
        self.assertEqual(second["carried"], {"company": 30, "other": 70})
        self.assertEqual(self.pots(second), (250, 0, 0))
        # a zero is an entry too
        _, second = self.years(2024, {2025: {"company": 0, "other": 0}}, *events)
        self.assertEqual((second["carried"], self.pots(second)), (self.NOTHING, (350, 0, 0)))

    def test_the_losses_from_elsewhere_are_the_first_step_of_their_year(self):
        years = self.years(2024, {2025: {"external": 30}}, (2025, "other", 50), is_abroad=True)
        self.assertEqual([year["external"] for year in years], [0, 30])
        self.assertEqual([[step.get("kind") for step in year["steps"]] for year in years], [[], ["external", None]])
        last = years[-1]
        self.assertEqual((last["steps"][0]["portfolio"], last["steps"][0]["taxable"]), ("P", -30))
        self.assertEqual((last["isAbroad"], self.pots(last)), (True, (20, 0, 0)))

    def test_in_a_tax_return_the_losses_of_the_year_come_first(self):
        events = ((2025, "other", 100), (2025, "other", -60))

        def taxed(is_abroad):
            (year,) = self.years(2025, {}, *events, is_abroad=is_abroad)
            return [(step["taxable"], step["taxed"]) for step in year["steps"]]

        # a bank taxes the gain, and the loss brings a part of the tax back
        self.assertEqual(taxed(False), [(100, 100), (-60, -60)])
        self.assertEqual(taxed(True), [(-60, 0), (100, 40)])

    def test_every_year_is_set_off_as_the_law_says_and_goes_on_with_what_the_one_before_left(self):
        chance = random.Random(7)
        carried_over = entered_instead = 0

        for _ in range(60):
            first, is_abroad = chance.choice((2022, 2023)), chance.random() < 0.5
            entered = {
                year: {
                    pot: chance.randint(0, 100) for pot in ("company", "other", "external") if chance.random() < 0.2
                }
                for year in (2023, 2024, 2025)
            }
            events = [
                (chance.randint(2023, 2025), chance.choice(("company", "other")), chance.randint(-100, 100))
                for _ in range(chance.randint(1, 15))
            ]
            before = self.NOTHING

            years = self.years(first, entered, *events, is_abroad=is_abroad)
            self.assertEqual([year["year"] for year in years], list(range(first, 2026)))
            for year in years:
                own = entered.get(year["year"], {})
                self.assertEqual(year["left"], before)
                self.assertEqual(year["carried"], {pot: own.get(pot, before[pot]) for pot in ("company", "other")})
                gains = {
                    pot: sum(amount for of_year, kind, amount in events if (of_year, kind) == (year["year"], pot))
                    for pot in ("company", "other")
                }
                gains["other"] -= own.get("external", 0)
                expected = by_the_law(year["carried"], gains, is_abroad)
                for found, must in zip((year["taxed"], year["company"], year["other"]), expected):
                    self.assertAlmostEqual(found, must, places=6)

                carried_over += year["carried"] == before and sum(before.values()) > 0
                entered_instead += year["carried"] != before
                before = {pot: year[pot] for pot in ("company", "other")}

        self.assertGreater(carried_over, 20)
        self.assertGreater(entered_instead, 20)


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


@needs_engine
class EnteredTest(unittest.TestCase):
    """What the losses cover of a gain is entered: so much is taken from the pots for it, whatever is calculated."""

    @staticmethod
    def year(carried, *events, is_abroad=False):
        """
        :param carried: the losses on company shares, and the others
        :param events: of each the pot, the amount, and what is entered for it: None for nothing
        :returns: what is taxed of each, the pots after each, and of the year what is taxed, the pots and what is
            entered beyond the losses
        """
        made = [
            {"isCompanyShare": pot == "company", "taxable": taxable, **({} if amount is None else {"entered": amount})}
            for pot, taxable, amount in events
        ]
        pots = {"company": carried[0], "other": carried[1]}
        (year,) = run(("ppTaxLossPots", "yearOf", (pots, made, is_abroad)))
        return (
            [step["taxed"] for step in year["steps"]],
            [(step["company"], step["other"]) for step in year["steps"]],
            (year["taxed"], year["company"], year["other"], year["overused"]),
        )

    def test_it_is_kept_for_its_gain_from_the_start_of_the_year(self):
        # calculated, the first gain uses all 100
        self.assertEqual(self.year((0, 100), ("other", 100, None), ("other", 100, None))[0], [0, 100])
        # 50 are for the second one: the first one has what is left, and the pot still has them until then
        self.assertEqual(
            self.year((0, 100), ("other", 100, None), ("other", 100, 50)),
            ([50, 50], [(0, 50), (0, 0)], (100, 0, 0, 0)),
        )

    def test_what_is_not_used_for_it_stays_in_the_pot(self):
        self.assertEqual(
            self.year((0, 100), ("other", 100, 0), ("other", 60, None)),
            ([100, 0], [(0, 100), (0, 40)], (100, 0, 40, 0)),
        )
        # also if nothing follows: it is carried over
        self.assertEqual(self.year((0, 100), ("other", 100, 30)), ([70], [(0, 70)], (70, 0, 70, 0)))

    def test_at_most_all_of_the_gain_and_nothing_for_a_loss(self):
        self.assertEqual(self.year((0, 100), ("other", 60, 500))[0], [0])
        self.assertEqual(
            self.year((0, 0), ("other", 100, None), ("other", -50, 20)), ([100, -50], [(0, 0), (0, 0)], (50, 0, 0, 0))
        )

    def test_a_gain_on_company_shares_takes_it_from_their_pot_first(self):
        self.assertEqual(self.year((100, 50), ("company", 200, 120)), ([80], [(0, 30)], (80, 0, 30, 0)))

    def test_more_than_there_is_counts_and_is_told(self):
        self.assertEqual(
            self.year((0, 100), ("other", 100, 100), ("other", 100, 100)), ([0, 0], [(0, 0), (0, 0)], (0, 0, 0, 100))
        )
        # a loss that comes later in the year is one of the year too
        self.assertEqual(self.year((0, 0), ("other", 100, 50), ("other", -50, None))[::2], ([50, 0], (50, 0, 0, 0)))
        self.assertEqual(self.year((0, 0), ("other", 100, 80), ("other", -50, None))[::2], ([20, 0], (20, 0, 0, 30)))

    def test_a_later_loss_brings_back_the_tax_on_the_rest_of_the_gain(self):
        """As it does without an entry: a year is one whole."""
        self.assertEqual(
            self.year((0, 0), ("other", 100, 0), ("other", -30, None), ("other", -90, None)),
            ([100, -30, -70], [(0, 0), (0, 0), (0, 20)], (0, 0, 20, 0)),
        )
        # a loss on company shares only that on a gain on such shares
        self.assertEqual(
            self.year((0, 0), ("other", 100, 0), ("company", 40, 0), ("company", -60, None)),
            ([100, 40, -40], [(0, 0), (0, 0), (20, 0)], (100, 20, 0, 0)),
        )

    def test_in_a_tax_return_the_losses_of_the_year_are_there_from_the_start(self):
        self.assertEqual(
            self.year((0, 0), ("other", -50, None), ("other", 100, 20), ("other", 10, None), is_abroad=True),
            ([0, 80, 0], [(0, 50), (0, 30), (0, 20)], (80, 0, 20, 0)),
        )

    def test_the_pots_after_each_step_follow_the_steps(self):
        """A pot changes by what its step puts in or takes, also if something is entered for a later step."""
        self.assertEqual(
            self.year((0, 0), ("other", -420, None), ("other", 560, 300), ("other", -50, None))[1],
            [(0, 420), (0, 120), (0, 120)],
        )
        # entered for a gain before its loss comes: no pot is below zero, and the loss first makes up for it
        self.assertEqual(
            self.year((0, 0), ("other", 100, 60), ("other", -90, None))[1:], ([(0, 0), (0, 0)], (10, 0, 0, 0))
        )

        chance = random.Random(8)
        cases = []
        for _ in range(400):
            events = [
                {"isCompanyShare": chance.random() < 0.5, "taxable": chance.randint(-60, 60)}
                for _ in range(chance.randint(1, 7))
            ]
            is_abroad = chance.random() < 0.5
            if is_abroad:
                events.sort(key=lambda event: event["taxable"] >= 0)
            cases.append((YearTest.amounts(chance, 0), events, is_abroad))
        entered = []
        calculated = run(*(("ppTaxLossPots", "yearOf", case) for case in cases))
        for (carried, events, is_abroad), year in zip(cases, calculated):
            # never more than the losses covered of a gain when it came: there are losses for all that is entered
            entered.append((carried, [
                {**event, "entered": chance.randint(0, event["taxable"] - step["taxed"])}
                if event["taxable"] > 0 and chance.random() < 0.6 else event
                for event, step in zip(events, year["steps"])
            ], is_abroad))  # fmt: skip

        for case, year in zip(entered, run(*(("ppTaxLossPots", "yearOf", case) for case in entered))):
            before = sum(case[0].values())
            for step in year["steps"]:
                self.assertAlmostEqual(step["company"] + step["other"], before + step["change"], places=6, msg=case)
                before += step["change"]
            self.assertEqual((step["company"], step["other"], 0), (year["company"], year["other"], year["overused"]))

    def test_what_is_calculated_can_be_entered_and_the_year_stays_the_same(self):
        chance = random.Random(11)
        cases = []
        for _ in range(1500):
            events = [
                {"isCompanyShare": chance.random() < 0.5, "taxable": chance.randint(-60, 60)}
                for _ in range(chance.randint(1, 7))
            ]
            is_abroad = chance.random() < 0.5
            if is_abroad:
                # as yearsOf() puts them
                events.sort(key=lambda event: event["taxable"] >= 0)
            cases.append((YearTest.amounts(chance, 0), events, is_abroad))

        calculated = run(*(("ppTaxLossPots", "yearOf", case) for case in cases))
        entered = []
        for (carried, events, is_abroad), year in zip(cases, calculated):
            gains = [place for place, event in enumerate(events) if event["taxable"] > 0]
            # for all gains, or for one of them
            chosen = gains if chance.random() < 0.5 else gains[:1]
            entered.append((carried, [
                {**event, "entered": event["taxable"] - year["steps"][place]["taxed"]} if place in chosen else event
                for place, event in enumerate(events)
            ], is_abroad))  # fmt: skip

        same_lines = 0
        again = run(*(("ppTaxLossPots", "yearOf", case) for case in entered))
        for case, before, after in zip(entered, calculated, again):
            for name in ("taxed", "company", "other"):
                self.assertAlmostEqual(after[name], before[name], places=6, msg=(name, case))
            self.assertAlmostEqual(after["overused"], 0, places=6, msg=case)
            self.assertAlmostEqual(sum(step["taxed"] for step in after["steps"]), after["taxed"], places=6)
            taxed = [[round(step["taxed"], 6) for step in year["steps"]] for year in (before, after)]
            same_lines += taxed[0] == taxed[1]
            if case[2]:
                # no loss comes after a gain
                self.assertEqual(taxed[0], taxed[1], case)
        # with a bank in Germany a loss first makes up for what is entered, and then brings back tax: which loss
        # of a year brings back how much can differ, but not what the year comes to
        self.assertGreater(same_lines, 1450)
        self.assertLess(same_lines, 1500)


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
