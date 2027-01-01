"""What is calculated in the page: the scripts of ``parsing/`` and ``calculating/``, run outside of it.

They need ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped. The best sale has tests of its own.
"""

import unittest
from decimal import Decimal

from support import run, tax_on

from page_scripts import needs_engine

# the flat tax, and the solidarity surcharge as a part of it
RATES = {"flat": 0.25, "surcharge": 0.055}
# both in one: for what is estimated
TAX_RATE = 0.26375

TYPES = {
    "equity": {"taxFree": 0.3, "isCompanyShare": False},
    "mixed": {"taxFree": 0.15, "isCompanyShare": False},
    "other": {"taxFree": 0, "isCompanyShare": False},
    "company_share": {"taxFree": None, "isCompanyShare": True},
}


def row(row_id, lump_sum=100.0, shares=10.0, is_preliminary=False):
    """:param row_id: "<year>/<securities account>/<security>" """
    year, portfolio, security = row_id.split("/")
    return {
        "id": row_id,
        "year": int(year),
        "receivedIn": int(year) + 1,
        "returnPaidIn": int(year) + 2,
        "day": "%d-01-02" % (int(year) + 1),
        "portfolio": portfolio,
        "security": security,
        "lumpSum": lump_sum,
        "countedShares": shares,
        "isPreliminary": is_preliminary,
    }


def payment(name, amount, *rows, account="A", is_named=True, is_in_time=True, obstacle=None, says_something=True):
    """:param rows: what it says itself that it was paid for"""
    said = {"isNamed": is_named, "isInTime": is_in_time, "year": 2024, "rows": list(rows), "obstacle": obstacle}
    return {"id": name, "account": account, "amount": amount, "assignment": said if says_something else None}


def lot(shares, cost, *years, running=None, earlier=0, under_way=(), is_old=False):
    """:param years: each the place of a row and the months that count; the running one is apart"""
    return {
        "shares": shares,
        "cost": cost,
        "years": [list(year) for year in years],
        "running": running,
        "earlier": earlier,
        "underWay": list(under_way),
        "isOld": is_old,
    }


def income(year, portfolio, amount, security=None, booked=0.0):
    """
    :param security: of a dividend or a distribution; None for interest
    :param booked: the tax the bank took with it
    """
    day = "%d-07-01" % year
    return {
        "year": year, "day": day, "portfolio": portfolio, "security": security, "amount": amount, "booked": booked,
    }  # fmt: skip


def data(
    rows=(), payments=(), positions=(), sales=(), income=(), arrivals=(), departures=(), booked=(), day="2026-06-01"
):
    """What Python writes into the page, as far as something is calculated with it.

    :param day: today
    """
    first_years = {}
    for one in (*rows, *sales, *income):
        first_years[one["portfolio"]] = min(one["year"], first_years.get(one["portfolio"], one["year"]))

    return {
        "day": day,
        "year": int(day[:4]),
        "taxRates": {"flatTax": 0.25, "surcharge": 0.055},
        "types": TYPES,
        "defaultType": "equity",
        "rows": list(rows),
        "payments": list(payments),
        "positions": list(positions),
        # each with the uuid of its transaction
        "sales": [{"id": "sale%d" % place, **one} for place, one in enumerate(sales)],
        "income": [{"id": "income%d" % place, **one} for place, one in enumerate(income)],
        "firstYears": first_years,
        "booked": list(booked),
        "arrivals": list(arrivals),
        "departures": list(departures),
    }


def year_of(bank, year):
    """A year of a bank. The last one is the next year, which every bank has for what is carried into it."""
    (found,) = [one for one in bank["years"] if one["year"] == year]
    return found


@needs_engine
class PageCalculationTest(unittest.TestCase):
    """What the tests below have in common: all of them are skipped without an engine."""

    def results(self, made, **entered):
        return run(("ppTaxResults", "calculate", (made, entered)))[0]

    def assert_figures(self, found, **expected):
        for name, value in expected.items():
            if isinstance(value, float):
                self.assertAlmostEqual(found[name], value, places=6, msg=name)
            else:
                self.assertEqual(found[name], value, name)


class LumpSumTest(PageCalculationTest):
    """What counts of a Vorabpauschale, and the tax on it."""

    ROW = "2024/P/S"
    # its virtual gain is made in the year after the one of the base rate
    BANK = "2025/P"

    def row(self, lump_sum=100.0, **entered):
        return self.results(data([row(self.ROW, lump_sum)]), **entered)["rows"][0]

    def test_the_type_decides_what_is_free_of_tax(self):
        self.assert_figures(self.row(), lumpSum=100, taxable=70, tax=18.46, counted=100, isFund=True, isEntered=False)
        self.assert_figures(self.row(fundTypes={"S": "mixed"}), taxable=85, tax=22.41)
        self.assert_figures(self.row(fundTypes={"S": "other"}), taxable=100, tax=26.37)
        # a type of another version of the plugin
        self.assert_figures(self.row(fundTypes={"S": "unknown"}), taxable=70)

    def test_a_security_that_is_no_fund_has_none(self):
        none = self.row(fundTypes={"S": "company_share"}, countedLumpSums={self.ROW: 5})
        self.assert_figures(none, lumpSum=None, tax=None, counted=0, isFund=False, status="noFund")

    def test_another_amount_or_none_can_count(self):
        self.assert_figures(self.row(countedLumpSums={self.ROW: 40}), lumpSum=40, taxable=28, tax=7.38, isEntered=True)
        self.assert_figures(self.row(countedLumpSums={self.ROW: 0}), lumpSum=0, tax=0, counted=0, isEntered=True)

    def test_the_calculated_amount_stays_beside_the_one_that_counts(self):
        """The tab lists both: the estimate, and what was entered in its place."""
        self.assert_figures(self.row(), estimated=100, estimatedTaxable=70, estimatedTax=18.46)
        self.assert_figures(self.row(), lumpSum=100, taxable=70, plainTax=18.46)
        self.assert_figures(self.row(33.335), estimated=33.34)
        none = self.row(countedLumpSums={self.ROW: 0})
        self.assert_figures(none, estimated=100, estimatedTaxable=70, estimatedTax=18.46)
        self.assert_figures(none, lumpSum=0, taxable=0, plainTax=0)
        # what is taxable was entered: 56.11 of an equity fund, kept as the amount it comes from
        taxable = self.row(countedLumpSums={self.ROW: 56.11 / 0.7})
        self.assert_figures(taxable, estimatedTaxable=70, lumpSum=80.16, taxable=56.11, plainTax=14.8)
        # or the tax on that: 14.80 is a flat tax of 14.03 with its surcharge, and 14.03 is a quarter of 56.12
        (of_tax,) = run(("ppTaxCents", "taxedBy", (14.8, RATES)))
        tax = self.row(countedLumpSums={self.ROW: of_tax / 0.7})
        self.assert_figures(tax, estimatedTax=18.46, lumpSum=80.17, taxable=56.12, plainTax=14.8)
        # nothing was calculated, or there is no Vorabpauschale on the security
        unknown = self.row(None, countedLumpSums={self.ROW: 40})
        self.assert_figures(unknown, estimated=None, estimatedTaxable=None, estimatedTax=None, lumpSum=40)
        self.assert_figures(self.row(fundTypes={"S": "company_share"}), estimated=None, plainTax=None)

        results = self.results(data([row(self.ROW), row("2024/P/T", 50)]), countedLumpSums={self.ROW: 40})
        for name in ("2024", "2024/P"):
            total = dict(results["years"], **results["accounts"])[name]
            # 63 are taxable of what counts
            self.assert_figures(total, estimated=150, estimatedTaxable=105, estimatedTax=27.69)
            self.assert_figures(total, lumpSum=90, taxable=63, plainTax=16.61)

    def test_what_was_typed_as_taxable_or_as_tax_comes_back_to_the_cent(self):
        """It is kept as the Vorabpauschale it comes from, which is not rounded."""
        typed = [cents / 100 for cents in range(1, 30000, 37)]
        made = data([row(self.ROW)])

        def found(taxable, figure):
            kept = [{"countedLumpSums": {self.ROW: amount / 0.7}} for amount in taxable]
            results = run(*(("ppTaxResults", "calculate", (made, entered)) for entered in kept))
            return [one["rows"][0][figure] for one in results]

        self.assertEqual(found(typed, "taxable"), typed)
        # a tax is that of a flat tax in cents with its surcharge; what no flat tax has becomes the next one below
        taxes = sorted({flat + flat * 55 // 1000 for flat in range(30000)})
        possible = [max(tax for tax in taxes if tax <= round(amount * 100)) / 100 for amount in typed]
        self.assertNotEqual(possible, typed)
        self.assertLess(max(amount - tax for amount, tax in zip(typed, possible)), 0.011)
        taxable = run(*(("ppTaxCents", "taxedBy", (amount, RATES)) for amount in typed))
        self.assertEqual(found(taxable, "plainTax"), possible)

    def test_its_tax_follows_from_what_counts(self):
        """No tax can be entered: what an earlier version kept as one counts for nothing."""
        without = self.results(data([row(self.ROW)]))

        self.assert_figures(without["rows"][0], tax=18.46, open=18.46, status="open")
        self.assertEqual(self.results(data([row(self.ROW)]), owedTaxes={self.ROW: 0}), without)
        self.assert_figures(self.row(countedLumpSums={self.ROW: 0}), tax=0, open=0, status="zero")

    def test_what_cannot_be_calculated_can_be_entered(self):
        self.assert_figures(self.row(None), lumpSum=None, tax=None, counted=0, status="unknown")
        self.assert_figures(self.row(None, countedLumpSums={self.ROW: 40}), lumpSum=40, tax=7.38, status="open")

    def test_an_exemption_order_lowers_the_tax_and_not_what_counts(self):
        def with_order(amount):
            return self.row(exemptionOrders={self.ROW: amount})

        self.assert_figures(with_order(50), exempted=50, losses=0, tax=5.27, counted=100, taxable=70)
        # not more of it than is taxable
        self.assert_figures(with_order(500), exempted=70, tax=0, counted=100)
        for nothing in (0, -5, "50", None):
            self.assert_figures(with_order(nothing), exempted=0, tax=18.46)

    def test_losses_lower_the_tax_before_the_exemption_order(self):
        pots = {self.BANK: {"other": 30}}
        self.assert_figures(self.row(lossPots=pots), losses=30, exempted=0, taxable=70, tax=10.55, counted=100)
        found = self.row(lossPots=pots, exemptionOrders={self.ROW: 15})
        self.assert_figures(found, losses=30, exempted=15, tax=6.59)
        # not more of it than they leave
        found = self.row(lossPots=pots, exemptionOrders={self.ROW: 50})
        self.assert_figures(found, losses=30, exempted=40, tax=0)

    def test_what_was_used_of_an_exemption_order_for_a_security_can_be_entered(self):
        rows = [row("2024/P/S"), row("2024/P/T"), row("2024/Q/S"), row("2025/P/S")]
        results = self.results(data(rows), exemptionOrders={"2024/P/T": 50})
        self.assertEqual([one["exempted"] for one in results["rows"]], [0, 50, 0, 0])
        self.assertEqual([one["tax"] for one in results["rows"]], [18.46, 5.27, 18.46, 18.46])
        # of the year in which their virtual gain is made
        self.assert_figures(results["taxedYears"]["events/2025"], exempted=50, tax=42.19, taxable=210)

        # of more than it needs nothing is left for another one
        results = self.results(data(rows), exemptionOrders={"2024/P/S": 500})
        self.assertEqual([one["exempted"] for one in results["rows"]], [70, 0, 0, 0])
        # with the tax return it is what of the allowance was used
        results = self.results(data(rows), exemptionOrders={"2024/P/S": 50}, abroad={"P": True})
        self.assert_figures(results["rows"][0], exempted=50, tax=5.27)

    def test_an_exemption_order_is_no_part_of_the_loss_pots(self):
        made = data([row(self.ROW)], day="2025-06-01")
        (bank,) = self.results(made, exemptionOrders={self.ROW: 50, self.BANK: 100})["banks"]
        year = year_of(bank, 2025)
        for one in (year, *year["steps"]):
            self.assert_figures(one, taxed=70, company=0, other=0)
        self.assert_figures(year["steps"][0], tax=18.46)

    def test_the_exemption_order_of_a_bank_is_used_in_the_order_in_which_it_taxes(self):
        """It is the one of the year of the virtual gain. What was used for a security is a part of it."""
        rows = [row("2024/P/S"), row("2024/P/T"), row("2024/Q/S"), row("2025/P/S")]

        def orders(abroad=(), **entered):
            """What is covered of each row, and what each bank has in a year."""
            made = data(rows, day="2025-06-01")
            results = self.results(made, exemptionOrders=entered, abroad={name: True for name in abroad})
            years = [year for bank in results["banks"] for year in bank["years"]]
            return [one["exempted"] for one in results["rows"]], {
                year["id"]: year["order"] for year in years if year["order"] != 0
            }

        # 70 of each are taxable
        self.assertEqual(orders(**{"2025/P": 100}), ([70, 30, 0, 0], {"2025/P": 100}))
        self.assertEqual(orders(**{"2025/P": 1000}), ([70, 70, 0, 0], {"2025/P": 1000}))
        # the rest of it is for the other one
        self.assertEqual(orders(**{"2025/P": 100, "2024/P/S": 30}), ([30, 70, 0, 0], {"2025/P": 100}))
        self.assertEqual(orders(**{"2025/P": 100, "2024/P/T": 60}), ([40, 60, 0, 0], {"2025/P": 100}))
        # what was used counts also without an order of the bank, but not more than is taxed
        self.assertEqual(orders(**{"2024/P/S": 30, "2024/P/T": 500}), ([30, 70, 0, 0], {}))
        # and also if it is more than the bank has: nothing is left for the other one
        self.assertEqual(orders(**{"2025/P": 50, "2024/P/S": 60}), ([60, 0, 0, 0], {"2025/P": 50}))
        # that of another bank, and of the next year
        self.assertEqual(orders(**{"2024/Q/S": 20, "2025/P/S": 10}), ([0, 0, 20, 10], {}))
        self.assertEqual(orders(**{"2026/P": 25, "2025/Q": 1}), ([0, 0, 1, 25], {"2025/Q": 1, "2026/P": 25}))
        # all banks abroad are in one tax return: their amounts are added up, and each of them has the sum
        together = {"2025/P": 100, "2025/Q": 100}
        self.assertEqual(orders("PQ", **{"2025/P": 40, "2025/Q": 60}), ([70, 30, 0, 0], together))
        # what one of them does not use is there for the other
        self.assertEqual(orders("PQ", **{"2025/Q": 100}), ([70, 30, 0, 0], together))
        self.assertEqual(
            orders("PQ", **{"2025/P": 15, "2024/P/S": 10, "2024/Q/S": 20}),
            ([10, 0, 20, 0], {"2025/P": 15, "2025/Q": 15}),
        )
        # one abroad and one in Germany have nothing together
        self.assertEqual(orders("Q", **{"2025/P": 40, "2025/Q": 60}), ([40, 0, 60, 0], {"2025/P": 40, "2025/Q": 60}))

    def test_a_small_rest_that_the_exemption_order_leaves_owes_nothing(self):
        """The bank has other prices: its order covered all of it."""
        def rest(order, lump_sum=100.0, paid=None, name=self.ROW):
            """:param name: what the order is entered for: the security, or the bank in the year"""
            payments = [] if paid is None else [payment("tax", paid, self.ROW)]
            made = data([row(self.ROW, lump_sum)], payments)
            found = self.results(made, exemptionOrders={name: order})["rows"][0]
            return found["isRestCovered"], found["tax"], found["open"], found["status"]

        # 70 are taxable, 18.46 would be the tax: a tenth of it or less is left
        self.assertEqual(rest(64), (True, 0, 0, "nothing"))
        self.assertEqual(rest(62), (False, 2.11, 2.11, "open"))
        # or not more than 1.00: of a tax of 1.84
        self.assertEqual(rest(4, lump_sum=10.0), (True, 0, 0, "nothing"))
        self.assertEqual(rest(3, lump_sum=10.0), (False, 1.05, 1.05, "open"))
        # what was paid for it says that it was taxed
        self.assertEqual(rest(64, paid=1.58), (False, 1.58, 0, "paid"))
        # nothing is covered, and all of it
        self.assertEqual(rest(0, lump_sum=2.0)[:2], (False, 0.36))
        self.assertEqual(rest(70), (False, 0, 0, "nothing"))
        # the same if the bank used its whole order by itself
        self.assertEqual(rest(64, name=self.BANK), (True, 0, 0, "nothing"))

    def test_only_what_is_added_up_is_rounded(self):
        self.assert_figures(self.row(33.335), counted=33.335, lumpSum=33.34, taxable=23.33)
        # 1.005 is a little less in the memory of a computer
        self.assert_figures(self.row(1.005), lumpSum=1.01)
        # and 0.1 + 0.2 a little more than 0.3
        rows = [row("2024/P/S", 0.1), row("2024/P/T", 0.2)]
        self.assertEqual(self.results(data(rows))["years"]["2024"]["lumpSum"], 0.3)

    def test_sums_of_a_year_and_of_an_account(self):
        made = data(
            [row("2023/P/S", 10), row("2024/P/S", 100), row("2024/P/T", None), row("2024/Q/S", 50)],
            [payment("tax", 16, "2024/P/S")],
        )
        results = self.results(made, abroad={"Q": True}, exemptionOrders={"2024/P/S": 10})

        # how many cannot be calculated
        self.assert_figures(results["years"]["2024"], lumpSum=150, taxable=105, attention=1)
        self.assert_figures(results["accounts"]["2024/P"], lumpSum=100, taxable=70, attention=1)
        self.assert_figures(results["accounts"]["2024/Q"], lumpSum=50, taxable=35, attention=0)
        self.assertEqual(set(results["accounts"]), {"2023/P", "2024/P", "2024/Q"})

        # what is owed and paid is added up in the year of the virtual gain: what was paid too much for one lowers
        # no other tax
        self.assert_figures(
            results["taxedYears"]["events/2025"],
            taxable=105, losses=0, exempted=10, tax=25.05, paid=16, open=9.23, attention=2,
        )  # fmt: skip
        self.assert_figures(results["taxedAccounts"]["events/2025/P"], tax=15.82, paid=16, open=0, attention=1)
        # each bank has its own, also one abroad
        self.assert_figures(results["taxedAccounts"]["events/2025/Q"], tax=9.23, paid=0, open=9.23, attention=1)
        self.assertEqual(set(results["taxedAccounts"]), {"events/2024/P", "events/2025/P", "events/2025/Q"})

    def test_a_sum_is_missing_if_nothing_of_it_is_known(self):
        unknown = [row(name, None) for name in ("2024/P/T", "2024/Q/T", "2023/P/T")]
        made = data([row("2024/P/S"), row("2022/P/S", 0), *unknown], [payment("tax", 5, "2023/P/T")])
        results = self.results(made, abroad={"Q": True})
        taxed = {**results["taxedYears"], **results["taxedAccounts"]}

        self.assert_figures(results["accounts"]["2024/P"], lumpSum=100, taxable=70)
        self.assert_figures(taxed["events/2025/P"], tax=18.46, open=18.46)
        for total in (results["accounts"]["2024/Q"], results["years"]["2023"]):
            self.assert_figures(total, lumpSum=None, taxable=None)
        for total in (taxed["events/2025/Q"], taxed["events/2024"]):
            self.assert_figures(total, taxable=None, losses=None, exempted=None, tax=None, open=None)
        self.assertEqual((taxed["events/2025/Q"]["paid"], taxed["events/2024"]["paid"]), (0, 5))
        # no Vorabpauschale is something that is known, and nothing that is taxed
        self.assert_figures(results["years"]["2022"], lumpSum=0, taxable=0)
        self.assertNotIn("events/2023", taxed)

    def test_from_which_day_on_the_tax_is_open(self):
        """With the base rate of 2023 the virtual gain is made in 2024."""
        def day(**entered):
            found = self.results(data([row("2023/P/S")]), **entered)["rows"][0]
            return found["openFrom"], found["isAbroad"]

        # after the January in which the bank takes it, which is in Germany as long as nothing else is chosen
        self.assertEqual(day(), ("2024-02-01", False))
        # after the year of the tax return for 2024
        self.assertEqual(day(abroad={"P": True}), ("2025-01-01", True))

    def test_when_a_virtual_gain_is_made_and_its_tax_paid(self):
        rows = [row("2024/Q/S"), row("2024/P/U", 0), row("2024/P/S")]
        rows += [row("2023/P/S", 0), row("2022/P/S", None), row("2021/P/T")]
        results = self.results(data(rows), abroad={"Q": True}, fundTypes={"T": "company_share"})

        def times(one):
            return one["hasGain"], one["receivedIn"], one["returnPaidIn"], one["isAbroad"]

        # one of the securities is enough
        self.assertEqual(times(results["accounts"]["2024/P"]), (True, 2025, 2026, False))
        self.assertEqual(times(results["accounts"]["2024/Q"]), (True, 2025, 2026, True))

        # no virtual gain; one that is not known; no fund
        for year, has_gain in ((2023, False), (2022, True), (2021, False)):
            # the only security of the year says the same
            (single,) = [one for one in results["rows"] if one["year"] == year]
            for one in (results["accounts"]["%d/P" % year], single):
                self.assertEqual(times(one), (has_gain, year + 1, year + 2, False), year)

    def test_a_virtual_gain_without_a_tax(self):
        """The gain was made all the same."""
        for entered in (
            {"exemptionOrders": {self.ROW: 500}},
            {"lossPots": {self.BANK: {"other": 500}}},
            # the tax office left it out
            {"countedLumpSums": {self.ROW: 0}},
        ):
            results = self.results(data([row(self.ROW)]), **entered)
            self.assert_figures(results["rows"][0], hasGain=True, tax=0, isListed=True)
            self.assertTrue(results["accounts"]["2024/P"]["hasGain"])
            self.assert_figures(results["taxedAccounts"]["events/2025/P"], tax=0, open=0, attention=0)

    def test_an_amount_entered_where_none_was_calculated_is_a_virtual_gain(self):
        for amount, has_gain in ((None, False), (0, False), (5, True)):
            results = self.results(data([row(self.ROW, 0)]), countedLumpSums={self.ROW: amount})
            for one in (results["rows"][0], results["accounts"]["2024/P"]):
                self.assertEqual(one["hasGain"], has_gain, amount)

    def test_a_security_that_is_no_fund_makes_none(self):
        found = self.results(data([row(self.ROW)]), fundTypes={"S": "company_share"}, countedLumpSums={self.ROW: 5})
        self.assertFalse(found["accounts"]["2024/P"]["hasGain"])

    def test_what_is_still_open(self):
        def left(paid=None, lump_sum=100.0, **entered):
            payments = [] if paid is None else [payment("tax", paid, self.ROW)]
            return self.results(data([row(self.ROW, lump_sum)], payments), **entered)["rows"][0]["open"]

        # 18.46 is due
        self.assertEqual((left(), left(10), left(30)), (18.46, 8.46, 0))
        # the bank has other prices: this was all of it
        self.assertEqual(left(17.9), 0)
        self.assertEqual(left(exemptionOrders={self.ROW: 100}), 0)
        self.assertIsNone(left(lump_sum=None))
        self.assertIsNone(left(fundTypes={"S": "company_share"}))


class AssignmentTest(PageCalculationTest):
    """Which tax was paid for which Vorabpauschale."""

    A, B, C = "2024/P/S", "2024/P/T", "2024/Q/S"

    def setUp(self):
        self.rows = [row(self.A, 100), row(self.B, 50), row(self.C, 50)]

    def paid(self, payments, **entered):
        """Of each row the parts of payments: (payment, amount, how)."""
        results = self.results(data(self.rows, payments), **entered)
        return results, {
            found["id"].split("/", 1)[1]: [(part["payment"], part["amount"], part["how"]) for part in found["payments"]]
            for found in results["rows"]
        }

    def test_a_payment_that_names_the_vorabpauschale(self):
        results, paid = self.paid([payment("tax", 18.46, self.A)])

        self.assertEqual(paid, {"P/S": [("tax", 18.46, "automatic")], "P/T": [], "Q/S": []})
        self.assert_figures(results["rows"][0], paid=18.46, status="paid")
        self.assertEqual(results["payments"]["tax"]["left"], 0)
        self.assertEqual(results["suggestions"], [])

    def test_one_amount_for_two_accounts_is_split_by_the_tax(self):
        _, paid = self.paid([payment("tax", 30, self.A, self.C)])
        self.assertEqual(paid, {"P/S": [("tax", 20, "automatic")], "P/T": [], "Q/S": [("tax", 10, "automatic")]})

        # by the tax also if one type of fund has more of it for the same Vorabpauschale, and for a few cents
        self.rows = [row(self.A, 1), row(self.B, 1)]
        _, paid = self.paid([payment("tax", 0.44, self.A, self.B)], fundTypes={"T": "other"})
        self.assertEqual((paid["P/S"][0][1], paid["P/T"][0][1]), (0.18, 0.26))

    def test_without_a_tax_it_is_split_by_the_vorabpauschale(self):
        no_tax = {self.A: 500, self.C: 500}
        _, paid = self.paid([payment("tax", 30, self.A, self.C)], exemptionOrders=no_tax)
        self.assertEqual((paid["P/S"][0][1], paid["Q/S"][0][1]), (20, 10))

        # one of them is not known
        self.rows = [row(self.A), row(self.C, None)]
        _, paid = self.paid([payment("tax", 30, self.A, self.C)], exemptionOrders=no_tax)
        self.assertEqual((paid["P/S"][0][1], paid["Q/S"][0][1]), (30, 0))

    def test_a_payment_that_says_nothing_is_left_alone(self):
        results, paid = self.paid([payment("tax", 18.46, says_something=False), payment("named", 18.46)])
        self.assertEqual((results["payments"], results["suggestions"], paid["P/S"]), ({}, [], []))

    def test_the_parts_add_up_to_the_cent(self):
        thirds, unequal, nothing, refund, many = run(
            ("ppTaxAssignment", "split", (10, [1, 1, 1])),
            ("ppTaxAssignment", "split", (100, [0.1, 0.2, 0.3, 0])),
            ("ppTaxAssignment", "split", (1, [0, 0])),
            ("ppTaxAssignment", "split", (-10, [2, 1])),
            ("ppTaxAssignment", "split", (98765.43, [0.1] * 700)),
        )
        self.assertEqual(sorted(thirds), [3.33, 3.33, 3.34])
        self.assertEqual(unequal, [16.67, 33.33, 50, 0])
        self.assertEqual(nothing, [0.5, 0.5])
        self.assertEqual(refund, [-6.67, -3.33])
        self.assertAlmostEqual(sum(many), 98765.43, places=6)
        self.assertEqual({round(part, 6) for part in many}, {141.09, 141.1})

    def test_entered_by_hand(self):
        nameless = payment("tax", 40, says_something=False)
        results, paid = self.paid([nameless], taxTransactions={self.B: ["tax"]}, taxAmounts={self.B: {"tax": 9.23}})

        self.assertEqual(paid, {"P/S": [], "P/T": [("tax", 9.23, "byHand")], "Q/S": []})
        # the rest was for something else
        self.assertEqual(results["payments"]["tax"]["left"], 30.77)

    def test_by_hand_counts_whatever_the_payment_says(self):
        _, paid = self.paid([payment("tax", 18, self.A)], taxTransactions={self.B: ["tax"]})
        self.assertEqual(paid, {"P/S": [], "P/T": [("tax", 18, "byHand")], "Q/S": []})

    def test_rows_without_an_amount_share_what_is_left(self):
        by_hand = {self.A: ["tax"], self.B: ["tax"], self.C: ["tax"]}
        _, paid = self.paid([payment("tax", 40)], taxTransactions=by_hand, taxAmounts={self.B: {"tax": 10}})
        self.assertEqual([paid[name][0][1] for name in ("P/S", "P/T", "Q/S")], [20, 10, 10])

        # more was entered than was paid
        results, paid = self.paid([payment("tax", 40)], taxTransactions=by_hand, taxAmounts={self.B: {"tax": 45}})
        self.assertEqual([paid[name][0][1] for name in ("P/S", "P/T", "Q/S")], [0, 45, 0])
        self.assertEqual(results["payments"]["tax"]["left"], -5)

    def test_a_vorabpauschale_can_have_several_payments_and_a_refund(self):
        payments = [payment("tax", 20, self.A), payment("more", 5, says_something=False), payment("back", -6, self.A)]
        results, paid = self.paid(payments, taxTransactions={self.A: ["more"]})

        self.assertEqual([part[:2] for part in paid["P/S"]], [("tax", 20), ("more", 5), ("back", -6)])
        self.assert_figures(results["rows"][0], paid=19)

    def test_the_cash_accounts_a_tax_was_paid_from(self):
        """One tax, paid from two banks: "first" for two funds, and twice from the same bank."""
        payments = [payment("first", 0.3), payment("other", 8, account="B"), payment("last", 0.3), payment("rest", 5)]
        results, _ = self.paid(
            payments, taxTransactions={self.A: ["first", "other"], self.B: ["first", "last"], self.C: ["rest"]}
        )

        # to the cent: 0.2, 0.1 and 0.3 are a little more in the memory of a computer
        first = {"account": "A", "amount": 0.6, "payments": ["first", "last"]}
        other = {"account": "B", "amount": 8, "payments": ["other"]}
        self.assertEqual(results["taxedAccounts"]["events/2025/P"]["paidFrom"], [first, other])
        self.assertEqual(
            results["taxedYears"]["events/2025"]["paidFrom"],
            [{"account": "A", "amount": 5.6, "payments": ["first", "last", "rest"]}, other],
        )

        # the same for a bank abroad, and for what was not paid at all
        office = payment("office", 9.23, account="B")
        results, _ = self.paid([office], abroad={"Q": True}, taxTransactions={self.C: ["office"]})
        self.assertEqual(
            results["taxedAccounts"]["events/2025/Q"]["paidFrom"],
            [{"account": "B", "amount": 9.23, "payments": ["office"]}],
        )
        self.assertEqual(results["taxedAccounts"]["events/2025/P"]["paidFrom"], [])

    def test_in_an_account_abroad_it_was_paid_with_the_tax_return(self):
        _, paid = self.paid(
            [payment("office", 100, says_something=False), payment("bank", 9, self.B)],
            abroad={"Q": True},
            taxTransactions={self.C: ["office"], self.A: ["office"]},
            taxAmounts={self.A: {"office": 1}, self.C: {"office": 9.23}},
        )
        self.assertEqual([paid[name][0][2] for name in ("P/S", "P/T", "Q/S")], ["byHand", "automatic", "taxReturn"])

    def test_what_was_removed_stays_removed(self):
        results, paid = self.paid([payment("tax", 30, self.A, self.C)], removedTaxes={self.C: ["tax"]})
        self.assertEqual((paid["P/S"], paid["Q/S"]), ([("tax", 30, "automatic")], []))

        results, _ = self.paid([payment("tax", 30, self.A)], removedTaxes={self.A: ["tax"]})
        self.assertEqual((results["payments"], results["suggestions"]), ({}, []))

    def test_without_the_word_it_is_suggested_if_the_amount_fits(self):
        def suggested(amount, *more, **others):
            results, paid = self.paid([payment("tax", amount, self.A, is_named=False, **others), *more])
            self.assertEqual((paid["P/S"], results["payments"].get("tax")), ([], None))
            return [(one["payment"], [(p["row"], p["amount"]) for p in one["parts"]]) for one in results["suggestions"]]

        # 18.46 is due
        self.assertEqual(suggested(18.46), [("tax", [(self.A, 18.46)])])
        # the bank has other prices, or took less because of an exemption order
        self.assertEqual(suggested(20.2), [("tax", [(self.A, 20.2)])])
        self.assertEqual(suggested(0.5), [("tax", [(self.A, 0.5)])])
        for amount, others in ((21, {}), (0, {}), (-5, {}), (18.46, {"is_in_time": False})):
            self.assertEqual(suggested(amount, **others), [], (amount, others))

        # one cent is due
        self.rows = [row(self.A, 0.05)]
        self.assertEqual(suggested(0.01), [("tax", [(self.A, 0.01)])])

    def test_only_what_is_open_is_suggested(self):
        def names(*payments, **entered):
            return [one["payment"] for one in self.paid(payments, **entered)[0]["suggestions"]]

        first, second = (payment(name, 18.46, self.A, is_named=False) for name in ("first", "second"))
        self.assertEqual(names(first, second), ["first"])
        self.assertEqual(names(first, payment("named", 18.46, self.A)), [])
        # 8.46 is left, and the bank has other prices
        partly = payment("named", 10, self.A)
        self.assertEqual(names(payment("rest", 9.4, self.A, is_named=False), partly), ["rest"])
        self.assertEqual(names(payment("rest", 9.5, self.A, is_named=False), partly), [])
        # ignored
        self.assertEqual(names(first, second, removedTaxes={self.A: ["first"]}), ["second"])
        # no tax is due
        small = payment("small", 0.5, self.A, is_named=False)
        self.assertEqual(names(small), ["small"])
        self.assertEqual(names(small, exemptionOrders={self.A: 500}), [])

    def test_one_suggestion_for_two_accounts(self):
        results, _ = self.paid([payment("tax", 27.69, self.A, self.C, is_named=False)])
        (suggestion,) = results["suggestions"]
        self.assertEqual(
            [(part["row"], part["amount"], part["how"]) for part in suggestion["parts"]],
            [(self.A, 18.46, "automatic"), (self.C, 9.23, "automatic")],
        )

    def test_a_payment_in_a_currency_without_a_rate_is_not_assigned(self):
        results, paid = self.paid([payment("tax", None, self.A)])
        self.assertEqual((paid["P/S"], results["payments"]), ([], {}))
        self.assertIn({"kind": "noRate", "payment": 0}, results["findings"])

    def test_one_payment_for_several_funds_is_split_by_the_tax(self):
        rows = self.results(data(self.rows))["rows"]
        (parts,) = run(("ppTaxAssignment", "splitByOpen", (100, rows)))
        # 18.46, 9.23 and 9.23
        self.assertEqual(parts, [50, 25, 25])

    def test_a_further_payment_for_them_is_for_what_is_still_open(self):
        rows = self.results(data(self.rows, [payment("first", 18.46, self.A)]))["rows"]
        (parts,) = run(("ppTaxAssignment", "splitByOpen", (10, rows)))
        self.assertEqual(parts, [0, 5, 5])

    def test_how_much_of_a_payment_was_for_them_if_that_is_not_entered(self):
        def part(amount, still_open):
            return run(("ppTaxAssignment", "likelyPart", (amount, still_open)))[0]

        # the payment to the tax office has other taxes in it
        self.assertEqual(part(812.4, 28.76), 28.76)
        # what the bank took: its prices differ a little, or it counted an exemption order
        self.assertEqual((part(29.5, 28.76), part(28.1, 28.76), part(12, 28.76)), (29.5, 28.1, 12))
        # the tax return ended with a refund, although the tax is in it; there is no exchange rate
        self.assertEqual((part(-50, 28.76), part(None, 28.76)), (28.76, 28.76))
        # a refund for a loss: no more than what is to come back, or about that
        self.assertEqual((part(-812.4, -28.76), part(-29.5, -28.76), part(-12, -28.76)), (-28.76, -29.5, -12))
        self.assertEqual(part(50, -28.76), -28.76)
        # nothing is open: a refund is for it as a whole, a payment is for something else
        self.assertEqual((part(-50, 0), part(50, 0), part(None, 0)), (-50, 0, 0))

    def test_without_a_year_it_was_paid_when_the_tax_was_due(self):
        """In 2026: by a bank in Germany for 2025, and with the tax return for 2025 for 2024."""
        self.rows = [row("2024/P/S"), row("2025/P/S")]
        paid = payment("tax", 18.46, "2025/P/S")
        paid["assignment"]["year"] = 2025
        paid["assignmentAbroad"] = {**paid["assignment"], "year": 2024, "rows": ["2024/P/S"]}

        def years(**entered):
            rows = self.results(data(self.rows, [paid]), **entered)["rows"]
            return [found["year"] for found in rows if found["payments"]]

        self.assertEqual((years(), years(abroad={"Q": True}), years(abroad={"P": True})), ([2025], [2025], [2024]))

        # bought in 2025: there was none for 2024
        paid["assignmentAbroad"].update(rows=[], obstacle="not_held")
        self.assertEqual((years(), years(abroad={"P": True})), ([2025], []))
        found = self.results(data(self.rows, [paid]), abroad={"P": True})["findings"]
        self.assertIn({"kind": "not_held", "payment": 0}, found)

    def test_a_tax_a_bank_in_germany_took_in_january_is_not_one_of_the_year_abroad(self):
        """F was abroad and had the fund at the end of 2023, P in Germany at the end of 2024: booked in January 2025."""
        self.rows = [row("2023/F/S"), row("2024/F/S"), row("2024/P/S")]
        paid = payment("tax", 18.46, "2024/P/S")
        paid["assignmentAbroad"] = {**paid["assignment"], "year": 2023, "rows": ["2023/F/S"]}

        def assigned():
            rows = self.results(data(self.rows, [paid]), abroad={"F": True})["rows"]
            return [found["id"] for found in rows if found["payments"]]

        self.assertEqual(assigned(), ["2024/P/S"])
        # both use the cash account that was booked: the bank abroad took nothing
        paid["assignment"]["rows"] = ["2024/F/S", "2024/P/S"]
        self.assertEqual(assigned(), ["2024/P/S"])
        # not in January: with the tax return
        paid["assignment"]["isInTime"] = paid["assignmentAbroad"]["isInTime"] = False
        self.assertEqual(assigned(), ["2023/F/S"])

    def test_a_payment_with_the_tax_return_and_what_is_left_of_it(self):
        """The example of docs/tax-payments.md."""
        self.rows = [row(self.C, 105.8), row(self.B, 50)]
        accounts = {"P": True, "Q": True}
        office = payment("office", 812.4, says_something=False)
        results, _ = self.paid([office], abroad=accounts)
        self.assertEqual((results["taxedYears"]["events/2025"]["open"], results["payments"]), (28.76, {}))
        self.assertEqual([results["taxedAccounts"]["events/2025/" + name]["open"] for name in "QP"], [19.53, 9.23])

        (parts,) = run(("ppTaxAssignment", "splitByOpen", (28.76, results["rows"])))
        self.assertEqual(parts, [19.53, 9.23])
        results, paid = self.paid(
            [office],
            abroad=accounts,
            taxTransactions={self.C: ["office"], self.B: ["office"]},
            taxAmounts={self.C: {"office": parts[0]}, self.B: {"office": parts[1]}},
        )
        self.assertEqual(paid, {"Q/S": [("office", 19.53, "taxReturn")], "P/T": [("office", 9.23, "taxReturn")]})
        self.assertEqual(
            (results["payments"]["office"]["left"], results["taxedYears"]["events/2025"]["open"]), (783.64, 0)
        )


class TranchesTest(PageCalculationTest):
    """What a tranche carries of the Vorabpauschale of each year and of the tax on it, and what it is worth."""

    @staticmethod
    def taxed(counted, shares, tax=0.0, paid=0.0, still_open=0.0, is_fund=True):
        """What results.js knows of a row."""
        known = {"counted": counted, "countedShares": shares, "isFund": is_fund}
        return {**known, "tax": tax, "paid": paid, "open": still_open}

    def carried(self, one, *rows):
        return run(("ppTaxTranches", "carriedBy", (one, rows)))[0]

    def test_each_share_has_its_part_by_its_months(self):
        # 100 shares for ten months and 50 for four count like 100 for a year
        rows = [self.taxed(169.575, 100, 31.31, paid=31.31)]
        first, second = run(
            ("ppTaxTranches", "carriedBy", (lot(100, 100, (0, 10)), rows)),
            ("ppTaxTranches", "carriedBy", (lot(50, 108, (0, 4)), rows)),
        )

        self.assertAlmostEqual(first["perShare"], 1.413125)
        self.assertAlmostEqual(second["perShare"], 0.56525)
        self.assertAlmostEqual(first["paid"], 26.091667, places=5)
        self.assertAlmostEqual(first["paid"] + second["paid"], 31.31)
        self.assertAlmostEqual(100 * first["perShare"] + 50 * second["perShare"], 169.575)
        self.assertEqual([(year["row"], year["months"]) for year in first["years"]], [(0, 10)])

    def test_several_years_and_what_is_from_before_the_file(self):
        rows = [self.taxed(100, 10, 20, paid=20), self.taxed(0, 10), self.taxed(30, 15, 3, paid=3)]
        carried = self.carried(lot(5, 100, (0, 6), (1, 12), (2, 12), earlier=2), *rows)

        # 5 + 0 + 2 for each share, and 2 that were taxed elsewhere
        self.assertAlmostEqual(carried["perShare"], 9)
        self.assertAlmostEqual(carried["paid"], 5 + 0 + 1)
        self.assertEqual([year["lumpSum"] for year in carried["years"]], [25, 0, 10])

    def test_the_tax_that_is_owed_paid_and_still_open(self):
        rows = [self.taxed(100, 10, 18, paid=18), self.taxed(50, 10, 9, paid=3, still_open=6)]
        rows += [self.taxed(30, 10, 5, still_open=5)]
        # half of the shares, and of the first year half of the months
        carried = self.carried(lot(5, 100, (0, 6), (1, 12), running=[2, 12]), *rows)

        self.assertEqual(
            [(year["tax"], year["paid"], year["open"]) for year in carried["years"]], [(4.5, 4.5, 0), (4.5, 1.5, 3)]
        )
        self.assertEqual((carried["paid"], carried["open"]), (6, 3))
        # the running year is apart: a sale deducts nothing for it, and nothing of it is owed yet
        self.assertEqual((carried["perShare"], carried["expected"]), (100 / 20 + 50 / 10, 2.5))
        self.assertEqual((carried["running"]["row"], carried["running"]["lumpSum"]), (2, 15))

    def test_without_a_year_nothing_is_open_and_nothing_expected(self):
        sold = self.carried(lot(5, 100), self.taxed(100, 10, 18, still_open=18))
        self.assertEqual((sold["paid"], sold["open"], sold["expected"], sold["running"]), (0, 0, 0, None))

    def test_a_tax_that_is_not_known_is_left_out(self):
        unknown = self.taxed(0, 10, None, still_open=None)
        known = self.taxed(50, 10, 9, still_open=9)
        carried = self.carried(lot(5, 100, (0, 12), (1, 12), running=[0, 12]), unknown, known)
        self.assertEqual([(year["lumpSum"], year["open"]) for year in carried["years"]], [(None, None), (25, 4.5)])
        self.assertEqual((carried["open"], carried["expected"], carried["paid"]), (4.5, None, 0))
        # nothing is known: that is not zero
        self.assertIsNone(self.carried(lot(5, 100, (0, 12)), unknown)["open"])
        # nor is it if the year that is known has nothing open
        paid = self.taxed(50, 10, 9, paid=9)
        self.assertIsNone(self.carried(lot(5, 100, (0, 12), (1, 12)), unknown, paid)["open"])
        self.assertEqual(self.carried(lot(5, 100, (1, 12)), unknown, paid)["open"], 0)
        # a cent is an amount, less than half a cent is shown as nothing
        for still_open, found in ((0.02, 0.01), (0.0098, None)):
            little = self.taxed(50, 10, 9, paid=9 - still_open, still_open=still_open)
            self.assertEqual(self.carried(lot(5, 100, (0, 12), (1, 12)), unknown, little)["open"], found)

        # what is no fund has none
        stock = self.taxed(0, 10, None, still_open=None, is_fund=False)
        carried = self.carried(lot(5, 100, (0, 12), running=[0, 12]), stock)
        self.assertEqual((carried["open"], carried["expected"]), (0, 0))

    def test_what_a_sale_deducts_is_all_of_it_unless_a_year_cannot_be_calculated(self):
        unknown = self.taxed(0, 10, None, still_open=None)
        known = self.taxed(50, 10, 9, still_open=9)
        stock = self.taxed(0, 10, None, still_open=None, is_fund=False)

        def carried(*years, running=None):
            found = self.carried(lot(5, 100, *years, running=running), unknown, known, stock)
            return found["perShare"], found["isComplete"]

        self.assertEqual(carried((0, 12), (1, 12)), (5, False))
        self.assertEqual(carried((1, 12)), (5, True))
        # what is no fund has no Vorabpauschale: nothing of it is missing
        self.assertEqual(carried((1, 12), (2, 12)), (5, True))
        # the running year is apart: a sale deducts nothing for it
        self.assertEqual(carried((1, 12), running=[0, 12]), (5, True))
        self.assertEqual(carried(), (0, True))

    def test_the_parts_of_all_shares_are_the_whole_tax(self):
        """Those that are held, and those that were sold since."""
        rows = [row("2025/P/S", 100, 10), row("2026/P/S", 60, 6, is_preliminary=True)]
        held = [lot(4, 100, (0, 12), running=[1, 12]), lot(2, 110, (0, 12), running=[1, 12])]
        gone = lot(4, 90, (0, 12))
        sale = SalesTest.sale(gone, year=2026)
        made = data(rows, positions=[{"security": "S", "price": 140, "lots": held}], sales=[sale])

        for entered in ({}, {"abroad": {"P": True}}, {"exemptionOrders": {"2025/P/S": 20}}):
            results = self.results(made, **entered)
            (year, running) = results["rows"]
            sold = self.carried(gone, *results["rows"])

            self.assertGreater(year["open"], 0)
            self.assertAlmostEqual(results["held"]["open"] + sold["open"], year["open"])
            self.assertAlmostEqual(results["held"]["expected"], running["tax"])
            self.assertAlmostEqual(results["positions"][0]["total"]["open"], results["held"]["open"])

    def test_nothing_is_open_once_it_is_paid(self):
        def still_open(*payments):
            position = {"security": "S", "price": 140, "lots": [lot(10, 100, (0, 12))]}
            return round(self.results(data([row("2025/P/S")], payments, [position]))["held"]["open"], 2)

        self.assertEqual(still_open(), 18.46)
        self.assertEqual(still_open(payment("tax", 10, "2025/P/S")), 8.46)
        # the bank calculates with other prices: this was all of it
        self.assertEqual(still_open(payment("tax", 17.9, "2025/P/S")), 0)

    def test_a_gain_and_a_loss(self):
        gain, loss = run(
            ("ppTaxTranches", "valueOf", (lot(30, 100), 1.5, 140)), ("ppTaxTranches", "valueOf", (lot(2, 200), 0, 120))
        )

        self.assert_figures(gain, cost=3000, value=4200, change=1200, changePercent=0.4, deducted=45, gain=1155)
        self.assert_figures(loss, change=-160, changePercent=-0.4, gain=-160)

    def test_the_tax_on_a_gain_is_never_below_zero(self):
        gain, loss, nothing, unknown = run(
            *(("ppTaxTranches", "taxOf", (gain, 0.7, TAX_RATE)) for gain in (1155, -160, 0, None))
        )
        self.assertAlmostEqual(gain, 1155 * 0.7 * TAX_RATE)
        self.assertEqual((loss, nothing, unknown), (0, 0, None))

    def test_a_missing_figure_leaves_out_what_depends_on_it(self):
        no_price, no_cost, for_free, for_cents, no_lump_sum = run(
            ("ppTaxTranches", "valueOf", (lot(30, 100), 1, None)),
            ("ppTaxTranches", "valueOf", (lot(30, None), 1, 140)),
            ("ppTaxTranches", "valueOf", (lot(30, 0), 1, 140)),
            ("ppTaxTranches", "valueOf", (lot(1, 0.5), 0, 1)),
            # the Vorabpauschale of a year is not known
            ("ppTaxTranches", "valueOf", (lot(30, 100), None, 140)),
        )

        self.assert_figures(no_price, cost=3000, value=None, change=None, changePercent=None, gain=None, deducted=30)
        self.assert_figures(no_cost, cost=None, value=4200, change=None, changePercent=None, gain=None)
        self.assert_figures(for_free, cost=0, gain=4170, changePercent=None)
        self.assert_figures(for_cents, cost=0.5, changePercent=1)
        self.assert_figures(no_lump_sum, cost=3000, value=4200, change=1200, changePercent=0.4)
        self.assert_figures(no_lump_sum, deducted=None, gain=None)

    def test_a_year_that_cannot_be_calculated_leaves_out_the_gain(self):
        """Also that of the security and of all that is held, until an amount is entered for the year."""
        rows = [row("2024/P/S"), row("2025/P/S", None, shares=12.5), row("2025/P/T")]
        positions = [
            {"security": "S", "price": 140, "lots": [lot(10, 100, (0, 12), (1, 12)), lot(5, 120, (1, 6))]},
            {"security": "T", "price": 140, "lots": [lot(10, 100, (2, 12))]},
        ]

        def held(**entered):
            results = self.results(data(rows, positions=positions), **entered)
            (security, other) = results["positions"]
            return (*security["lots"], security["total"], other["total"], results["held"])

        first, second, total, other, everything = held()
        for one in (first, second, total, everything):
            self.assert_figures(one, deducted=None, gain=None)
        self.assert_figures(first, cost=1000, value=1400, changePercent=0.4, tax=None)
        self.assertIsNone(total["tax"])
        # a sale deducts what is known, see countOf() in lump_sum.js
        self.assertEqual((first["perShare"], second["perShare"]), (10, 0))
        # the other security has all of its figures
        self.assert_figures(other, deducted=100, gain=300)
        self.assert_figures(everything, cost=2600, value=3500)

        first, second, total, other, everything = held(countedLumpSums={"2025/P/S": 50})
        self.assert_figures(first, deducted=140.0, gain=260.0, tax=260 * 0.7 * TAX_RATE)
        self.assert_figures(second, deducted=10.0, gain=90.0)
        self.assert_figures(total, deducted=150.0, gain=350.0, tax=350 * 0.7 * TAX_RATE)
        self.assert_figures(everything, deducted=250.0, gain=650.0)

        # what is no fund has no Vorabpauschale: nothing of it is missing
        first, _, total, _, everything = held(fundTypes={"S": "company_share"})
        self.assert_figures(first, deducted=0, gain=400)
        self.assert_figures(total, deducted=0, gain=500)
        self.assert_figures(everything, deducted=100, gain=800)

    def test_a_total_is_complete_or_missing(self):
        def made(positions):
            return self.results(data([row("2024/P/S")], positions=positions))

        def position(*lots, price=140, security="S"):
            return {"security": security, "price": price, "lots": list(lots)}

        results = made([position(lot(10, 100, (0, 12)), lot(5, 120)), position(lot(1, 50), price=60, security="T")])
        total = results["positions"][0]["total"]
        self.assert_figures(total, cost=1600, value=2100, change=500, changePercent=0.3125, deducted=100, gain=400)
        self.assert_figures(results["held"], cost=1650, value=2160, gain=410)

        partly = made([position(lot(10, 100), lot(5, None))])["held"]
        self.assert_figures(partly, value=2100, cost=None, gain=None, changePercent=None)
        self.assertEqual(set(made([])["held"].values()), {None})

    def test_the_total_of_the_open_and_the_expected_tax_is_that_of_what_is_known(self):
        rows = [row("2025/P/S"), row("2025/P/T", None), row("2026/P/S", 50, is_preliminary=True)]
        rows += [row("2026/P/T", None, is_preliminary=True)]
        positions = [
            {"security": security, "price": 140, "lots": [lot(10, 100, (place, 12), running=[place + 2, 12])]}
            for place, security in enumerate("ST")
        ]
        results = self.results(data(rows, positions=positions))

        self.assert_figures(results["positions"][1]["total"], open=None, expected=None)
        self.assert_figures(results["held"], open=18.46, expected=9.23)
        # what is no fund owes none: together with what is not known, that is no 0
        beside_stock = self.results(data(rows, positions=positions), fundTypes={"S": "company_share"})
        self.assert_figures(beside_stock["positions"][0]["total"], open=0, expected=0)
        self.assert_figures(beside_stock["held"], open=None, expected=None)

    def test_the_tax_if_sold_now_of_each_tranche_and_of_all_of_them(self):
        def taxes(*lots, **entered):
            made = data(positions=[{"security": "S", "price": 200, "lots": list(lots)}])
            (found,) = self.results(made, **entered)["positions"]
            return [one["tax"] and round(one["tax"], 6) for one in (*found["lots"], found["total"])]

        def tax(taxable):
            return round(taxable * TAX_RATE, 6)

        self.assertEqual(taxes(lot(1, 100)), [tax(70), tax(70)])
        self.assertEqual(taxes(lot(1, 100), fundTypes={"S": "company_share"}), [tax(100), tax(100)])
        # of the gain after the Vorabpauschale
        self.assertEqual(taxes(lot(1, 100, earlier=10)), [tax(63), tax(63)])
        # sold on its own a loss costs nothing; sold together with the gain it lowers the tax on that
        self.assertEqual(taxes(lot(1, 100), lot(1, 260)), [tax(70), 0, tax(28)])
        self.assertEqual(taxes(lot(1, 190), lot(1, 260)), [tax(7), 0, 0])
        self.assertEqual(taxes(lot(1, 100), lot(1, None)), [tax(70), None, None])


class SalesTest(PageCalculationTest):
    """What counts of the gain of a past sale, and what the bank taxes of it."""

    ROWS = [row("2023/P/S", 100, 10), row("2024/P/S", 200, 10)]

    @staticmethod
    def sale(*lots, proceeds=140.0, year=2025, is_covered=True):
        return {
            "year": year,
            "day": "%d-06-02" % year,
            "portfolio": "P",
            "security": "S",
            "proceeds": proceeds,
            "isCovered": is_covered,
            "lots": list(lots),
        }

    def counted(self, sale, **entered):
        """Seven tenths of the gain: the security is an equity fund."""
        (taxable,) = self.results(data(self.ROWS, sales=[sale]), **entered)["sales"]
        return taxable

    def step(self, sale, **entered):
        (bank,) = self.results(data(self.ROWS, sales=[sale]), **entered)["banks"]
        (step,) = [step for year in bank["years"] for step in year["steps"] if step["kind"] == "sale"]
        return step

    def test_what_was_taxed_before_is_deducted(self):
        # 700 for what had cost 520, less 4 x 30 and 20
        sale = self.sale(lot(4, 100, (0, 12), (1, 12)), lot(1, 120, (1, 12)))
        self.assertAlmostEqual(self.counted(sale), 0.7 * 40)
        self.assert_figures(self.step(sale), taxable=28.0, tax=7.38)

    def test_a_loss_costs_no_tax_and_goes_into_the_loss_pots(self):
        self.assert_figures(self.step(self.sale(lot(1, 200), year=2020)), taxable=-42.0, change=42.0, tax=0)
        # in 2025 the Vorabpauschale of 2024 was taxed before: its tax comes back
        self.assert_figures(self.step(self.sale(lot(1, 200))), change=0, tax=-11.07)

    def test_a_gain_uses_the_losses_before_it_is_taxed(self):
        gain = self.sale(lot(1, 100), year=2020)
        self.assert_figures(self.step(gain), taxable=28.0, change=0, tax=7.38)
        found = self.step(gain, lossPots={"2020/P": {"other": 18}})
        self.assert_figures(found, taxable=28.0, change=-18, tax=2.63)

    def test_before_the_flat_tax_no_tax_is_calculated(self):
        made = data(sales=[self.sale(lot(1, 100), year=2008)])
        made["firstYears"] = {"P": 2009}
        results = self.results(made)

        self.assertAlmostEqual(results["sales"][0], 28)
        (bank,) = results["banks"]
        self.assertEqual([step for year in bank["years"] for step in year["steps"]], [])

    def test_a_missing_figure_leaves_out_what_depends_on_it(self):
        self.assertIsNone(self.counted(self.sale(lot(1, 100), proceeds=None)))
        # also if it is missing for a part of what was sold
        self.assertIsNone(self.counted(self.sale(lot(1, 100), lot(1, None))))
        self.assertIsNone(self.counted(self.sale(lot(1, 100), is_covered=False)))


class BanksTest(PageCalculationTest):
    """The banks, their years and what is taxed in them. How losses are set off is tested in test_loss_pots.py."""

    def test_a_bank_for_each_account_in_germany_and_abroad(self):
        made = data(income=[income(2024, "P", 10), income(2025, "Q", 10), income(2026, "R", 10)])

        def years(**entered):
            return {
                bank["portfolio"]: [year["year"] for year in bank["years"]]
                for bank in self.results(made, **entered)["banks"]
            }

        # up to the next year: its loss pots show what is carried into it
        self.assertEqual(years(), {"P": [2024, 2025, 2026, 2027], "Q": [2025, 2026, 2027], "R": [2026, 2027]})
        self.assertEqual(years(abroad={"Q": True, "R": True}), years())

    def test_the_years_end_with_the_next_one_or_with_a_later_transaction(self):
        def years(made):
            (bank,) = self.results(made)["banks"]
            return [year["year"] for year in bank["years"]]

        # the Vorabpauschale of the running year is taxed in the next one
        self.assertEqual(years(data([row("2026/P/S", is_preliminary=True)])), [2026, 2027])
        # nothing is taxed in the next year, and it is there all the same
        self.assertEqual(years(data(income=[income(2026, "P", 10)])), [2026, 2027])
        # every transaction is later than today, and one is later than the next year
        self.assertEqual(years(data(income=[income(2027, "P", 10)])), [2026, 2027])
        self.assertEqual(years(data(income=[income(2028, "P", 10)])), [2026, 2027, 2028])

    def test_the_type_decides_how_much_of_an_income_counts(self):
        incomes = [income(2026, "P", 100, "S"), income(2026, "P", 100, "T"), income(2026, "P", 100)]
        incomes += [income(2026, "P", None, "S")]
        (bank,) = self.results(data(income=incomes), fundTypes={"T": "company_share"})["banks"]
        year = year_of(bank, 2026)

        # an equity fund, the share of a company, interest, and one without an exchange rate
        self.assertEqual([step["taxable"] for step in year["steps"]], [70, 100, 100, None])
        self.assertAlmostEqual(year["taxed"], 270)

    def test_everything_a_bank_taxes_in_a_year(self):
        made = data(
            [row("2025/P/S")],
            sales=[SalesTest.sale(lot(1, 100), year=2026)],
            income=[income(2026, "P", 100, "S"), income(2026, "P", 50), income(2026, "Q", 50)],
        )

        def years(**entered):
            """Of each bank what is taxed of the steps of 2026."""
            banks = self.results(made, **entered)["banks"]
            return [(bank["portfolio"], [step["taxed"] for step in year_of(bank, 2026)["steps"]]) for bank in banks]

        # in January, in June, and the dividend and the interest in July
        self.assertEqual(years(), [("P", [70, 28, 70, 50]), ("Q", [50])])
        # abroad each has its own as well
        self.assertEqual(years(abroad={"P": True, "Q": True}), years())

    def test_a_loss_lowers_only_what_its_own_account_taxes(self):
        """In Germany and abroad: each securities account has loss pots of its own."""
        made = data(
            sales=[EventsTest.sale(-300, year=2026)],
            income=[income(2025, "P", 10), income(2026, "P", 50), income(2026, "Q", 200)],
        )

        def last(**entered):
            """Of each account what is taxed in 2026, what is left of the losses, and what they cover of each line."""
            results = self.results(made, fundTypes={"C": "other"}, **entered)
            events = [event for event in results["events"] if event["year"] == 2026]
            return {
                bank["portfolio"]: (
                    year_of(bank, 2026)["taxed"],
                    year_of(bank, 2026)["other"],
                    [event["losses"] for event in events if event["portfolio"] == bank["portfolio"]],
                )
                for bank in results["banks"]
            }

        # the loss of 300 covers the interest of 50 at its own account, and nothing of the 200 at the other one
        each = {"P": (0, 250, [-300, 50]), "Q": (200, 0, [0])}
        self.assertEqual(last(), each)
        for abroad in ({"P": True}, {"Q": True}, {"P": True, "Q": True}):
            self.assertEqual(last(abroad={name: True for name in abroad}), each, abroad)

        # what is entered for an account is its own too: the losses from elsewhere, and those at the start
        entered = {"2026/Q": {"external": 20, "other": 5}}
        for abroad in ({}, {"P": True, "Q": True}):
            found = last(abroad=abroad, lossPots=entered)
            self.assertEqual((found["P"], found["Q"]), (each["P"], (175, 0, [25, -20])), abroad)

    def test_a_year_of_a_bank_has_the_name_of_its_account(self):
        made = data(income=[income(2025, "P", 10), income(2026, "P", 50), income(2026, "Q", 200)])
        banks = self.results(made, abroad={"P": True, "Q": True})["banks"]

        # it is the same everywhere, and the account is there from its first year on
        ids = [["2025/P", "2026/P", "2027/P"], ["2026/Q", "2027/Q"]]
        self.assertEqual([[year["id"] for year in bank["years"]] for bank in banks], ids)
        self.assertEqual([[year["portfolio"] for year in bank["years"]] for bank in banks], [["P"] * 3, ["Q"] * 2])

    def test_what_a_pot_gets_and_what_is_used_of_it(self):
        made = data(
            [row("2024/P/S")],
            sales=[EventsTest.sale(100), EventsTest.sale(-90)],
            income=[income(2025, "P", 50)],
            day="2025-12-01",
        )
        pots = {"2025/P": {"company": 5, "other": 30, "external": 40}}
        (bank,) = self.results(made, fundTypes={"C": "company_share"}, lossPots=pots)["banks"]
        year = year_of(bank, 2025)

        # The loss of 90 on a stock is new, and the gain of 100 on one uses it and the 5 from before. The other
        # losses of 30 and the 40 from elsewhere are used up by the Vorabpauschale of 70 and the interest of 50
        self.assert_figures(year, companyNew=90.0, companyUsed=95.0, company=0.0)
        self.assert_figures(year, otherNew=0.0, otherUsed=70.0, other=0.0, external=40)
        self.assertEqual((year["carried"], year["overused"]), ({"company": 5, "other": 30}, 0))

    def test_what_is_used_of_the_exemption_order_of_a_year(self):
        made = data(
            [row("2024/P/S")],
            sales=[EventsTest.sale(100), EventsTest.sale(-90)],
            income=[income(2025, "P", 50), income(2025, "Q", 500)],
            day="2025-12-01",
        )
        entered = dict(fundTypes={"C": "company_share"}, lossPots={"2025/P": {"other": 30}})

        def years(abroad=(), **orders):
            entered["abroad"] = {name: True for name in abroad}
            banks = self.results(made, exemptionOrders=orders, **entered)["banks"]
            return [year_of(bank, 2025) for bank in banks]

        year, _ = years(**{"2025/P": 100})
        # gains of 70, 100 and 50, of which the losses cover 30 and the loss of the year 90
        self.assert_figures(year, taxed=100.0, exempted=100.0, orderLeft=0.0, hasOrder=True)
        self.assertEqual((year["order"], year["orderForSale"]), (100, 100))
        self.assert_figures(years(**{"2025/P": 1000})[0], exempted=100.0, orderLeft=900.0, orderForSale=1000.0)
        self.assert_figures(years(**{"2025/P": 60})[0], exempted=60.0, orderLeft=0.0, orderForSale=60.0)

        # More was used for single lines than the bank has: that counts, and what is left is below zero. One more
        # sale is taxed in full: 70 of the 100 are taxed already
        year, other = years(**{"2025/P": 20, "2024/P/S": 25, "income0": 5})
        self.assert_figures(year, order=20, exempted=30.0, orderLeft=-10.0, orderForSale=30.0)
        self.assert_figures(other, order=0, exempted=0.0, orderLeft=0.0, orderForSale=0.0)

        # One tax return for all banks abroad: the amounts are added up, and each account has what was used for its
        # own. The amount is counted at one of them
        own, large = years("PQ", **{"2025/P": 40, "2025/Q": 160})
        self.assert_figures(own, order=200, taxed=100.0, exempted=100.0, orderLeft=0.0, hasOrder=True)
        self.assert_figures(large, order=200, taxed=500.0, exempted=100.0, orderLeft=0.0, hasOrder=False)
        self.assertEqual((own["ownOrder"], large["ownOrder"]), (40, 160))
        # A loss at the first one would free the 100 it used, and the 400 that are still taxed at the other one
        # take them: a sale at the first one counts with none of the amount, one at the other with its own 100
        self.assertEqual((own["orderForSale"], large["orderForSale"]), (0, 100))
        # what is left of it is there for one more sale at each of them
        own, large = years("PQ", **{"2025/P": 700})
        self.assert_figures(own, order=700, exempted=100.0, orderLeft=100.0, orderForSale=200.0)
        self.assert_figures(large, order=700, exempted=500.0, orderLeft=100.0, orderForSale=600.0)

    def test_one_more_sale_is_taxed_as_the_page_has_it_once_it_is_booked(self):
        # Two banks abroad with one amount of 200. The first one has 100 taxed and the other one 500, before it
        rows, paid = [row("2024/P/S")], [income(2025, "Q", 500)]
        kinds = {"S": "other", "C": "other"}
        entered = dict(fundTypes=kinds, abroad={"P": True, "Q": True}, exemptionOrders={"2025/Q": 200})

        def years(*sales):
            made = data(rows, sales=sales, income=paid, day="2025-12-01")
            return [year_of(bank, 2025) for bank in self.results(made, **entered)["banks"]]

        def still_taxed(*sales):
            return sum(year["taxed"] - year["exempted"] for year in years(*sales))

        def forecast(gain, year):
            position = {
                "price": 1000 + gain, "isCompanyShare": False, "taxedPart": 1,
                "tranches": [{"shares": 1, "buyPrice": 1000, "deducted": 0}],
            }  # fmt: skip
            before = {**year, "order": year["orderForSale"]}
            return run(("ppTaxSale", "saleOf", ([position], [1], TAX_RATE, before)))[0]

        own, large = years()
        self.assertEqual((own["exempted"], large["exempted"], still_taxed()), (100, 100, 400))
        # a loss that frees a part of the amount, one that is larger than all gains of the account, and a gain
        for gain, taxed, order_left in ((-30, -30, 0), (-100, -100, 0), (-150, -100, 0), (50, 50, 0)):
            sale = forecast(gain, own)
            self.assertAlmostEqual(sale["taxed"], taxed, msg=gain)
            self.assertAlmostEqual(sale["taxed"], still_taxed(EventsTest.sale(gain)) - still_taxed(), msg=gain)
            self.assertAlmostEqual(sale["order"], order_left, msg=gain)
        # at the other one a loss first lowers what is still taxed there, and only the rest frees a part of the amount
        for gain, taxed, order_left in ((-450, -400, 50), (-30, -30, 0), (50, 50, 0)):
            sale, booked = forecast(gain, large), EventsTest.sale(gain, portfolio="Q")
            self.assertAlmostEqual(sale["taxed"], taxed, msg=gain)
            self.assertAlmostEqual(sale["taxed"], still_taxed(booked) - still_taxed(), msg=gain)
            self.assertAlmostEqual(sale["order"], order_left, msg=gain)
            self.assertAlmostEqual(sale["order"], years(booked)[0]["orderLeft"], msg=gain)

        # with a larger amount a part of it is left: a gain uses it, and a loss frees more of it
        entered["exemptionOrders"] = {"2025/Q": 700}
        own, _ = years()
        for gain, order_left in ((-30, 130), (60, 40), (150, 0)):
            sale = forecast(gain, own)
            self.assertAlmostEqual(sale["taxed"], still_taxed(EventsTest.sale(gain)) - still_taxed(), msg=gain)
            self.assertAlmostEqual(sale["order"], order_left, msg=gain)
            self.assertAlmostEqual(sale["order"], years(EventsTest.sale(gain))[0]["orderLeft"], msg=gain)

        # What is entered for the line of the other one stays: 20 of its 500. Nothing there takes what a loss
        # frees here, so the 480 are taxed whatever is sold here
        entered["exemptionOrders"] = {"2025/Q": 200, "income0": 20}
        own, _ = years()
        self.assertEqual((own["orderLeft"], still_taxed()), (80, 480))
        for gain, order_left in ((-30, 110), (-150, 180), (50, 30)):
            sale = forecast(gain, own)
            self.assertAlmostEqual(sale["taxed"], 0, msg=gain)
            self.assertAlmostEqual(still_taxed(EventsTest.sale(gain)), 480, msg=gain)
            self.assertAlmostEqual(sale["order"], order_left, msg=gain)
            self.assertAlmostEqual(sale["order"], years(EventsTest.sale(gain))[0]["orderLeft"], msg=gain)

    def test_the_banks_abroad_use_their_amount_in_the_order_of_the_days(self):
        # the first account has interest in July, the second one a Vorabpauschale in January: 50 and 70
        made = data([row("2023/P/S"), row("2024/Q/S")], income=[income(2025, "P", 50)], day="2025-12-01")

        def used(*abroad):
            entered = {"exemptionOrders": {"2025/P": 100}, "abroad": {name: True for name in abroad}}
            banks = self.results(made, **entered)["banks"]
            return {bank["portfolio"]: year_of(bank, 2025)["exempted"] for bank in banks}

        self.assertEqual(used("P", "Q"), {"P": 30, "Q": 70})
        # in Germany each has its own
        self.assertEqual(used(), {"P": 50, "Q": 0})


class ExemptionTest(PageCalculationTest):
    """What an exemption order covers of the steps of a year, see exemption.js."""

    def covered(self, taxed, order, entered=None):
        """:param entered: what was used for each step; None for what is left of the order"""
        entered = entered or [None] * len(taxed)
        (found,) = run(("ppTaxExemption", "coveredOf", (taxed, order, entered)))
        return found["exempted"], found["used"]

    def test_it_is_used_in_the_order_of_the_steps_until_nothing_is_left(self):
        self.assertEqual(self.covered([70, 50, 30], 100), ([70, 30, 0], 100))
        self.assertEqual(self.covered([70, 50], 1000), ([70, 50], 120))
        self.assertEqual(self.covered([70, 50], 0), ([0, 0], 0))
        self.assertEqual(self.covered([], 100), ([], 0))

    def test_a_loss_frees_what_covered_the_gains_it_takes_back(self):
        # 20 of the 100 were taxed: the loss takes them back first
        self.assertEqual(self.covered([100, -10], 80), ([80, 0], 80))
        # then 40 of the order are free again, and used for the next gain
        self.assertEqual(self.covered([100, -60, 50], 80), ([80, -40, 40], 80))
        # all of it is free once nothing is taxed any more
        self.assertEqual(self.covered([100, -100, 20], 80), ([80, -80, 20], 20))
        # what the losses cover as a whole uses nothing
        self.assertEqual(self.covered([0, 100], 80), ([0, 80], 80))

    def test_what_was_used_for_a_step_counts_and_the_rest_is_for_the_others(self):
        self.assertEqual(self.covered([70, 50, 30], 100, [20, None, None]), ([20, 50, 30], 100))
        # what is entered for a later step is kept for it
        self.assertEqual(self.covered([70, 50, 30], 100, [None, None, 30]), ([70, 0, 30], 100))
        # not more than is taxed, and nothing for a loss
        self.assertEqual(self.covered([70, -20], 100, [500, 5]), ([70, -20], 50))
        # zero is an entry
        self.assertEqual(self.covered([70, 50], 100, [0, None]), ([0, 50], 50))

    def test_what_was_used_for_the_steps_counts_also_if_it_is_more_than_the_order(self):
        self.assertEqual(self.covered([70, 50], 0, [30, None]), ([30, 0], 30))
        self.assertEqual(self.covered([70, 50], 20, [30, 40]), ([30, 40], 70))
        # nothing is left for the others then
        self.assertEqual(self.covered([70, 50, 30], 50, [60, None, None]), ([60, 0, 0], 60))


class EventsTest(PageCalculationTest):
    """What is owed for each sale, dividend and interest, and how it stands."""

    ABROAD = {"P": True}

    @staticmethod
    def sale(gain, booked=0.0, year=2025, portfolio="P"):
        """One of a security without a tax-free part."""
        made = SalesTest.sale(lot(1, 1000), proceeds=1000 + gain, year=year)
        return {**made, "portfolio": portfolio, "security": "C", "booked": booked}

    def found(self, sales=(), payments=(), income=(), day="2026-06-01", **entered):
        made = data(sales=sales, payments=payments, income=income, day=day)
        return self.results(made, **{"fundTypes": {"C": "company_share"}, **entered})

    def event(self, *args, **entered):
        (event,) = self.found(*args, **entered)["events"]
        return event

    @staticmethod
    def linked(**parts):
        """:param parts: for each event the amounts by payment; None for a payment without one"""
        amounts = {
            event: {name: part for name, part in own.items() if part is not None} for event, own in parts.items()
        }
        return dict(
            taxTransactions={event: list(own) for event, own in parts.items()},
            taxAmounts={event: own for event, own in amounts.items() if own},
        )

    @staticmethod
    def office(name, amount):
        """A payment that says nothing itself."""
        return payment(name, amount, says_something=False)

    def test_the_tax_a_bank_in_germany_took_with_the_sale_is_paid(self):
        paid = self.event([self.sale(100, booked=26.36)])
        self.assert_figures(
            paid, id="sale0", kind="sale", year=2025, taxable=100, tax=26.37, paid=26.36, open=0,
            status="paid", isAbroad=False, needsAttention=False,
        )  # fmt: skip
        # none was booked, or another amount
        self.assert_figures(self.event([self.sale(100)]), paid=0, open=26.37, status="open", needsAttention=True)
        less = self.event([self.sale(100, booked=10.0)])
        self.assert_figures(less, open=16.37, status="differs", needsAttention=True)
        self.assert_figures(self.event([self.sale(100, booked=40.0)]), open=0, status="differs")

    def test_with_a_bank_abroad_it_is_pending_until_it_is_paid(self):
        made, tax = [self.sale(100, booked=15.0)], self.office("office", 26.37)

        def pending(day):
            event = self.event(made, [tax], day=day, abroad=self.ABROAD)
            # the tax that is booked with it is one of the other country
            self.assert_figures(event, isAbroad=True, tax=26.37, paid=0, open=26.37, status="pending")
            return event["needsAttention"]

        # the tax return is made after the year
        self.assertEqual((pending("2025-12-31"), pending("2026-01-01")), (False, True))
        paid = self.event(made, [tax], abroad=self.ABROAD, **self.linked(sale0={"office": None}))
        self.assert_figures(paid, paid=26.37, open=0, status="paid", needsAttention=False)
        self.assertEqual([part["how"] for part in paid["payments"]], ["taxReturn"])

    def test_several_payments_for_one_sale(self):
        payments = [self.office("first", 10), self.office("second", 16.37)]
        made = [self.sale(100)]

        part = self.event(made, payments, abroad=self.ABROAD, **self.linked(sale0={"first": None}))
        # the rest is still pending
        self.assert_figures(part, paid=10, open=16.37, status="pending")
        both = self.event(made, payments, abroad=self.ABROAD, **self.linked(sale0={"first": None, "second": None}))
        self.assert_figures(both, paid=26.37, open=0, status="paid")
        self.assertEqual([source["payments"] for source in both["paidFrom"]], [["first", "second"]])

    def test_one_payment_for_several_sales_and_a_vorabpauschale(self):
        made = data([row("2024/P/S")], [self.office("office", 97.57)], sales=[self.sale(100), self.sale(200)])
        linked = self.linked(**{"2024/P/S": {"office": 18.46}, "sale0": {"office": None}, "sale1": {"office": None}})
        results = self.results(made, fundTypes={"C": "company_share"}, abroad=self.ABROAD, **linked)

        self.assertEqual([event["paid"] for event in results["events"]], [26.37, 52.74])
        self.assertEqual([one["status"] for one in results["events"] + results["rows"]], ["paid"] * 3)
        self.assertEqual(results["payments"]["office"]["left"], 0)
        # the Vorabpauschale is taxed in the same year
        self.assert_figures(results["taxedAccounts"]["events/2025/P"], tax=97.58, paid=97.57, open=0, attention=0)

    def test_the_tax_follows_from_what_is_covered(self):
        """No tax can be entered: what an earlier version kept as one counts for nothing."""
        made = [self.sale(100, booked=20.0), self.sale(100, booked=26.37)]
        without = self.found(made)

        self.assertEqual([event["status"] for event in without["events"]], ["differs", "paid"])
        self.assertEqual(self.found(made, owedTaxes={"sale0": 20}), without)
        # what the bank covered with its exemption order says why it took less: 75.83 x 26.375 % are left
        covered = self.found(made, exemptionOrders={"2025/P": 24.17})
        self.assert_figures(covered["events"][0], exempted=24.17, tax=20, status="paid")
        self.assertEqual(covered["events"][1]["status"], "paid")

        # what cannot be calculated stays unknown
        unknown = {**self.sale(100), "proceeds": None}
        self.assert_figures(self.event([unknown]), taxable=None, tax=None, open=None, status="unknown")

    def test_a_loss_that_brings_back_tax(self):
        made = [self.sale(100, booked=26.37), self.sale(-40)]

        def loss(*payments, **entered):
            return self.found(made, payments, **entered)["events"][1]

        self.assert_figures(loss(), tax=-10.55, paid=0, open=-10.55, status="refund", needsAttention=False)
        refund = self.office("refund", -10.55)
        self.assert_figures(loss(refund, **self.linked(sale1={"refund": None})), paid=-10.55, open=0, status="paid")
        # what comes back is calculated like what is taken: 185.00 + 10.17 of 740, and 45.00 + 2.47 of 180
        gain, back = self.found([self.sale(740), self.sale(-180)])["events"]
        self.assertEqual((gain["tax"], back["tax"]), (195.17, -47.47))
        part = loss(self.office("refund", -4), **self.linked(sale1={"refund": None}))
        self.assert_figures(part, paid=-4, open=-6.55, status="differs")

    def test_a_loss_that_lowers_the_tax_of_the_next_sale(self):
        """A bank often books no refund and takes less with the next sale: what that one covered by losses says so."""
        made = [self.sale(100, booked=26.37), self.sale(-40), self.sale(100, booked=15.82)]

        def lines(**entered):
            return [(event["tax"], event["status"]) for event in self.found(made, **entered)["events"]]

        self.assertEqual(lines(), [(26.37, "paid"), (-10.55, "refund"), (26.37, "differs")])
        self.assertEqual(lines(coveredLosses={"sale2": 40}), [(26.37, "paid"), (0, "nothing"), (15.82, "paid")])

    def test_a_refund_for_a_sale_that_was_taxed(self):
        """The bank in Germany took the whole tax, and the tax return brought back a part of it."""
        linked = self.linked(sale0={"refund": None})
        made = ([self.sale(100, booked=26.37)], [self.office("refund", -16.37)])
        self.assert_figures(self.event(*made, **linked), paid=10, status="differs")
        # the exemption order that the tax return used says why: 37.91 x 26.375 % are left
        covered = self.event(*made, exemptionOrders={"2025/P": 62.09}, **linked)
        self.assert_figures(covered, tax=10, paid=10, status="paid")

    def test_a_loss_and_what_it_covers_owe_nothing(self):
        results = self.found([self.sale(-100, year=2024), self.sale(80)], abroad=self.ABROAD)
        self.assertEqual([event["status"] for event in results["events"]], ["nothing", "nothing"])
        self.assertEqual(results["findings"], [])

    def test_income_is_listed_for_every_bank(self):
        made = [income(2025, "P", 100, "C"), income(2025, "Q", 200), income(2025, "Q", None)]
        dividend, interest, unknown = self.found(income=made)["events"]
        self.assert_figures(dividend, id="income0", kind="income", security="C", taxable=100, tax=26.37, status="open")
        self.assert_figures(interest, id="income1", security=None, taxable=200, tax=52.75, isAbroad=False)
        self.assert_figures(unknown, tax=None, status="unknown", needsAttention=True)

        _, interest, unknown = self.found(income=made, abroad={"Q": True})["events"]
        self.assert_figures(interest, tax=52.75, status="pending", isAbroad=True)
        self.assert_figures(unknown, tax=None, status="unknown", needsAttention=True)

    def test_the_tax_a_bank_in_germany_took_with_a_dividend_is_paid(self):
        def dividend(booked, **entered):
            return self.event(income=[income(2025, "P", 100, booked=booked)], **entered)

        self.assert_figures(dividend(26.37), booked=26.37, paid=26.37, open=0, status="paid", needsAttention=False)
        # the tax of another country is in it
        self.assert_figures(dividend(41.38), paid=41.38, open=0, status="paid", needsAttention=False)
        # less, and none
        self.assert_figures(dividend(10.0), open=16.37, status="differs", needsAttention=True)
        self.assert_figures(dividend(0.0), paid=0, open=26.37, status="open", needsAttention=True)
        # the exemption order covered it
        covered = dividend(0.0, exemptionOrders={"2025/P": 801})
        self.assert_figures(covered, taxable=100, exempted=100, tax=0, status="nothing", needsAttention=False)
        # with a bank abroad it is the tax of the other country, and no part of the German one
        self.assert_figures(dividend(15.0, abroad=self.ABROAD), booked=0, paid=0, open=26.37, status="pending")

    def test_a_payment_for_income_counts_at_every_bank(self):
        made = dict(income=[income(2025, "P", 100)], payments=[self.office("office", 26.37)])
        linked = self.linked(income0={"office": None})

        self.assert_figures(self.event(**made, abroad=self.ABROAD, **linked), paid=26.37, status="paid")
        results = self.found(**made, **linked)
        self.assert_figures(results["events"][0], paid=26.37, status="paid")
        self.assertEqual((results["payments"]["office"]["left"], results["findings"]), (0, []))

    def test_what_the_losses_and_the_exemption_order_cover_of_each(self):
        """In the order in which the bank taxes: the Vorabpauschale in January, the sales in June, interest in July."""
        made = data(
            [row("2024/P/S")], sales=[self.sale(100), self.sale(-90)], income=[income(2025, "P", 50)], day="2025-12-01"
        )
        entered = dict(fundTypes={"C": "company_share"}, lossPots={"2025/P": {"other": 30}})

        def covered(**orders):
            results = self.results(made, exemptionOrders=orders, **entered)
            taxed = results["rows"] + results["events"]
            return [(one["taxable"], one["losses"], one["exempted"], one["tax"]) for one in taxed]

        # the losses cover 30 of the Vorabpauschale. The loss on a stock takes back 90 of the gain on one
        self.assertEqual(
            covered(), [(70, 30, 0, 10.55), (100, 0, 0, 26.37), (-90, 0, 0, -23.73), (50, 0, 0, 13.18)]
        )
        # 40 for the Vorabpauschale, 60 for the gain. The loss frees 50 of them again: they are used for the interest
        self.assertEqual(
            covered(**{"2025/P": 100}), [(70, 30, 40, 0), (100, 0, 60, 10.55), (-90, 0, -50, -10.55), (50, 0, 50, 0)]
        )
        # the bank used less for the Vorabpauschale: more is left for what follows
        self.assertEqual(
            covered(**{"2025/P": 100, "2024/P/S": 15}),
            [(70, 30, 15, 6.59), (100, 0, 85, 3.95), (-90, 0, -50, -10.55), (50, 0, 50, 0)],
        )
        # and what it used for the interest is kept for it from the start
        self.assertEqual(
            covered(**{"2025/P": 100, "income0": 40})[1:],
            [(100, 0, 20, 21.1), (-90, 0, -10, -21.1), (50, 0, 40, 2.63)],
        )

    def test_what_the_losses_cover_of_a_line_can_be_entered(self):
        """It is taken from the losses of the year, and everything else is calculated with what is left."""
        made = data(
            [row("2024/P/S")], sales=[self.sale(100), self.sale(-90)], income=[income(2025, "P", 50)], day="2025-12-01"
        )
        entered = dict(fundTypes={"C": "company_share"}, lossPots={"2025/P": {"other": 30}})

        def covered(**losses):
            results = self.results(made, coveredLosses=losses, **entered)
            taxed = results["rows"] + results["events"]
            overused = [one for one in results["findings"] if one["kind"] == "lossesOverused"]
            return [(one["taxable"], one["losses"], one["tax"]) for one in taxed], overused

        calculated = [(70, 30, 10.55), (100, 0, 26.37), (-90, 0, -23.73), (50, 0, 13.18)]
        self.assertEqual(covered(), (calculated, []))
        # what is calculated can be entered: nothing changes
        self.assertEqual(covered(**{"2024/P/S": 30, "sale0": 0, "income0": 0}), (calculated, []))
        # 20 of the 30 are kept for the interest in July: only 10 are left for the Vorabpauschale in January
        self.assertEqual(
            covered(income0=20), ([(70, 10, 15.82), (100, 0, 26.37), (-90, 0, -23.73), (50, 20, 7.91)], [])
        )
        # None for the Vorabpauschale: the gain on the stock uses the 30. Its loss frees 20 of them again, and
        # these bring back tax on the Vorabpauschale
        self.assertEqual(
            covered(**{"2024/P/S": 0}), ([(70, 0, 18.46), (100, 30, 18.46), (-90, 0, -23.73), (50, 0, 13.18)], [])
        )
        # at most all of the gain, and nothing for a loss
        found, overused = covered(income0=500, sale1=10)
        self.assertEqual(found, [(70, 0, 18.46), (100, 0, 26.37), (-90, 0, -23.73), (50, 50, 0)])
        # that counts although the bank has only 30: the 20 that are missing are found
        self.assertEqual(overused, [{"kind": "lossesOverused", "year": 2025, "portfolio": "P", "amount": 20}])

    def test_losses_from_elsewhere_count_from_the_start_of_the_year(self):
        def found(**entered):
            return self.found([self.sale(100)], lossPots={"2025/P": {"external": 40}}, **entered)

        results = found()
        sale, external = results["events"]
        # they cover 40 of the sale, so nothing has to come back
        self.assert_figures(sale, taxable=100, losses=40, tax=15.82)
        self.assert_figures(
            external, id="external/2025/P", kind="external", year=2025, taxedIn=2025, portfolio="P", security=None,
            taxable=-40, losses=-40, exempted=0, tax=0, paid=0, open=0, status="nothing",
            openFrom="2025-01-01", needsAttention=False,
        )  # fmt: skip
        self.assert_figures(results["taxedAccounts"]["events/2025/P"], taxable=60, tax=15.82)
        # the same in a tax return
        sale, external = found(abroad=self.ABROAD)["events"]
        self.assert_figures(sale, taxable=100, losses=40, tax=15.82)
        self.assert_figures(external, taxable=-40, losses=-40, tax=0, status="nothing", openFrom="2026-01-01")

        # A bank in Germany that did not know them took the tax on all of the sale: what the tax return brings back
        # is added to the sale
        back = self.found(
            [self.sale(100, booked=26.37)], [self.office("refund", -10.55)], lossPots={"2025/P": {"external": 40}},
            **self.linked(sale0={"refund": None}),
        )  # fmt: skip
        self.assert_figures(back["events"][0], tax=15.82, paid=15.82, open=0, status="paid")
        # a payment that was entered for them does not count: no tax is owed for them
        ignored = self.found(
            [self.sale(100)], [self.office("refund", -10.55)], lossPots={"2025/P": {"external": 40}},
            taxTransactions={"external/2025/P": ["refund"]},
        )  # fmt: skip
        self.assert_figures(ignored["events"][1], paid=0, payments=[], status="nothing")
        self.assertEqual(ignored["payments"], {})
        # none without such losses
        self.assertEqual([event["kind"] for event in self.found([self.sale(100)])["events"]], ["sale"])

    def test_a_refund_from_abroad_is_no_part_of_a_tax(self):
        def refunded(gain, amount):
            made = ([self.sale(gain)], [self.office("refund", amount)])
            return self.event(*made, abroad=self.ABROAD, **self.linked(sale0={"refund": None}))

        self.assert_figures(refunded(-100, -26), tax=0, open=0, status="differs")

    def test_the_tax_is_the_one_of_the_loss_pots(self):
        """As a bank takes it: 36 x 25 % is 9.00, and of the surcharge of 0.495 the half cent is left out."""
        self.assert_figures(self.event([self.sale(36)]), tax=9.49)
        lump_sum = self.results(data([row("2024/P/S", 36)]), fundTypes={"S": "other"})["rows"][0]
        self.assert_figures(lump_sum, tax=9.49)

    def test_the_totals_of_a_year_and_of_its_banks(self):
        made = [self.sale(100, booked=26.37), self.sale(200, portfolio="Q"), self.sale(300, year=2024, portfolio="Q")]
        results = self.found(made, income=[income(2025, "Q", None)], abroad={"Q": True})

        self.assertEqual(set(results["taxedYears"]), {"events/2024", "events/2025"})
        self.assertEqual(set(results["taxedAccounts"]), {"events/2024/Q", "events/2025/P", "events/2025/Q"})
        self.assert_figures(results["taxedAccounts"]["events/2025/P"], taxable=100, tax=26.37, paid=26.37, open=0)
        self.assert_figures(
            results["taxedYears"]["events/2025"], taxable=300, tax=79.12, paid=26.37, open=52.75, attention=2
        )
        # what is not known of one is left out
        self.assert_figures(
            results["taxedAccounts"]["events/2025/Q"],
            taxable=200, tax=52.75, paid=0, open=52.75, paidFrom=[], attention=2,
        )  # fmt: skip
        # what comes back does not lower what is still to be paid
        both = self.found([self.sale(100), self.sale(-40)])["taxedYears"]["events/2025"]
        self.assert_figures(both, taxable=60, losses=0, exempted=0, tax=15.82, paid=0, open=26.37)
        only = self.found(income=[income(2025, "Q", None)], abroad={"Q": True})
        self.assert_figures(only["taxedAccounts"]["events/2025/Q"], taxable=None, tax=None, paid=0, open=None)

    def test_before_the_flat_tax_nothing_is_owed(self):
        made = data(sales=[self.sale(100, year=2008)])
        made["firstYears"] = {"P": 2009}
        (event,) = self.results(made, fundTypes={"C": "company_share"})["events"]
        self.assert_figures(event, tax=0, status="nothing")
        # also if the bank took one: there is no line for it
        made["sales"][0]["booked"] = 25
        results = self.results(made, fundTypes={"C": "company_share"})
        self.assert_figures(results["events"][0], paid=0, status="nothing", needsAttention=False)
        self.assertEqual(results["findings"], [])


class TaxTest(PageCalculationTest):
    """The tax on an amount, as a bank takes it: see taxOn() in cents.js."""

    def taxes(self, *amounts, rates=RATES):
        return run(*(("ppTaxCents", "taxOn", (amount, rates)) for amount in amounts))

    def test_the_flat_tax_in_whole_cents_and_the_surcharge_without_the_rest_of_a_cent(self):
        # 0.1575 is 0.16, and 5.5 % of that is less than a cent
        self.assertEqual(self.taxes(0.63), [0.16])
        # 25.00 + 1.375, 17.50 + 0.9625, 9.00 + 0.495, 2.00 + 0.11, and 0.0025 is nothing
        self.assertEqual(self.taxes(100, 70, 36, 8, 0.01, 0), [26.37, 18.46, 9.49, 2.11, 0, 0])
        # half a cent of flat tax is one: 0.58 x 25 is 14.5, but a little less in the memory of a computer
        self.assertEqual(self.taxes(0.58, 0.62), [0.15, 0.16])
        # now and then it is a cent more than 26.375 % of the amount: 0.545 + 0.03 of 2.18, and not 0.57
        self.assertEqual(self.taxes(2.18), [0.58])
        # the amount counts in cents, as it is shown: 0.618 is 0.62
        self.assertEqual(self.taxes(0.618), [0.16])

    def test_the_tax_that_comes_back_is_the_same_amount(self):
        self.assertEqual(self.taxes(740, -740, -180, -0.01), [195.17, -195.17, -47.47, 0])

    def test_as_a_bank_calculates_it_for_every_amount(self):
        """Against the same rule in Python, which calculates in decimals."""
        amounts = [*range(3000), *range(3000, 2000000, 997)]
        expected = [float(tax_on(Decimal(cents) / 100)) for cents in amounts]
        self.assertEqual(self.taxes(*(cents / 100 for cents in amounts)), expected)

    def test_other_rates(self):
        self.assertEqual(self.taxes(100, rates={"flat": 0.25, "surcharge": 0}), [25])
        self.assertEqual(self.taxes(100, rates={"flat": 0.2, "surcharge": 0.1}), [22])
        self.assertEqual(self.taxes(100, rates={"flat": 0, "surcharge": 0.055}), [0])

    def test_the_amount_with_a_tax(self):
        def taxed(*taxes, rates=RATES):
            return run(*(("ppTaxCents", "taxedBy", (tax, rates)) for tax in taxes))

        self.assertEqual(taxed(26.37, 0.16, 0), [100, 0.64, 0])
        # nothing is taxed with 0.19: a flat tax of 0.18 has no surcharge, and one of 0.19 has 0.01
        self.assertEqual(taxed(0.19), taxed(0.18))
        self.assertEqual(self.taxes(*taxed(0.18, 0.19, 0.2)), [0.18, 0.18, 0.2])
        # without a flat tax no amount has a tax
        self.assertEqual(taxed(5, rates={"flat": 0, "surcharge": 0.055}), [None])
        self.assertEqual(taxed(22, rates={"flat": 0.2, "surcharge": 0.1}), [100])


class TaxRateTest(PageCalculationTest):
    """The two rates that are entered count for every tax."""

    def taxes(self, **entered):
        """On 70 of a Vorabpauschale, 28 of a sale, 100 of interest, and on 70 if the shares are sold now."""
        made = data(
            [row("2024/P/S")],
            positions=[{"security": "S", "price": 200, "lots": [lot(1, 100)]}],
            sales=[SalesTest.sale(lot(1, 100), year=2026)],
            income=[income(2026, "P", 100)],
        )
        results = self.results(made, **entered)
        (position,) = results["positions"]
        steps = {step["kind"]: step for step in year_of(results["banks"][0], 2026)["steps"]}
        return [
            round(tax, 2)
            for tax in (
                results["rows"][0]["tax"],
                steps["sale"]["tax"],
                steps["income"]["tax"],
                position["lots"][0]["tax"],
                position["total"]["tax"],
            )
        ]

    def test_count_for_every_tax(self):
        # what a bank takes in two parts; what is estimated for the shares that are held, with both rates in one
        self.assertEqual(self.taxes(), [18.46, 7.38, 26.37, 18.46, 18.46])
        self.assertEqual(self.taxes(flatTax=20), [14.77, 5.9, 21.1, 14.77, 14.77])
        self.assertEqual(self.taxes(surcharge=0), [17.5, 7, 25, 17.5, 17.5])
        self.assertEqual(self.taxes(flatTax=20, surcharge=10), [15.4, 6.16, 22, 15.4, 15.4])
        self.assertEqual(self.taxes(flatTax=0), [0, 0, 0, 0, 0])

    def test_what_is_no_rate_does_not_count(self):
        for percent in ("28", -1, 100, None, True, [28]):
            self.assertEqual(self.taxes(flatTax=percent, surcharge=percent), self.taxes(), percent)
        # one rate for both, as an earlier version kept it
        self.assertEqual(self.taxes(taxRate=27.9951), self.taxes())


class ChecksTest(PageCalculationTest):
    """What needs attention."""

    A = "2024/P/S"

    def status(self, made_row, *payments, day="2026-06-01", **entered):
        return self.results(data([made_row], payments, day=day), **entered)["rows"][0]["status"]

    def kinds(self, made, **entered):
        return [finding["kind"] for finding in self.results(made, **entered)["findings"]]

    def test_how_the_tax_on_a_vorabpauschale_stands(self):
        fund = row(self.A)
        paid = payment("tax", 18, self.A)
        covered = {self.A: 100}

        self.assertEqual(self.status(fund), "open")
        self.assertEqual(self.status(fund, paid), "paid")
        self.assertEqual(self.status(fund, payment("tax", 25, self.A)), "differs")
        self.assertEqual(self.status(fund, payment("tax", 1.5, self.A), exemptionOrders=covered), "differs")
        self.assertEqual(self.status(row(self.A, None)), "unknown")
        # nothing can be said about what was paid
        self.assertEqual(self.status(row(self.A, None), paid), "unknown")
        self.assertEqual(self.status(row(self.A, None), payment("tax", 0.5, self.A)), "unknown")
        self.assertEqual(self.status(row(self.A, 0)), "nothing")
        self.assertEqual(self.status(fund, exemptionOrders=covered), "nothing")
        self.assertEqual(self.status(fund, countedLumpSums={self.A: 0}), "zero")
        self.assertEqual(self.status(row(self.A, is_preliminary=True)), "running")
        self.assertEqual(self.status(fund, fundTypes={"S": "company_share"}), "noFund")
        self.assertEqual(self.status(fund, paid, fundTypes={"S": "company_share"}), "differs")

    def test_what_is_special_about_the_calculation_of_a_vorabpauschale(self):
        """Whatever was paid for it."""
        rows = [row("2025/P/S", is_preliminary=True), row("2024/P/T"), row("2024/P/U", None), row("2024/P/S")]
        rows += [row("2023/P/S"), row("2023/P/U", None)]
        made = data(rows, [payment("tax", 18.46, "2024/P/S"), payment("other", 5, "2024/P/U")])
        entered = dict(fundTypes={"T": "company_share"}, countedLumpSums={"2023/P/S": 0, "2023/P/U": 7})

        found = self.results(made, **entered)["rows"]
        self.assertEqual(
            [one["calculation"] for one in found], ["running", "noFund", "unknown", None, "zero", None]
        )
        # how the tax stands is another thing
        self.assertEqual([one["status"] for one in found][2:4], ["unknown", "paid"])

    def test_a_tax_is_not_open_before_it_can_have_been_paid(self):
        def statuses(*days, **entered):
            return [self.status(row(self.A), day=day, **entered) for day in days]

        # the virtual gain of the Vorabpauschale of 2024 is made in January 2025: the bank takes the tax in this month
        self.assertEqual(statuses("2025-01-02", "2025-01-31", "2025-02-01"), ["later", "later", "open"])
        # it is income of 2025, which is declared in 2026
        self.assertEqual(
            statuses("2025-02-01", "2025-12-31", "2026-01-01", abroad={"P": True}), ["later", "later", "open"]
        )
        # a payment counts from its day on
        paid = payment("tax", 18.46, self.A)
        self.assertEqual(self.status(row(self.A), paid, day="2025-01-15"), "paid")
        # and what is not due yet needs no attention
        self.assertEqual(self.kinds(data([row(self.A)], day="2025-01-15")), [])

    def test_about_the_same_amount(self):
        # the bank has other prices: a tenth more or less, or one euro
        amounts = (
            (110, 100, True), (111, 100, False), (90, 100, True), (4, 3, True), (4.1, 3, False), (1.14, 2.14, True),
        )
        for paid, expected, is_about in amounts:
            self.assertEqual(run(("ppTaxAssignment", "isAbout", (paid, expected))), [is_about], (paid, expected))

    def test_a_vorabpauschale_that_is_not_settled(self):
        rows = [row(self.A), row("2024/P/T", None), row("2024/P/U"), row("2024/P/V", 0)]
        found = self.results(data(rows, [payment("tax", 3, "2024/P/U")]))["findings"]
        self.assertEqual(
            found, [{"kind": "open", "row": 0}, {"kind": "unknown", "row": 1}, {"kind": "differs", "row": 2}]
        )

    def test_more_is_entered_for_the_lines_of_a_year_than_the_bank_has(self):
        made = data([row(self.A), row("2024/Q/S")], income=[income(2025, "P", 50)], day="2025-12-01")

        def found(abroad=(), **entered):
            results = self.results(made, abroad={name: True for name in abroad}, **entered)
            return [one for one in results["findings"] if "Overused" in one["kind"]]

        self.assertEqual(found(), [])
        # 70 are taxable of each Vorabpauschale
        orders = {"2025/P": 100, "2025/Q": 30, self.A: 70, "income0": 50, "2024/Q/S": 10}
        self.assertEqual(
            found(exemptionOrders=orders), [{"kind": "orderOverused", "year": 2025, "portfolio": "P", "amount": 20}]
        )
        losses = {"lossPots": {"2025/P": {"other": 40}}, "coveredLosses": {self.A: 30, "income0": 10.5}}
        self.assertEqual(found(**losses), [{"kind": "lossesOverused", "year": 2025, "portfolio": "P", "amount": 0.5}])
        # all banks abroad have their orders together: what one does not use is there for the other
        self.assertEqual(found("PQ", exemptionOrders=orders), [])
        self.assertEqual(
            found("PQ", exemptionOrders={**orders, "2025/Q": 5}),
            [{"kind": "orderOverused", "year": 2025, "portfolio": None, "amount": 25}],
        )
        # but not their losses: each is found on its own
        losses["coveredLosses"]["2024/Q/S"] = 5
        self.assertEqual(
            found("PQ", **losses),
            [
                {"kind": "lossesOverused", "year": 2025, "portfolio": "P", "amount": 0.5},
                {"kind": "lossesOverused", "year": 2025, "portfolio": "Q", "amount": 5},
            ],
        )
        # less than a cent is nothing
        self.assertEqual(found(lossPots={"2025/P": {"other": 40}}, coveredLosses={self.A: 30, "income0": 10.004}), [])

    def test_entries_that_contradict_a_payment(self):
        made = data([row(self.A)], [payment("tax", 18, self.A)])
        self.assertEqual(self.kinds(made), [])
        self.assertEqual(self.kinds(made, countedLumpSums={self.A: 0}), ["zeroPaid"])
        self.assertEqual(self.kinds(made, fundTypes={"S": "company_share"}), ["noFundPaid"])

    def test_a_payment_whose_vorabpauschale_is_not_known(self):
        lost = payment("tax", 18, obstacle="several_accounts")
        guess = payment("guess", 18, obstacle="not_held", is_named=False)

        self.assertEqual(
            self.results(data(payments=[lost, guess]))["findings"], [{"kind": "several_accounts", "payment": 0}]
        )
        # entered by hand
        self.assertEqual(self.kinds(data([row(self.A)], [lost]), taxTransactions={self.A: ["tax"]}), [])

    def test_more_was_entered_than_was_paid(self):
        def found(paid):
            entered = dict(taxTransactions={self.A: ["tax"]}, taxAmounts={self.A: {"tax": 18.5}})
            return self.kinds(data([row(self.A)], [payment("tax", paid)]), **entered)

        for paid in (18.49, 0.5, 0):
            self.assertEqual(found(paid), ["moreThanPaid"], paid)
        self.assertEqual((found(18.5), found(19)), ([], []))
        # a tax return that ended with a refund
        self.assertEqual(found(-40), [])

    def test_what_is_only_suggested_and_what_is_gone(self):
        made = data([row(self.A)], [payment("tax", 18, self.A, is_named=False)])
        found = self.results(made, exemptionOrders={"2019/P/S": 5}, taxTransactions={self.A: ["gone"]})["findings"]
        self.assertEqual(found[1:], [{"kind": "suggested", "count": 1}, {"kind": "gone", "count": 2}])
        one = self.results(data(), exemptionOrders={"2019/P/S": 5})["findings"]
        self.assertEqual(one, [{"kind": "gone", "count": 1}])

    def test_a_position_with_missing_figures(self):
        def position(*lots, price=140):
            return data(positions=[{"security": "S", "price": price, "lots": list(lots)}])

        self.assertEqual(self.kinds(position(lot(1, 100))), [])
        # one of the tranches is enough
        self.assertEqual(self.kinds(position(lot(1, 100), lot(1, None))), ["noCost"])
        self.assertEqual(self.kinds(position(lot(1, 100), price=None)), ["noPrice"])
        self.assertEqual(self.kinds(position(lot(1, 100), lot(1, 100, is_old=True))), ["before2018"])
        # shares of a company have no Vorabpauschale
        self.assertEqual(self.kinds(position(lot(1, 100, is_old=True)), fundTypes={"S": "company_share"}), [])
        self.assertEqual(
            self.results(position(lot(1, 100, under_way=(2024,)), lot(1, 100, under_way=(2024, 2023))))["findings"],
            [{"kind": "underWay", "position": 0, "year": 2023}, {"kind": "underWay", "position": 0, "year": 2024}],
        )

    def test_a_sale_without_a_gain(self):
        sales = [{**SalesTest.sale(lot(1, 100)), "booked": 7.38}, SalesTest.sale(lot(1, None))]
        self.assertEqual(self.results(data(sales=sales))["findings"], [{"kind": "noGain", "sale": 1}])

    def test_the_tax_on_sales_and_income_is_one_finding_for_each_year(self):
        sales = [SalesTest.sale(lot(1, 100), year=year) for year in (2025, 2025, 2024)]
        # its amount cannot be converted
        missing = income(2026, "Q", None)

        def found(**entered):
            made = data(sales=sales, income=[missing])
            return [one for one in self.results(made, **entered)["findings"] if one["kind"] == "events"]

        self.assertEqual(
            found()[:2], [{"kind": "events", "year": 2024, "count": 1}, {"kind": "events", "year": 2025, "count": 2}]
        )
        # also at a bank in Germany
        for entered in ({}, {"abroad": {"Q": True}}):
            self.assertEqual(found(**entered)[2:], [{"kind": "events", "year": 2026, "count": 1}])
        # the exemption order covers the gains
        self.assertEqual(len(found(exemptionOrders={"2024/P": 1000, "2025/P": 1000})), 1)

    def test_a_delivery_that_looks_like_a_move(self):
        def made(is_likely):
            return data(arrivals=[{"id": "in", "sources": ["out"], "isLikelyMoved": is_likely}])

        self.assertEqual(self.results(made(True))["findings"], [{"kind": "delivery", "arrival": 0}])
        self.assertEqual(self.kinds(made(False)), [])
        # something was entered for it
        self.assertEqual(self.kinds(made(True), deliveries={"in": {"from": "out"}}), [])
        self.assertEqual(self.kinds(made(True), deliveries={"in": {"on": "2020-01-01"}}), [])


class EntriesTest(PageCalculationTest):
    """What is entered in the page, as it is kept."""

    A, B = "2024/P/S", "2024/Q/S"

    def entered(self, *calls, payments=(), sales=(), income=(), arrivals=(), departures=(), booked=(), **entered):
        """What is kept after these calls, without the names under which there is nothing."""
        file = dict(sales=sales, income=income, arrivals=arrivals, departures=departures, booked=booked)
        made = data([row(self.A), row(self.B)], payments, **file)
        done = run(("ppTaxCalls", "ofEntries", (made, entered, calls)))[0]
        return done["returned"], {name: kept for name, kept in done["entered"].items() if kept}

    def test_what_was_chosen_is_kept_until_it_is_taken_back(self):
        returned, kept = self.entered(
            ("setAbroad", "P", True), ("setAbroad", "Q", True), ("setAbroad", "P", False), ("setAbroad", "R", False),
            ("setCounted", self.A, 0), ("setCounted", self.B, 5), ("setCounted", self.B, None),
            ("countedOf", self.A), ("countedOf", self.B),
        )  # fmt: skip
        self.assertEqual(kept, {"abroad": {"Q": True}, "countedLumpSums": {self.A: 0}})
        self.assertEqual(returned[-2:], [0, None])

    def test_an_equity_fund_until_another_type_is_chosen(self):
        returned, kept = self.entered(
            ("setType", "S", "mixed"), ("setType", "T", "other"), ("setType", "T", "equity"),
            *(("typeOf", security) for security in "STUV"), fundTypes={"V": "a type of another version"},
        )  # fmt: skip
        self.assertEqual(returned[3:], ["mixed", "equity", "equity", "equity"])
        self.assertEqual(kept, {"fundTypes": {"S": "mixed", "T": "equity", "V": "a type of another version"}})

    def test_the_tax_rates_and_the_base_rates(self):
        returned, kept = self.entered(
            ("taxPercent", "flatTax"), ("taxPercent", "surcharge"), ("taxRates",), ("taxRate",),
            ("setTaxPercent", "flatTax", 20), ("setTaxPercent", "surcharge", 10),
            ("taxPercent", "flatTax"), ("taxPercent", "surcharge"), ("taxRates",), ("taxRate",),
            ("setBaseRate", 2027, 3.1), ("setBaseRate", 2028, -0.5), ("setBaseRate", 2029, 1),
            ("setBaseRate", 2029, None), ("baseRateOf", 2027), ("baseRateOf", 2028), ("baseRateOf", 2029),
        )  # fmt: skip
        self.assertEqual(kept, {"flatTax": 20, "surcharge": 10, "baseRates": {"2027": 3.1, "2028": -0.5}})
        # the usual ones until others are entered, and both in one for what is estimated
        self.assertEqual(returned[:3], [None, None, RATES])
        self.assertAlmostEqual(returned[3], TAX_RATE)
        self.assertEqual(returned[6:9], [20, 10, {"flat": 0.2, "surcharge": 0.1}])
        self.assertAlmostEqual(returned[9], 0.22)
        self.assertEqual(returned[-3:], [3.1, -0.5, None])
        usual = (("setTaxPercent", "flatTax", None), ("setTaxPercent", "surcharge", None))
        self.assertEqual(self.entered(*usual, **kept)[1], {"baseRates": kept["baseRates"]})

    def test_a_bank_is_in_germany_unless_it_is_abroad(self):
        calls = [("isAbroad", portfolio) for portfolio in ("P", "Q", "R", "X")]
        # nothing is kept for P; what is kept for X is no choice
        returned, _ = self.entered(*calls, abroad={"Q": True, "R": False, "X": "yes"})
        self.assertEqual(returned, [False, True, False, False])

    def test_the_losses_of_a_year(self):
        def losses(company=None, other=None, external=0):
            # what is undefined is missing in the JSON
            found = {"company": company, "other": other, "external": external}
            return {name: value for name, value in found.items() if value is not None}

        returned, kept = self.entered(
            ("potsId", 2024, "P"), ("potsOf", "2024/P"),
            ("setPot", "2024/P", "company", 5), ("setPot", "2024/P", "other", 0), ("potsOf", "2024/P"),
            ("setPot", "2024/Q", "external", 7), ("potsOf", "2024/Q"),
            ("setPot", "2024/P", "company", None), ("potsOf", "2024/P"), ("setPot", "2024/Q", "external", None),
        )  # fmt: skip
        self.assertEqual(
            [value for value in returned if value is not None],
            ["2024/P", losses(), losses(5, 0), losses(external=7), losses(other=0)],
        )
        # zero is an entry, and where nothing is left there is none
        self.assertEqual(kept, {"lossPots": {"2024/P": {"other": 0}}})

        # a loss is never below zero
        entered = {"2024/P": {"company": -1, "other": "5", "external": -3}, "2025/P": 4, "2026/P": None}
        returned, _ = self.entered(*(("potsOf", name) for name in entered), lossPots=entered)
        self.assertEqual(returned, [losses()] * 3)

    def test_the_name_of_all_that_is_taxed_together(self):
        returned, kept = self.entered(("eventsId", "2024/P"), ("eventsId", "2024"))
        self.assertEqual((returned, kept), (["events/2024/P", "events/2024"], {}))

    def test_an_exemption_order_of_a_bank_and_what_was_used_of_it(self):
        returned, kept = self.entered(
            ("setOrder", self.A, 5), ("setOrder", "2025/P", 1000), ("setOrder", "sale0", 0), ("orderOf", self.A),
            ("orderOf", "2025/P"), ("orderOf", "sale0"), ("orderOf", self.B), ("setOrder", self.A, None),
            ("orderOf", self.A),
        )  # fmt: skip
        # nothing is entered: what is calculated counts
        self.assertEqual(returned[3:], [5, 1000, 0, None, None, None])
        self.assertEqual(kept, {"exemptionOrders": {"2025/P": 1000, "sale0": 0}})

        returned, _ = self.entered(
            ("orderOf", self.A), ("orderOf", self.B), exemptionOrders={self.A: -5, self.B: "7"}
        )
        self.assertEqual(returned, [None, None])

    def test_what_the_losses_cover_of_a_line(self):
        returned, kept = self.entered(
            ("setLosses", self.A, 5), ("setLosses", "sale0", 0), ("setLosses", self.B, 1), ("setLosses", self.B, None),
            ("lossesOf", self.A), ("lossesOf", "sale0"), ("lossesOf", self.B),
            sales=[SalesTest.sale(lot(1, 100))],
        )  # fmt: skip
        # zero is an entry: the losses cover nothing of it
        self.assertEqual((returned[4:], kept), ([5, 0, None], {"coveredLosses": {self.A: 5, "sale0": 0}}))
        # what is no amount of losses is no entry
        returned, _ = self.entered(("lossesOf", self.A), ("lossesOf", self.B), coveredLosses={self.A: -5, self.B: "7"})
        self.assertEqual(returned, [None, None])

    def test_the_losses_from_elsewhere_of_an_account_in_a_year_have_a_name(self):
        returned, _ = self.entered(("externalId", 2025, "P"), ("potsId", 2025, "P"))
        self.assertEqual(returned, ["external/2025/P", "2025/P"])

    def test_an_order_that_was_entered_in_another_place_is_given_to_its_account(self):
        """Beside the losses of a bank, and in one place for all banks abroad."""
        rows = [row("2024/P/S"), row("2023/Q/S")]

        def orders(abroad=(), pots=None, **own):
            entered = {"lossPots": pots or {}, "exemptionOrders": own, "abroad": {name: True for name in abroad}}
            kept = run(("ppTaxCalls", "ofEntries", (data(rows), entered, [])))[0]["entered"]
            return kept.get("lossPots", {}), kept.get("exemptionOrders", {})

        beside = {"2025/P": {"other": 30, "order": 100}, "2024/Q": {"order": 7}}
        self.assertEqual(orders(pots=beside), ({"2025/P": {"other": 30}}, {"2025/P": 100, "2024/Q": 7}))
        # what is entered where it belongs stays, and so does what was used for a security
        self.assertEqual(
            orders(pots=beside, **{"2025/P": 50, "2024/P/S": 20})[1], {"2025/P": 50, "2024/P/S": 20, "2024/Q": 7}
        )
        # the first account abroad that is there in this year gets the one of the tax return
        self.assertEqual(orders("PQ", **{"abroad/2025": 230, "abroad/2023": 5})[1], {"2025/P": 230, "2023/Q": 5})
        self.assertEqual(orders("Q", **{"abroad/2025": 230})[1], {"2025/Q": 230})
        self.assertEqual(orders("PQ", **{"abroad/2025": 230, "2025/P": 1})[1], {"2025/P": 1})
        # no account is abroad: it stays, and is found as what belongs to nothing
        self.assertEqual(orders(**{"abroad/2025": 230})[1], {"abroad/2025": 230})

    def test_the_losses_of_the_tax_return_are_given_to_its_accounts(self):
        """They were entered in one place for all banks abroad."""
        made = data(income=[income(2024, "P", 10), income(2023, "Q", 10), income(2025, "R", 10), income(2023, "S", 1)])
        losses = {
            "abroad/2023": {"external": 5},
            "abroad/2025": {"company": 70, "other": 0, "external": 8},
            # of an account in Germany
            "2025/S": {"other": 3},
        }
        abroad = {"P": True, "Q": True, "R": True}

        def kept(**entered):
            return run(("ppTaxCalls", "ofEntries", (made, entered, [])))[0]["entered"]["lossPots"]

        # the first one of those that are there in this year; the others start with nothing, which has to be said
        expected = {
            "2023/Q": {"external": 5},
            "2025/P": {"company": 70, "other": 0, "external": 8},
            "2025/Q": {"company": 0, "other": 0},
            "2025/R": {"company": 0, "other": 0},
            "2025/S": {"other": 3},
        }
        self.assertEqual(kept(lossPots=losses, abroad=abroad), expected)
        # once
        self.assertEqual(kept(lossPots=expected, abroad=abroad), expected)
        # the first one starts with what was entered, and the next one with nothing
        banks = self.results(made, lossPots=losses, abroad=abroad)["banks"][:2]
        first, second = (year_of(bank, 2025) for bank in banks)
        self.assertEqual((first["id"], first["carried"], first["external"]), ("2025/P", {"company": 70, "other": 0}, 8))
        self.assertEqual((second["id"], second["carried"], second["external"]), ("2025/Q", dict(company=0, other=0), 0))
        # no account is abroad: they stay, and are found as what belongs to nothing
        self.assertEqual(kept(lossPots=losses), losses)

    def test_an_exemption_order_can_be_entered_before_the_virtual_gain_is_made(self):
        """For the year that is not over: the tax on it is one of the next January."""
        made = data([row("2025/P/S", is_preliminary=True)], day="2025-12-31")
        results = self.results(made, exemptionOrders={"2025/P/S": 50})
        self.assert_figures(results["rows"][0], exempted=50, tax=5.27)
        self.assertNotIn("gone", [finding["kind"] for finding in results["findings"]])

    def test_the_orders_of_all_banks_are_added_up_year_by_year(self):
        # 70 of each are taxable, in the year after the one of the base rate
        made = data([row("2024/P/S"), row("2024/Q/S")])
        entered = {"2025/P": 100, "2025/Q": 40, "2026/Q": 5}
        orders = self.results(made, exemptionOrders=entered)["orders"]
        self.assertEqual(sorted(orders), ["2024", "2025", "2026", "2027"])
        self.assert_figures(orders["2024"], order=0, exempted=0, orderLeft=0)
        self.assert_figures(orders["2025"], order=140, exempted=110, orderLeft=30)
        self.assert_figures(orders["2026"], order=5, exempted=0, orderLeft=5)
        # more is entered for a line than the banks have
        more = self.results(made, exemptionOrders={"2025/P": 10, "2024/P/S": 60})["orders"]["2025"]
        self.assert_figures(more, order=10, exempted=60, orderLeft=-50)
        # all banks abroad have their amounts together: they count once
        abroad = self.results(made, exemptionOrders=entered, abroad={"P": True, "Q": True})["orders"]["2025"]
        self.assert_figures(abroad, order=140, exempted=140, orderLeft=0)

    def test_the_sum_of_the_orders_names_the_accounts_that_are_a_part_of_it(self):
        made = data([row("2024/P/S"), row("2024/Q/S")])

        def accounts(abroad=(), **entered):
            located = {name: True for name in abroad}
            orders = self.results(made, exemptionOrders=entered, abroad=located)["orders"]
            return [orders[year]["accounts"] for year in ("2024", "2025", "2026")]

        # nothing is entered, and nothing is used: no account has an amount in the sums
        self.assertEqual(accounts(), [[], [], []])
        # an amount that is entered counts, also if nothing uses it; the other bank has none, and used none
        self.assertEqual(accounts(**{"2025/P": 100, "2026/Q": 5}), [[], ["P"], ["Q"]])
        self.assertEqual(accounts(**{"2025/P": 100, "2025/Q": 40}), [[], ["P", "Q"], []])
        # in the order of the banks, which is the one of the file
        self.assertEqual(accounts(**{"2025/Q": 40, "2025/P": 100})[1], ["P", "Q"])
        # what is entered for a single line is used by its bank, also without an amount of the bank
        self.assertEqual(accounts(**{"2024/Q/S": 60})[1], ["Q"])
        # less than half a cent is shown as nothing
        self.assertEqual(accounts(**{"2025/P": 0.004, "2025/Q": 0.005})[1], ["Q"])

        # Abroad the amount is one for all: the second bank has it too, but it is a part of the sums only with an
        # amount of its own, or if it uses some of the one that is entered at the first
        self.assertEqual(accounts("PQ", **{"2025/P": 50})[1], ["P"])
        self.assertEqual(accounts("PQ", **{"2025/P": 100})[1], ["P", "Q"])
        self.assertEqual(accounts("PQ", **{"2025/P": 50, "2025/Q": 0.5})[1], ["P", "Q"])
        # and the first one is no part of them if the amount is the other's, and all of it is used there
        self.assertEqual(accounts("PQ", **{"2025/Q": 50, "2024/P/S": 0, "2024/Q/S": 50})[1], ["Q"])

    def test_the_loss_pots_of_all_banks_are_added_up_year_by_year(self):
        # two stocks: sold with a loss at one bank, and with a gain at the other
        made = data(sales=[EventsTest.sale(-90), EventsTest.sale(50, portfolio="Q")])
        entered = {"2025/P": {"other": 30, "external": 7}, "2025/Q": {"company": 4, "external": 20}}

        def pots(**abroad):
            results = self.results(made, lossPots=entered, fundTypes={"C": "company_share"}, **abroad)
            self.assertEqual(list(results["pots"]), ["2025", "2026", "2027"])
            return results["pots"]

        each = pots()
        # the gain uses what its own bank has: its 4 of stock losses, and the 20 from elsewhere
        self.assert_figures(each["2025"], companyStart=4, companyNew=90, companyUsed=4, company=90)
        self.assert_figures(each["2025"], otherStart=30, external=27, otherNew=0, otherUsed=20, other=37)
        # the next year starts with what this one left
        self.assert_figures(each["2026"], companyStart=90, company=90, otherStart=37, external=0, other=37)
        # and so does the year after the running one, in which nothing is booked yet
        self.assert_figures(each["2027"], companyStart=90, company=90, otherStart=37, external=0, other=37)

        # abroad as well: the loss of the one does not lower the gain of the other
        self.assertEqual(pots(abroad={"P": True, "Q": True}), each)

    def test_the_sum_of_the_loss_pots_names_the_accounts_that_are_a_part_of_it(self):
        # a gain on a fund at each of three banks, in the order of the file
        made = data(sales=[EventsTest.sale(50, portfolio=name) for name in "RPQ"])

        def accounts(**entered):
            pots = self.results(made, lossPots=entered, fundTypes={"C": "other"})["pots"]
            return [pots[year]["accounts"] for year in ("2025", "2026")]

        # no bank has losses, so none is named: a gain alone is no amount of the pots
        self.assertEqual(accounts(), [[], []])
        # losses at the start that the gain uses up; and losses that are left for the next year as well
        self.assertEqual(accounts(**{"2025/P": {"other": 50}}), [["P"], []])
        self.assertEqual(accounts(**{"2025/P": {"company": 3}}), [["P"], ["P"]])
        # losses from elsewhere, and in the order of the banks, which is the one of the file
        self.assertEqual(accounts(**{"2025/Q": {"external": 20}, "2025/R": {"other": 80}}), [["R", "Q"], ["R"]])
        # less than half a cent is shown as nothing
        self.assertEqual(accounts(**{"2025/P": {"other": 0.004}, "2025/Q": {"other": 0.005}}), [["Q"], []])
        # each of the figures counts: here only the new losses of the year, used up in it
        lost = data(sales=[EventsTest.sale(-40), EventsTest.sale(50), EventsTest.sale(50, portfolio="Q")])
        pots = self.results(lost, fundTypes={"C": "other"})["pots"]
        self.assert_figures(pots["2025"], otherStart=0, otherNew=40, otherUsed=40, other=0)
        self.assertEqual([pots[year]["accounts"] for year in ("2025", "2026")], [["P"], []])

    def test_the_order_of_a_year_that_has_not_begun(self):
        """The Vorabpauschale of the running year is taxed in the next January, with the order of that year."""
        made = data([row("2026/P/S", is_preliminary=True)], day="2026-12-31")
        results = self.results(made, exemptionOrders={"2027/P": 1000})
        self.assert_figures(results["rows"][0], exempted=70, tax=0)
        self.assert_figures(results["banks"][0]["years"][-1], year=2027, order=1000, exempted=70, orderLeft=930)
        self.assertNotIn("gone", [finding["kind"] for finding in results["findings"]])
        # nothing is taxed in the year after that one: its order belongs to nothing
        later = self.results(made, exemptionOrders={"2028/P": 1000})
        self.assertIn({"kind": "gone", "count": 1}, later["findings"])
        # no fund: the line of the year is there all the same, and nothing is used
        none = self.results(made, exemptionOrders={"2027/P": 1000}, fundTypes={"S": "company_share"})
        self.assert_figures(none["banks"][0]["years"][-1], year=2027, order=1000, exempted=0, orderLeft=1000)
        self.assertNotIn("gone", [finding["kind"] for finding in none["findings"]])

    def test_a_payment_is_added_and_removed(self):
        _, kept = self.entered(("add", self.A, "tax", 5), ("add", self.A, "tax", 5), ("add", self.B, "tax", None))
        self.assertEqual(
            kept, {"taxTransactions": {self.A: ["tax"], self.B: ["tax"]}, "taxAmounts": {self.A: {"tax": 5}}}
        )

        _, kept = self.entered(("remove", self.A, "tax"), payments=[payment("tax", 5, says_something=False)], **kept)
        self.assertEqual(kept, {"taxTransactions": {self.B: ["tax"]}})

    def test_what_a_payment_says_itself_is_removed_for_good_until_it_is_added(self):
        said = [payment("tax", 5, self.A)]
        returned, kept = self.entered(("remove", self.A, "tax"), ("saidBy", "tax"), payments=said)
        self.assertEqual(kept, {"removedTaxes": {self.A: ["tax"]}})
        self.assertEqual(returned[1], {"isNamed": True, "rows": []})

        _, kept = self.entered(("add", self.A, "tax", None), payments=said, **kept)
        self.assertEqual(kept, {"taxTransactions": {self.A: ["tax"]}})

    def test_an_amount_makes_an_automatic_payment_one_by_hand_and_none_automatic_again(self):
        said = [payment("tax", 30, self.A, self.B)]
        both = [self.A, self.B]
        _, kept = self.entered(("setPart", self.A, "tax", both, 0), payments=said)
        # the other row stays with it; zero is an amount
        self.assertEqual(
            kept, {"taxTransactions": {self.A: ["tax"], self.B: ["tax"]}, "taxAmounts": {self.A: {"tax": 0}}}
        )

        _, two = self.entered(("setPart", self.B, "tax", both, 4), payments=said, **kept)
        self.assertEqual(two["taxAmounts"], {self.A: {"tax": 0}, self.B: {"tax": 4}})
        _, one = self.entered(("setPart", self.A, "tax", both, None), payments=said, **two)
        self.assertEqual(one["taxAmounts"], {self.B: {"tax": 4}})
        _, none = self.entered(("setPart", self.B, "tax", both, None), payments=said, **one)
        self.assertEqual(none, {})

        # a payment that says nothing stays one by hand
        _, kept = self.entered(
            ("add", self.A, "tax", 4), ("setPart", self.A, "tax", [self.A], None),
            payments=[payment("tax", 30, self.A, is_named=False)],
        )  # fmt: skip
        self.assertEqual(kept, {"taxTransactions": {self.A: ["tax"]}})

    def test_deliveries_and_transfers(self):
        returned, kept = self.entered(
            ("setDelivery", "in", {"from": "out"}), ("deliveryOf", "in"), ("deliveryOf", "other"),
            ("setTaken", "moved", "old", 3), ("setTaken", "moved", "young", 1), ("setTaken", "moved", "young", None),
            ("takenOf", "moved", "old"), ("takenOf", "moved", "young"), ("takenOf", "other", "old"),
        )  # fmt: skip
        self.assertEqual(kept, {"deliveries": {"in": {"from": "out"}}, "transfers": {"moved": {"old": 3}}})
        self.assertEqual(returned[1:3] + returned[6:], [{"from": "out"}, {}, 3, None, None])

        _, kept = self.entered(("setDelivery", "in", None), ("setTaken", "moved", "old", None), **kept)
        self.assertEqual(kept, {})

    def test_a_remark_is_kept_until_it_is_emptied(self):
        returned, kept = self.entered(
            ("setRemark", self.A, " Asked the bank "), ("setRemark", "2024/P", "a"), ("setRemark", "2024/P", "  "),
            ("remarkOf", self.A), ("remarkOf", "2024/P"), ("remarkOf", self.B),
            remarks={self.B: 5},
        )  # fmt: skip
        self.assertEqual(kept, {"remarks": {self.A: "Asked the bank", self.B: 5}})
        # what is no text is no remark
        self.assertEqual(returned[3:], ["Asked the bank", "", ""])

    def test_entries_that_belong_to_nothing_can_be_taken_out(self):
        file = dict(
            payments=[payment("tax", 5)],
            sales=[SalesTest.sale(lot(1, 100))],
            income=[income(2025, "P", 10)],
            arrivals=[{"id": "in", "sources": ["out"]}, {"id": "in2", "sources": ["out"]}],
            departures=[{"id": "moved", "choices": ["old", "young"]}],
            booked=["old", "young", "moved"],
        )
        good = {
            # also of the next year, which has a line for what is carried into it
            "lossPots": {"2024/P": {"company": 5}, "2026/Q": {"other": 0}, "2027/P": {"external": 2}},
            # of a bank in a year, and what was used of it for a Vorabpauschale, a sale and an income
            "exemptionOrders": {self.A: 5, "2024/P": 1000, "2026/Q": 0, "sale0": 3, "income0": 0},
            # the same of the losses
            "coveredLosses": {self.A: 5, "sale0": 3, "income0": 0},
            "countedLumpSums": {self.A: 0},
            "taxTransactions": {self.A: ["tax"], "sale0": ["tax"]},
            "taxAmounts": {self.A: {"tax": 5}, "sale0": {"tax": 3}},
            "deliveries": {"in": {"from": "out"}, "in2": {"on": "2020-01-01"}},
            "transfers": {"moved": {"old": 3}},
            # a security, its bank, a payment, a sale, all sales of a bank, its loss pots, and a tranche
            "remarks": {
                self.A: "a", "2024/P": "b", "tax": "c", "sale0": "d", "events/2025/P": "e", "pots/2025/P": "f",
                "tranche/old": "g", "external/2026/P": "h", "pots/2024": "i",
            },
        }
        self.assertEqual(self.entered(("gone",), **file, **good)[0], [[]])

        def with_gone(name, more):
            return {**good, name: {**good.get(name, {}), **more}}

        for name, more in (
            # before the first year of the securities account, after the next one, and one that is gone
            ("lossPots", {"2023/P": {"company": 1}}),
            ("lossPots", {"2028/P": {"company": 1}}),
            # entered for all banks abroad together, and no bank is abroad
            ("lossPots", {"abroad/2025": {"external": 1}}),
            ("lossPots", {"2024/R": {"company": 1}}),
            ("countedLumpSums", {"2020/P/S": 0}),
            ("coveredLosses", {"2020/P/S": 1}),
            ("coveredLosses", {"gone": 1}),
            # only of a single line
            ("coveredLosses", {"2024/P": 1}),
            ("coveredLosses", {"external/2025/P": 1}),
            ("exemptionOrders", {"2020/P/S": 1}),
            ("exemptionOrders", {"2023/P": 1}),
            ("exemptionOrders", {"abroad/2025": 1}),
            # of the next year, in which nothing is taxed: the loss pots have a line for it, the order has none
            ("exemptionOrders", {"2027/P": 1}),
            ("exemptionOrders", {"2028/P": 1}),
            ("exemptionOrders", {"gone": 1}),
            ("taxTransactions", {"2020/P/S": ["tax"]}),
            ("taxTransactions", {self.A: ["tax", "gone"]}),
            # no tax is owed for losses from elsewhere
            ("taxTransactions", {"external/2025/P": ["tax"]}),
            ("taxAmounts", {"external/2025/P": {"tax": 1}}),
            ("taxAmounts", {"2020/P/S": {"tax": 1}}),
            ("deliveries", {"gone": {"from": "out"}}),
            ("transfers", {"gone": {"old": 1}}),
            ("transfers", {"moved": {"old": 3, "gone": 1}}),
            ("remarks", {"2020/P/S": "x"}),
            ("remarks", {"2024/R": "x"}),
            ("remarks", {"events/2023/P": "x"}),
            ("remarks", {"external/2028/P": "x"}),
            ("remarks", {"pots/2023/P": "x"}),
            ("remarks", {"pots/old": "x"}),
            ("remarks", {"pots/2023": "x"}),
            ("remarks", {"external/2025": "x"}),
            ("remarks", {"tranche/gone": "x"}),
            ("remarks", {"tranche/2024/P": "x"}),
            # a tranche is meant only with its kind
            ("remarks", {"old": "x"}),
            # of a tax return, and no bank is abroad
            ("remarks", {"abroad/2024": "x"}),
            ("remarks", {"return/2025": "x"}),
            ("remarks", {"gone": "x"}),
        ):
            with self.subTest(name=name, more=more):
                (gone, _), kept = self.entered(("gone",), ("forgetGone",), **file, **with_gone(name, more))
                self.assertEqual(len(gone), 1)
                self.assertEqual(kept, good)

        # the delivery it came from is gone: it is a purchase of its day again
        (gone, _), kept = self.entered(
            ("gone",), ("forgetGone",), **file, **with_gone("deliveries", {"in": {"from": "gone"}})
        )
        self.assertEqual((len(gone), kept["deliveries"]), (1, {"in2": {"on": "2020-01-01"}}))

    def test_a_remark_beside_all_sales_of_a_year_that_has_not_begun(self):
        sales = [SalesTest.sale(lot(1, 100), year=2028)]
        gone = self.entered(("gone",), sales=sales, remarks={"events/2028/P": "x"})[0]
        self.assertEqual(gone, [[]])

    def test_the_remark_of_a_tax_return_is_given_to_the_first_of_its_banks(self):
        """It was one for all banks abroad."""
        file = dict(sales=[SalesTest.sale(lot(1, 100))], income=[income(2025, "Q", 10), income(2024, "Q", 10)])
        remarks = {"abroad/2024": "a", "return/2025": "b", "return/2024": "c", "return/2023": "d", self.A: "e"}

        def kept(entered, *abroad):
            return self.entered(**file, remarks=dict(entered), abroad={name: True for name in abroad})[1]["remarks"]

        rows = {"2024/P": "a", self.A: "e"}
        both = {**rows, "events/2025/P": "b", "events/2024/Q": "c", "return/2023": "d"}
        self.assertEqual(kept(remarks, "P", "Q"), both)
        # once
        self.assertEqual(kept(both, "P", "Q"), both)
        # the first one that is abroad
        self.assertEqual(kept({"return/2025": "b"}, "Q"), {"events/2025/Q": "b"})
        # a remark that is there already stays
        self.assertEqual(kept({"abroad/2024": "a", "2024/P": "own"}, "P"), {"2024/P": "own; a"})
        # none is abroad
        self.assertEqual(kept(remarks), remarks)

    def test_what_is_kept_and_is_no_entry_does_no_harm(self):
        garbage = {
            "fundTypes": ["S"], "abroad": "all", "lossPots": 7,
            "countedLumpSums": {self.A: "5"}, "exemptionOrders": {self.A: None},
            "taxTransactions": {self.A: "tax"}, "taxAmounts": {self.A: 3}, "removedTaxes": 4,
            "flatTax": "high", "surcharge": [5], "taxRate": 30, "baseRates": "none", "owedTaxes": {"sale0": "5"},
            "transfers": {"moved": None}, "deliveries": {"in": 3, "in2": None},
        }  # fmt: skip
        made = data(
            [row(self.A)],
            [payment("tax", 18.46, self.A)],
            sales=[{**SalesTest.sale(lot(1, 100)), "booked": 7.38}],
            arrivals=[{"id": name, "sources": [], "isLikelyMoved": True} for name in ("in", "in2")],
            departures=[{"id": "moved", "choices": ["old"]}],
        )
        results = self.results(made, **garbage)
        self.assert_figures(results["rows"][0], lumpSum=100, tax=18.46, paid=18.46, status="paid", isEntered=False)
        self.assert_figures(results["events"][0], tax=7.38, status="paid")
        self.assertEqual([finding["kind"] for finding in results["findings"]], ["delivery", "delivery"])


if __name__ == "__main__":
    unittest.main()
