"""What the Sale Optimizer calculates in the page: the scripts of ``calculating/optimizer/``, run outside of it.

They need ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import itertools
import random
import unittest

from support import run

from page_scripts import needs_engine

TAX_RATE = 0.26375


def security(price, *tranches, is_company_share=False, taxed_part=1):
    """A security with its price now and its tranches, each as (shares, buy price) or (shares, buy price, deducted)."""
    return {
        "price": price,
        "isCompanyShare": is_company_share,
        "taxedPart": taxed_part,
        "tranches": [
            {"shares": shares, "buyPrice": bought, "deducted": deducted[0] if deducted else 0}
            for shares, bought, *deducted in tranches
        ],
    }


def company(price, *tranches):
    """The same for a share of a company, whose losses lower only gains on such shares."""
    return security(price, *tranches, is_company_share=True)


def year(company=0, other=0, company_losses=0, other_losses=0, order=0, is_abroad=False):
    """What the bank taxed in the year of the sale before it.

    :param company: the gains on shares of companies, less the losses on them; the others are in "other"
    :param company_losses: in the pot for stocks at the start of the year; those of the other pot are in "other_losses"
    :param order: the exemption order for the whole year
    """
    return {
        "carried": {"company": company_losses, "other": other_losses},
        "gains": {"company": company, "other": other},
        "order": order,
        "isAbroad": is_abroad,
    }


NOTHING_BEFORE = year()


@needs_engine
class PageCalculationTest(unittest.TestCase):
    """What the tests below have in common: all of them are skipped without an engine."""


class SaleTest(PageCalculationTest):
    """What a sale brings, whichever shares were chosen."""

    def sale(self, positions, shares, before=NOTHING_BEFORE):
        return run(("ppTaxSale", "saleOf", (positions, shares, TAX_RATE, before)))[0]

    def assert_losses(self, sale, company, other):
        """What is in the loss pots after the sale."""
        self.assertAlmostEqual(sale["company"], company)
        self.assertAlmostEqual(sale["other"], other)

    def test_takes_the_oldest_shares_first(self):
        sale = self.sale([security(161, (3, 120), (8, 90), (4, 130))], [5])
        (position,) = sale["positions"]

        self.assertEqual([part["sold"] for part in position["parts"]], [3, 2, 0])
        self.assertEqual([part["left"] for part in position["parts"]], [0, 6, 4])
        self.assertEqual([part["gain"] for part in position["parts"]], [123, 142, 0])
        self.assertEqual((position["sold"], position["left"]), (5, 10))
        self.assertEqual((sale["proceeds"], sale["gain"]), (805, 265))
        self.assert_losses(sale, 0, 0)
        self.assertAlmostEqual(sale["tax"], 69.89, places=2)
        self.assertAlmostEqual(sale["paidOut"], 735.11, places=2)

    def test_the_loss_of_one_security_lowers_the_tax_on_the_gain_of_another(self):
        sale = self.sale([security(100, (1, 180)), security(50, (4, 20))], [1, 4])

        self.assertEqual((sale["proceeds"], sale["gain"]), (300, 40))
        self.assertAlmostEqual(sale["tax"], 40 * TAX_RATE)
        self.assert_losses(sale, 0, 0)

    def test_a_loss_as_a_whole_costs_no_tax_and_brings_nothing_back(self):
        sale = self.sale([security(100, (1, 180)), security(50, (4, 40))], [1, 4])

        self.assertEqual((sale["gain"], sale["tax"], sale["paidOut"]), (-40, 0, 300))
        self.assert_losses(sale, 0, 40)

    def test_a_loss_on_company_shares_lowers_only_gains_on_company_shares(self):
        # a loss of 80 on a share of a company, a gain of 120 on a fund
        apart = self.sale([company(100, (1, 180)), security(50, (4, 20))], [1, 4])
        self.assertEqual(apart["gain"], 40)
        self.assert_losses(apart, 80, 0)
        self.assertAlmostEqual(apart["tax"], 120 * TAX_RATE)
        self.assertAlmostEqual(apart["paidOut"], 300 - 120 * TAX_RATE)

        # the other way round the loss counts, and so it does among shares of companies
        for positions in (
            [security(100, (1, 180)), company(50, (4, 20))],
            [company(100, (1, 180)), company(50, (4, 20))],
        ):
            together = self.sale(positions, [1, 4])
            self.assertEqual(together["gain"], 40)
            self.assert_losses(together, 0, 0)
            self.assertAlmostEqual(together["tax"], 40 * TAX_RATE)

    def test_only_a_part_of_the_gain_on_a_fund_counts_for_the_tax(self):
        # two funds with 30 % free of tax: a gain of 100 and a loss of 40
        fund = self.sale([security(50, (4, 25), taxed_part=0.7), security(10, (4, 20), taxed_part=0.7)], [4, 4])

        self.assertEqual(fund["gain"], 60)
        self.assert_losses(fund, 0, 0)
        self.assertAlmostEqual(fund["taxable"], 42)
        self.assertAlmostEqual(fund["tax"], 42 * TAX_RATE)
        self.assertAlmostEqual([position["taxable"] for position in fund["positions"]][1], -28)

        # as much of a loss that is left is of no use as would have counted
        alone = self.sale([security(10, (4, 20), taxed_part=0.7)], [4])
        self.assertEqual((alone["gain"], alone["tax"]), (-40, 0))
        self.assert_losses(alone, 0, 28)

    def test_what_was_taxed_before_is_deducted_from_the_gain(self):
        # 30 shares of the example in docs/vorabpauschale.md, with a Vorabpauschale of 1.4131 per share
        sale = self.sale([security(140, (40, 100, 1.4131), (50, 108, 0.5653), taxed_part=0.7)], [30])
        (first, second) = sale["positions"][0]["parts"]

        self.assertAlmostEqual(sale["deducted"], 42.393)
        self.assertAlmostEqual(sale["gain"], 1157.607)
        self.assertAlmostEqual(sale["tax"], 213.72, places=2)
        self.assertEqual((first["deducted"], second["deducted"]), (sale["deducted"], 0))

    def test_more_shares_than_held_sells_all(self):
        sale = self.sale([security(10, (1, 10), (2.5, 10))], [99])

        self.assertEqual((sale["positions"][0]["sold"], sale["positions"][0]["left"], sale["proceeds"]), (3.5, 0, 35))

    def test_the_losses_in_the_pots_lower_the_tax(self):
        # a gain of 80 on a fund, and one of 30 on a share of a company
        positions = [security(50, (4, 30)), company(100, (1, 70))]
        sale = self.sale(positions, [4, 1], year(company_losses=50, other_losses=20))
        # those on company shares are of no use for the fund: 20 of them stay
        self.assertAlmostEqual(sale["tax"], 60 * TAX_RATE)
        self.assert_losses(sale, 20, 0)
        self.assertEqual((sale["taxable"], sale["taxed"]), (110, 60))

    def test_a_loss_brings_back_tax_of_the_same_year(self):
        loss = [security(100, (1, 180))]
        sale = self.sale(loss, [1], year(other=100))
        # it is no tax below zero, and nothing that is paid out with the sale
        self.assertEqual((sale["tax"], sale["paidOut"], sale["taxed"]), (0, 100, -80))
        self.assertAlmostEqual(sale["refund"], 80 * TAX_RATE)
        self.assert_losses(sale, 0, 0)

        # not more than was taxed: the exemption order had covered 70 of it, and 50 of them are free again
        sale = self.sale(loss, [1], year(other=100, order=70))
        self.assertAlmostEqual(sale["refund"], 30 * TAX_RATE)
        self.assertEqual((sale["exempted"], sale["order"]), (-50, 50))

    def test_the_exemption_order_covers_what_the_losses_leave_of_a_gain(self):
        gain = [security(100, (10, 60))]
        sale = self.sale(gain, [10], year(other_losses=50, order=200))
        self.assertEqual((sale["taxable"], sale["exempted"], sale["taxed"], sale["order"]), (400, 200, 150, 0))
        self.assertAlmostEqual(sale["tax"], 150 * TAX_RATE)

        # there is more of it than is needed
        sale = self.sale(gain, [10], year(order=1000))
        self.assertEqual((sale["exempted"], sale["tax"], sale["paidOut"], sale["order"]), (400, 0, 1000, 600))
        # 900 of it were used before
        sale = self.sale(gain, [10], year(other=900, order=1000))
        self.assertEqual((sale["exempted"], sale["taxed"], sale["order"]), (100, 300, 0))

    def test_a_loss_gives_the_exemption_order_back(self):
        # no. 230 of the letter of the Federal Ministry of Finance of 14 May 2025: accrued interest that was paid,
        # interest, and the loss on a bond, with 1,000 to be exempted
        def left(other, shares):
            sale = self.sale([security(50, (10, 100))], [shares], year(other=other, order=1000))
            self.assertEqual((sale["tax"], sale["refund"]), (0, 0))
            return sale["order"]

        self.assertEqual((left(-100, 0), left(-100 + 900, 0), left(-100 + 900, 10)), (1000, 200, 700))

    def test_nothing_comes_back_with_a_gain(self):
        sale = self.sale([security(100, (1, 60))], [1], year(other=100))
        self.assertEqual(sale["refund"], 0)
        self.assertAlmostEqual(sale["tax"], 40 * TAX_RATE)
        self.assertAlmostEqual(sale["paidOut"], 100 - 40 * TAX_RATE)

    def test_a_loss_of_the_same_year_lowers_the_tax(self):
        sale = self.sale([company(100, (1, 0))], [1], year(company=-60))
        self.assertAlmostEqual(sale["tax"], 40 * TAX_RATE)
        self.assert_losses(sale, 0, 0)

    def test_which_losses_are_left_depends_on_the_bank(self):
        # a gain of 80 on a stock, after other losses of 100 in the same year and stock losses of 50 before it
        gain = [company(100, (1, 20))]
        self.assert_losses(self.sale(gain, [1], year(other=-100, company_losses=50)), 0, 70)
        # a tax return sets off the year itself first
        self.assert_losses(self.sale(gain, [1], year(other=-100, company_losses=50, is_abroad=True)), 50, 20)


class BestSaleTest(PageCalculationTest):
    """The best sale in cases that can be worked out by hand."""

    def assert_best(self, positions, cash, expected, tax_rate=0.25, before=NOTHING_BEFORE):
        (shares,) = run(("ppTaxBestSale", "bestShares", (positions, cash, tax_rate, before)))

        self.assertEqual(len(shares), len(expected))
        for found, wanted in zip(shares, expected):
            self.assertAlmostEqual(found, wanted, places=6)

    def test_tax_cannot_be_avoided(self):
        # 10 shares with a gain of 10 each pay out 975, one with a gain of 80 pays out 80
        self.assert_best([security(100, (10, 20)), security(100, (10, 90))], 1055, [1, 10])

    def test_gain_and_loss_cancel_each_other_out(self):
        # 2 shares with a loss of 100 each, 4 with a gain of 50 each
        self.assert_best([security(100, (10, 200)), security(100, (10, 50))], 600, [2, 4])

    def test_everything_is_a_loss(self):
        # as little of it as possible: 5 shares with a loss of 10 each
        self.assert_best([security(100, (10, 200)), security(100, (10, 110))], 500, [0, 5])

    def test_a_loss_behind_a_gain(self):
        # The first share of the first security has a gain of 90, the next ones a loss of 100 each. Always
        # taking the shares with the smallest gain would sell 3 of the second security, and cost tax.
        positions = [security(100, (1, 10), (10, 200)), security(100, (10, 90))]
        self.assert_best(positions, 300, [2, 1])

    def test_without_a_tax_the_order_is_the_same(self):
        self.assert_best([security(100, (10, 20)), security(100, (10, 90))], 1100, [1, 10], tax_rate=0)

    def test_everything_must_be_sold(self):
        self.assert_best([security(100, (10, 200)), security(100, (2, 100), (3, 110))], 1500, [10, 5])

    def test_more_cash_than_all_shares_bring(self):
        positions = [security(100, (10, 60))]
        # 1000 less a tax of 100
        enough, too_much, far_too_much = run(
            *(("ppTaxBestSale", "bestShares", (positions, cash, 0.25, NOTHING_BEFORE)) for cash in (900, 900.01, 5000))
        )

        self.assertAlmostEqual(enough[0], 10)
        self.assertIsNone(too_much)
        self.assertIsNone(far_too_much)

    def test_a_loss_on_company_shares_lowers_no_other_gain(self):
        # 4 shares of the fund would be taxed all the same: only the loss is sold, although it lowers no tax
        positions = [company(100, (10, 200)), security(100, (10, 50))]
        self.assert_best(positions, 600, [6, 0])

    def test_a_loss_on_company_shares_lowers_the_gain_on_others(self):
        self.assert_best([company(100, (10, 200)), company(100, (10, 50))], 600, [2, 4])

    def test_any_other_loss_lowers_the_gain_on_company_shares(self):
        self.assert_best([security(100, (10, 200)), company(100, (10, 50))], 600, [2, 4])

    def test_the_tax_free_part_of_a_fund_decides_what_is_sold(self):
        # the gain of 60 on a share of the fund counts with 42, that of 50 on the other security in full
        positions = [security(100, (10, 50)), security(100, (10, 40), taxed_part=0.7)]
        self.assert_best(positions, 895, [0, 10])
        # nothing of it is free of tax: the smaller gain is the better one
        self.assert_best([security(100, (10, 50)), security(100, (10, 40))], 875, [10, 0])

    def test_what_pays_the_tax_is_the_cheapest_too(self):
        # the last 10 shares bring 1000, of which 100 are the tax; the rest comes from the second security
        positions = [security(100, (10, 40)), security(100, (10, 50)), security(100, (10, 60))]
        self.assert_best(positions, 1000, [0, 100 / 87.5, 10])

    def test_what_is_deducted_decides_what_is_sold(self):
        # bought cheaper, but 20 of the gain was taxed before
        positions = [security(100, (10, 50)), security(100, (10, 40, 20))]
        self.assert_best(positions, 900, [0, 10])

    def test_a_loss_on_company_shares_is_sold_first_if_tax_is_due(self):
        # 10 x 100 with a loss, and 1 share of the fund with a gain of 80, which is taxed
        positions = [company(100, (10, 150)), security(100, (10, 20))]
        self.assert_best(positions, 1080, [10, 1])

    def test_the_losses_in_the_pots_decide_what_is_sold(self):
        # a gain of 50 on a share of a company, or one of 20 on a share of the fund
        positions = [company(100, (10, 50)), security(100, (10, 80))]
        self.assert_best(positions, 190, [0, 2])
        # losses on company shares are there: they make its gain the cheaper one
        self.assert_best(positions, 200, [2, 0], before=year(company_losses=100))
        # the other losses lower both gains: as many of them as possible are used
        self.assert_best(positions, 200, [2, 0], before=year(other_losses=100))

    def test_an_exemption_order_is_used_before_it_is_gone(self):
        # a gain of 50 on a share of a company, or one of 20 on a share of the fund
        positions = [company(100, (10, 50)), security(100, (10, 80))]
        self.assert_best(positions, 200, [2, 0], before=year(order=100))
        # it was used up before: the smaller gain costs less
        self.assert_best(positions, 190, [0, 2], before=year(other=100, order=100))
        # it covers the two smaller gains, and not the two larger ones
        self.assert_best(positions, 200, [0, 2], before=year(order=40))

    def test_what_was_taxed_in_the_year_decides_what_is_sold(self):
        # no loss is of use at first; then it brings back 25 of the tax paid before, which are no cash
        positions = [security(100, (10, 200)), security(100, (10, 100))]
        self.assert_best(positions, 100, [0, 1])
        self.assert_best(positions, 100, [1, 0], before=year(other=1000))
        # more than was taxed cannot come back: the second share has no loss that would be left
        self.assert_best(positions, 200, [1, 1], before=year(other=100))
        # an exemption order covered all of it: nothing comes back
        self.assert_best(positions, 100, [0, 1], before=year(other=1000, order=1000))


class SearchTest(PageCalculationTest):
    """The search the best sale is found with, here for the smallest of some figures."""

    def test_finds_the_smallest_without_looking_everywhere(self):
        chance = random.Random(4)
        lists = [chance.sample(range(10000), 200) for _ in range(20)]
        # of 399 groups; what is known of a group is right, or it is right by 300 only
        for doubt, most_looks in ((0, 17), (300, 150)):
            for figures, found in zip(lists, run(*(("ppTaxCalls", "ofSearch", (one, doubt)) for one in lists))):
                self.assertEqual((found["cost"], figures[found["result"]]), (min(figures), min(figures)))
                self.assertLessEqual(found["looks"], most_looks)

    def test_ends_with_the_best_so_far(self):
        # next to nothing is known of a group: each of the 5999 could have a smaller one
        figures = list(range(3000, 0, -1))
        (found,) = run(("ppTaxCalls", "ofSearch", (figures, 5000)))
        self.assertLess(found["looks"], 4100)
        self.assertLess(found["cost"], figures[0])


class WholeSharesTest(PageCalculationTest):
    def whole(self, positions, shares, cash):
        return run(("ppTaxWholeShares", "wholeShares", (positions, shares, cash, 0.25, NOTHING_BEFORE)))[0]

    def test_rounded_up_so_that_the_cash_is_reached(self):
        self.assertEqual(self.whole([security(100, (10, 100))], [2.01], 201), [3])
        # what the arithmetic leaves is no share: 3 x 0.7 is a little less than 2.1 there
        self.assertEqual(self.whole([security(0.7, (10, 0.7))], [3.0000000001], 2.1), [3])

    def test_shares_that_are_not_needed_stay_the_most_expensive_first(self):
        # rounded up: 2 x 100 + 6 x 10 = 260, and 210 is enough
        positions = [security(10, (10, 10)), security(100, (10, 100))]
        self.assertEqual(self.whole(positions, [5.2, 1.5], 202), [1, 2])

        # rounded up: 2 x 100 + 10 x 10 = 300, and one of the expensive ones is enough
        self.assertEqual(self.whole(positions, [9.1, 1.09], 200), [10, 1])
        # in whatever order the securities are
        self.assertEqual(self.whole(positions[::-1], [1.09, 9.1], 200), [1, 10])
        # not a single one of them is needed
        self.assertEqual(self.whole(positions, [9.5, 0.05], 100), [10, 0])

    def test_the_tax_is_paid_out_of_what_they_bring(self):
        # 100 are gained with each share, and a quarter of that is the tax: 5 shares bring 500 and leave 375
        self.assertEqual(self.whole([security(100, (10, 0))], [4.9], 367), [5])

    def test_a_complete_sale_takes_the_part_of_a_share_too(self):
        self.assertEqual(self.whole([security(100, (2.5, 100))], [2.2], 220), [2.5])
        # not needed: a whole number is enough
        self.assertEqual(self.whole([security(100, (2.5, 100))], [1.9], 190), [2])


class EverySaleTest(PageCalculationTest):
    """The best sale of accounts made up by chance, against a comparison of every sale that can be the best."""

    ACCOUNTS = 120
    # of the search, for each of its two steps, and what the arithmetic may leave
    PRECISION = 0.005
    ROUNDING = 1e-5

    def test_no_sale_is_better(self):
        chance = random.Random(1)
        accounts = [account(chance) for _ in range(self.ACCOUNTS)]
        found = run(*(("ppTaxBestSale", "bestShares", arguments) for arguments in accounts))
        kinds = {"not enough": 0, "tax": 0, "tax and loss": 0, "loss": 0, "neither": 0}
        brought_back = order_left = 0

        for (positions, cash, tax_rate, before), shares in zip(accounts, found):
            with self.subTest(positions=positions, cash=cash, tax_rate=tax_rate, before=before):
                best = best_of(positions, cash, tax_rate, before)
                if best is None:
                    kinds["not enough"] += 1
                    self.assertIsNone(shares)
                    continue

                has_tax, has_loss = (figure > self.PRECISION for figure in best)
                kinds[("tax and loss" if has_loss else "tax") if has_tax else "loss" if has_loss else "neither"] += 1

                sold_for, taxed, loss = brought(positions, shares, before)
                taxed_before = brought(positions, [0] * len(positions), before)[1]
                more_taxed = taxed - taxed_before
                brought_back += more_taxed < -self.PRECISION
                order_left += before["order"] > 0 and taxed_before == 0
                # what comes back is no cash
                self.assertAlmostEqual(sold_for - max(0, more_taxed) * tax_rate, cash, delta=self.PRECISION)
                self.assertAlmostEqual(taxed, best[0], delta=self.PRECISION + self.ROUNDING)
                self.assertAlmostEqual(loss, best[1], delta=2 * self.PRECISION + self.ROUNDING)
                self.assertEqual(nearly_complete(positions, shares), [])

        # each kind was among them
        self.assertGreater(min(kinds.values()), 1, kinds)
        self.assertGreater(brought_back, 5)
        self.assertGreater(order_left, 5)

    def test_the_oldest_shares_are_always_sold_first(self):
        chance = random.Random(3)
        accounts = [account(chance) for _ in range(self.ACCOUNTS)]
        found = run(*(("ppTaxBestSale", "bestShares", arguments) for arguments in accounts))
        chosen = [
            (positions, shares, rate, before)
            for (positions, _, rate, before), shares in zip(accounts, found) if shares
        ]
        in_part = 0

        for sale in run(*(("ppTaxSale", "saleOf", arguments) for arguments in chosen)):
            for position in sale["positions"]:
                for older, newer in zip(position["parts"], position["parts"][1:]):
                    in_part += older["left"] > 0
                    self.assertFalse(newer["sold"] > 0 and older["left"] > 0, position)

        # there were tranches behind one that was not sold completely
        self.assertGreater(in_part, self.ACCOUNTS // 4)

    def test_a_large_account(self):
        chance = random.Random(2)
        positions = [
            security(
                round(chance.uniform(5, 400), 2),
                *((round(chance.uniform(0.5, 30), 3), round(chance.uniform(5, 400), 2)) for _ in range(60)),
                is_company_share=chance.random() < 0.5
            )
            for _ in range(80)
        ]
        (shares,) = run(("ppTaxBestSale", "bestShares", (positions, 250000, TAX_RATE, NOTHING_BEFORE)))
        sold_for, taxed, _ = brought(positions, shares, NOTHING_BEFORE)

        self.assertAlmostEqual(sold_for - taxed * TAX_RATE, 250000, delta=self.PRECISION)


def account(chance):
    """The arguments of ``bestShares``: a few securities, cash up to a little more than they bring, and the year."""
    positions = []
    for _ in range(chance.randint(1, 3)):
        price = chance.choice([0.5, 1.25, 5, 20, 75, 300])
        # half of them: a fund, of whose gain a part is free of tax and another part was taxed before
        is_fund = chance.random() < 0.5
        tranches = [
            (
                chance.randint(1, 30),
                round(price * chance.uniform(0.3, 2), 2),
                round(price * chance.uniform(0, 0.2), 3) if is_fund else 0,
            )
            for _ in range(chance.randint(1, 3))
        ]
        taxed_part = chance.choice([0.2, 0.4, 0.7, 0.85]) if is_fund else 1
        positions.append(
            security(
                price, *tranches, is_company_share=not is_fund and chance.random() < 0.7, taxed_part=taxed_part
            )
        )

    everything = sum(tranche["shares"] * held["price"] for held in positions for tranche in held["tranches"])

    def amount(low):
        """Mostly nothing: then only the sale itself decides."""
        return round(everything * chance.uniform(low, 0.3), 2) if chance.random() < 0.3 else 0

    before = year(amount(-0.3), amount(-0.3), amount(0), amount(0), amount(0))
    return positions, round(everything * chance.uniform(0.02, 1.02), 2), chance.choice([0, 0.26375, 0.5]), before


def left_before(before):
    """What the year before the sale leaves for its gains: below zero for losses and for an exemption order."""
    gains, carried = before["gains"], before["carried"]
    return gains["company"] - carried["company"], gains["other"] - carried["other"] - before["order"]


def taxable_of(held, tranche):
    """What counts for the tax of the gain on one share."""
    return (held["price"] - tranche["buyPrice"] - tranche["deducted"]) * held["taxedPart"]


def brought(positions, shares, before):
    """What the shares are sold for, the gain that is taxed in the whole year, and the loss that lowers no tax."""
    sold_for = 0.0
    gains = dict(zip((True, False), left_before(before)))
    for held, number in zip(positions, shares):
        sold_for += number * held["price"]
        for tranche in held["tranches"]:
            taken = min(tranche["shares"], number)
            number -= taken
            gains[held["isCompanyShare"]] += taken * taxable_of(held, tranche)

    taxed = max(0.0, gains[False] + max(0.0, gains[True]))
    return sold_for, taxed, taxed - gains[False] - gains[True]


def nearly_complete(positions, shares):
    """What is sold of a security if it ends next to the end of a tranche, but not there: 5.99999992 of 6."""
    ends = (itertools.accumulate((tranche["shares"] for tranche in held["tranches"]), initial=0) for held in positions)
    return [
        number
        for held, number, all_ends in zip(positions, shares, ends)
        for end in all_ends
        if 1e-9 < abs(number - end) * held["price"] < 5e-5
    ]


def best_of(positions, cash, tax_rate, before):
    """The smallest gain that has to be taxed, and the smallest unused loss with it. None if there is no such sale.

    Within one tranche of each security everything is a straight line. For each choice of tranches the best sale
    is therefore at a corner of what is allowed: where as many of its limits are reached as there are unknowns.
    The unknowns are the money each security is sold for, and the gain that is taxed.
    """
    count = len(positions)
    left = left_before(before)
    problems = [_limits(positions, pieces, left) for pieces in itertools.product(*map(_pieces, positions))]
    taxed_before = max(0.0, left[1] + max(0.0, left[0]))
    nothing_sold = [0.0] * count
    # what is left after tax is the cash. If no more is taxed than before the sale, there is no tax on it
    kinds = [
        ([1.0] * count + [0.0, cash], nothing_sold + [1.0, taxed_before]),
        ([1.0] * count + [-tax_rate, cash - tax_rate * taxed_before], nothing_sold + [-1.0, -taxed_before]),
    ]
    cases = [(limits + [limit], gain, paid_out) for limits, gain in problems for paid_out, limit in kinds]

    taxed = [corner[count] for limits, _, paid_out in cases for corner in _corners(limits, paid_out)]
    if not taxed:
        return None

    least = min(taxed)
    no_more = nothing_sold + [1.0, least + 1e-9]
    losses = [
        corner[count] - gain[-1] - sum(slope * amount for slope, amount in zip(gain, corner[:count]))
        for limits, gain, paid_out in cases
        for corner in _corners(limits + [no_more], paid_out)
    ]
    return least, min(losses)


def _pieces(held):
    """Of each tranche: the money before and after it, and its gain as "start + slope x money"."""
    pieces, money, gain = [], 0.0, 0.0
    for tranche in held["tranches"]:
        end = money + tranche["shares"] * held["price"]
        slope = taxable_of(held, tranche) / held["price"]
        pieces.append((money, end, gain - slope * money, slope))
        money, gain = end, gain + slope * (end - money)
    return pieces


def _limits(positions, pieces, left):
    """Each limit as the factors of the unknowns and what their sum may be at most; and the gain as a whole.

    :param left: of ``left_before``
    """
    count = len(positions)
    limits = []
    for index, (low, high, _, _) in enumerate(pieces):
        only = [float(index == other) for other in range(count)] + [0.0]
        limits += [only + [high], [-factor for factor in only] + [-low]]

    def gain(counts, begin):
        slopes = [slope if counts(held) else 0.0 for held, (_, _, _, slope) in zip(positions, pieces)]
        return slopes, begin + sum(start for held, (_, _, start, _) in zip(positions, pieces) if counts(held))

    on_all_but_company_shares = gain(lambda held: not held["isCompanyShare"], left[1])
    on_all = gain(lambda held: True, sum(left))

    # what is taxed is no less than nothing, than the gain on all but company shares, and than the gain on all
    limits.append([0.0] * count + [-1.0, 0.0])
    for slopes, start in (on_all_but_company_shares, on_all):
        limits.append(slopes + [-1.0, -start])

    slopes, start = on_all
    return limits, slopes + [start]


def _corners(limits, equation):
    """Every point at which the equation is true, no limit is exceeded, and enough of them are reached."""
    unknowns = len(equation) - 1
    for reached in itertools.combinations(limits, unknowns - 1):
        point = _solution([equation, *reached])
        if point and all(sum(f * x for f, x in zip(limit, point)) <= limit[-1] + 1e-7 for limit in limits):
            yield point


def _solution(equations):
    """Of as many linear equations as unknowns. None if there is not exactly one."""
    rows = [list(equation) for equation in equations]
    for column in range(len(rows)):
        pivot = max(range(column, len(rows)), key=lambda index: abs(rows[index][column]))
        if abs(rows[pivot][column]) < 1e-9:
            return None
        rows[column], rows[pivot] = rows[pivot], rows[column]
        for index, row in enumerate(rows):
            if index != column and row[column]:
                factor = row[column] / rows[column][column]
                rows[index] = [value - factor * other for value, other in zip(row, rows[column])]
    return [row[-1] / row[column] for column, row in enumerate(rows)]


if __name__ == "__main__":
    unittest.main()
