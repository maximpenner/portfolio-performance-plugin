"""What the page hands to its scripts."""

import unittest
from dataclasses import replace
from decimal import Decimal as D

from example import CASH, ETF, P, Q, SALE, example
from page_parts import data_of, render
from support import BUY, DELIVERY_IN, DELIVERY_OUT, SELL, TRANSFER, booking, document, load_document, portfolio
from support import with_entries

from builders import dollars
from parse import TransactionKind as Kind


def data(file) -> dict:
    return data_of(render(file))


class FileTest(unittest.TestCase):
    def test_what_is_entered_is_kept_for_the_file(self):
        file = load_document()
        self.assertEqual(data(file)["file"], "small")

        saved = replace(file, file=replace(file.file, path="/home/me/small.xml"))
        self.assertEqual(data(saved)["file"], "/home/me/small.xml")

    def test_the_law_and_the_running_year(self):
        made = data(example())

        self.assertEqual((made["day"], made["year"]), ("2025-06-01", 2025))
        self.assertEqual((made["taxRates"], made["currency"]), ({"flatTax": 0.25, "surcharge": 0.055}, "EUR"))
        self.assertEqual(made["defaultType"], "equity")
        self.assertEqual(
            {name: (one["taxFree"], one["isCompanyShare"]) for name, one in made["types"].items()},
            {
                "equity": (0.3, False),
                "mixed": (0.15, False),
                "real_estate": (0.6, False),
                "foreign_real_estate": (0.8, False),
                "other": (0, False),
                # no funds
                "company_share": (None, True),
                "not_a_fund": (None, False),
            },
        )

    def test_the_names_of_everything_a_script_writes(self):
        # of the cash accounts only the one with a payment
        self.assertEqual(
            data(example())["names"], {"P": "Depot P", "Q": "Depot Q", "S": "Example ETF", "A": "Cash A"}
        )


class RowsTest(unittest.TestCase):
    def test_a_vorabpauschale_that_is_not_rounded(self):
        rows = {row["id"]: row for row in data(example())["rows"]}

        self.assertEqual(list(rows), ["2023/P/S", "2024/P/S", "2024/Q/S", "2025/P/S", "2025/Q/S"])
        self.assertEqual(
            rows["2023/P/S"],
            {
                "id": "2023/P/S",
                "year": 2023,
                "receivedIn": 2024,
                "returnPaidIn": 2025,
                # the first working day of the year after the one of the base rate
                "day": "2024-01-02",
                "date": "01/02/2024",
                "portfolio": "P",
                "security": "S",
                # ten months of 100 shares, four of 50
                "countedShares": 100.0,
                "lumpSum": 169.575,
                "isPreliminary": False,
            },
        )
        self.assertTrue(rows["2025/P/S"]["isPreliminary"])

    def test_one_that_cannot_be_calculated(self):
        unpriced = replace(ETF, prices=())
        bought = booking(BUY, "2023-03-10", "100", unpriced, P, amount="10000")
        self.assertIsNone(data(document([bought], "2024-06-01"))["rows"][0]["lumpSum"])


class PaymentsTest(unittest.TestCase):
    def test_with_what_it_says_itself(self):
        (payment,) = data(example())["payments"]
        details = payment.pop("details")

        self.assertEqual(
            payment,
            {
                "id": "tax",
                "reference": "ppta-tax",
                "amount": 31.31,
                "isTax": True,
                "security": "S",
                "account": "A",
                "assignment": {
                    "isNamed": True,
                    "isInTime": True,
                    "year": 2023,
                    "rows": ["2023/P/S"],
                    "obstacle": None,
                },
                # the year is written in its note
                "assignmentAbroad": None,
                "date": "01/15/2024",
                "kind": "Taxes",
                "subject": "Example ETF",
                "money": "31.31 EUR",
            },
        )
        self.assertIn(["Note", "Vorabpauschale 2023"], details)
        # a third part: a click copies it
        self.assertEqual(details[-1][:2], ["Reference", "ppta-tax"])
        self.assertEqual(len(details[-1]), 3)

    def test_without_a_year_in_its_note_it_depends_on_the_bank(self):
        paid = booking(Kind.TAX, "2025-08-14", None, ETF, amount="1", uuid="other", account=CASH, note="Vorabpauschale")
        (_, payment) = data(example(paid))["payments"]
        said = [payment[name] for name in ("assignment", "assignmentAbroad")]
        self.assertEqual([one["year"] for one in said], [2024, 2023])
        self.assertEqual([one["rows"] for one in said], [["2024/P/S"], ["2023/P/S"]])

    def test_a_note_cannot_end_the_script_with_the_data(self):
        note = "</script><b>Vorabpauschale</b>"
        paid = booking(Kind.TAX, "2025-01-15", None, ETF, amount="1", uuid="other", account=CASH, note=note)
        html = render(example(paid))

        self.assertNotIn(note, html)
        self.assertIn(["Note", note], data_of(html)["payments"][1]["details"])

    def test_one_that_cannot_be_assigned(self):
        paid = booking(Kind.TAX, "2025-01-15", None, amount="1", uuid="other", account=CASH, note="Vorabpauschale")
        (_, payment) = data(example(paid))["payments"]
        self.assertEqual(
            payment["assignment"],
            {"isNamed": True, "isInTime": False, "year": 2024, "rows": [], "obstacle": "no_security"},
        )

        income_tax = replace(paid, note="Income tax")
        self.assertIsNone(data(example(income_tax))["payments"][1]["assignment"])

    def test_one_without_a_cash_account(self):
        """The file names one that it does not have."""
        paid = booking(Kind.TAX, "2025-01-15", None, ETF, amount="1", uuid="other")
        made = data(example(paid))
        self.assertIsNone(made["payments"][1]["account"])
        self.assertEqual(set(made["names"]), {"P", "Q", "S", "A"})


class PositionsTest(unittest.TestCase):
    def test_a_position_with_its_tranches(self):
        first, second = data(example())["positions"]
        lots = first.pop("lots")

        self.assertEqual(
            first,
            {
                "id": "P/S",
                "portfolio": "P",
                "security": "S",
                "price": 140.0,
                "lastPrice": 140.0,
                "priceCurrency": "EUR",
                "rate": 1.0,
            },
        )
        self.assertEqual([(lot["shares"], lot["cost"]) for lot in lots], [(40.0, 100.0), (50.0, 108.0)])
        self.assertEqual((second["id"], len(second["lots"])), ("Q/S", 1))

    def test_the_years_of_a_tranche_by_their_place_and_their_months(self):
        made = data(example())
        (moved,) = made["positions"][1]["lots"]

        self.assertEqual(
            [(made["rows"][place]["id"], months) for place, months in moved["years"]],
            # held by the first bank at the end of 2023, by the second one a year later
            [("2023/P/S", 10), ("2024/Q/S", 12)],
        )

    def test_the_running_year_is_apart(self):
        made = data(example())
        lots = [lot for position in made["positions"] for lot in position["lots"]]

        self.assertEqual(
            [(made["rows"][lot["running"][0]]["id"], lot["running"][1]) for lot in lots],
            [("2025/P/S", 12), ("2025/P/S", 12), ("2025/Q/S", 12)],
        )

    def test_what_the_window_of_a_tranche_shows(self):
        (moved,) = data(example())["positions"][1]["lots"]

        self.assertEqual(
            (moved["acquired"], moved["origin"], moved["price"]), ("03/10/2023", "Purchase", "100.0000 EUR")
        )
        self.assertEqual(
            moved["history"],
            [
                ["05/20/2025", "Sell", "Depot Q", "\u221230", "30"],
                [
                    "06/10/2024",
                    "Securities transfer",
                    "Depot P \u2192 Depot Q",
                    "60",
                    "Depot P: 40 \u00b7 Depot Q: 60",
                ],
                ["03/10/2023", "Buy", "Depot P", "+100", "100"],
            ],
        )

    def test_a_price_and_a_purchase_in_another_currency(self):
        dollar_fund = replace(ETF, currency="USD")
        rates = dollars(("2023-01-01", "1.25"), ("2025-01-01", "1.12"))
        bought = booking(BUY, "2023-03-10", "10", dollar_fund, P, amount="1250", currency="USD")

        (position,) = data(document([bought], "2025-06-01", exchange_rates=rates))["positions"]
        self.assertEqual((position["lastPrice"], position["priceCurrency"]), (140.0, "USD"))
        # today's rate for the price, that of its day for the purchase
        self.assertAlmostEqual(position["price"], 125)
        self.assertAlmostEqual(position["rate"], 1 / 1.12)
        self.assertAlmostEqual(position["lots"][0]["cost"], 100)
        self.assertEqual(position["lots"][0]["price"], "125.0000 USD")

        (position,) = data(document([bought], "2025-06-01"))["positions"]
        self.assertEqual((position["price"], position["rate"], position["lots"][0]["cost"]), (None, None, None))

    def test_shares_nobody_knows_the_purchase_of(self):
        # out of a securities account that did not hold them
        moved = booking(TRANSFER, "2024-06-10", "60", ETF, P, to=Q)
        (position,) = data(document([moved], "2025-06-01"))["positions"]

        self.assertEqual((position["portfolio"], position["lots"][0]["cost"]), ("Q", None))
        self.assertEqual(position["lots"][0]["price"], "\u2013")
        self.assertEqual(position["lots"][0]["origin"], "Transfer of shares the sending account did not hold")

    def test_shares_that_were_bought_before_they_were_delivered(self):
        delivered = booking(DELIVERY_IN, "2024-03-01", "10", ETF, P, amount="1500", uuid="in")
        sold = booking(SELL, "2025-05-20", "4", ETF, P, amount="560")
        before = {"in": {"on": "2020-05-06", "cost": D(80), "lumpSums": D("1.5")}}
        made = data(with_entries(document([delivered, sold], "2025-06-01"), deliveries=before))

        for lot in (made["positions"][0]["lots"][0], made["sales"][0]["lots"][0]):
            self.assertEqual((lot["cost"], lot["earlier"]), (80.0, 1.5))

    def test_a_purchase_before_2018(self):
        old = booking(BUY, "2017-03-10", "1", ETF, P, amount="100")
        self.assertTrue(data(document([old], "2025-06-01"))["positions"][0]["lots"][0]["isOld"])


class SalesTest(unittest.TestCase):
    def test_a_sale_with_the_shares_it_took(self):
        made = data(example(until=SALE))
        (sale,) = made["sales"]
        (lot,) = sale.pop("lots")

        self.assertEqual(
            sale,
            {
                "id": "sale",
                "year": 2025,
                "day": "2025-05-20",
                "date": "05/20/2025",
                "kind": "Sell",
                "portfolio": "Q",
                "security": "S",
                # of one share
                "proceeds": 140.0,
                "booked": 0.0,
                "isCovered": True,
            },
        )
        years = lot.pop("years")
        self.assertEqual(lot, {"shares": 30.0, "cost": 100.0, "earlier": 0.0})
        self.assertEqual([made["rows"][place]["id"] for place, _ in years], ["2023/P/S", "2024/Q/S"])

    def test_the_tax_that_was_booked_with_it(self):
        bought = booking(BUY, "2023-03-10", "10", ETF, P, amount="1000")
        sold = booking(SELL, "2024-03-10", "10", ETF, P, amount="1190", tax="10", currency="USD")
        rates = dollars(("2024-03-08", "1.25"))

        (sale,) = data(document([bought, sold], "2025-06-01", exchange_rates=rates))["sales"]
        # what arrived was less by it, and both are in the currency of the file
        self.assertEqual((sale["proceeds"], sale["booked"]), (96.0, 8.0))
        (sale,) = data(document([bought, sold], "2025-06-01"))["sales"]
        self.assertEqual((sale["proceeds"], sale["booked"]), (None, None))

    def test_more_than_there_was(self):
        bought = booking(BUY, "2023-03-10", "1", ETF, P, amount="100")
        sold = booking(SELL, "2024-03-10", "2", ETF, P, amount="200")
        self.assertFalse(data(document([bought, sold], "2025-06-01"))["sales"][0]["isCovered"])


class LossesTest(unittest.TestCase):
    """What is set off against losses besides the sales and the Vorabpauschale, and from which year on."""

    def test_a_dividend_and_interest(self):
        dividend = booking(Kind.DIVIDEND, "2024-07-01", "100", ETF, amount="8", tax="2", uuid="d", account=CASH)
        interest = booking(Kind.INTEREST, "2024-12-31", None, amount="5", uuid="i", account=CASH)

        self.assertEqual(
            data(example(dividend, interest))["income"],
            [
                {
                    "id": "d",
                    "year": 2024,
                    "day": "2024-07-01",
                    "date": "07/01/2024",
                    "kind": "Dividend",
                    "portfolio": "P",
                    "security": "S",
                    # before the tax
                    "amount": 10.0,
                    # the tax the bank took with it
                    "booked": 2.0,
                },
                {
                    "id": "i",
                    "year": 2024,
                    "day": "2024-12-31",
                    "date": "12/31/2024",
                    "kind": "Interest",
                    "portfolio": "P",
                    "security": None,
                    "amount": 5.0,
                    "booked": 0.0,
                },
            ],
        )

    def test_the_first_year_of_each_account(self):
        self.assertEqual(data(example())["firstYears"], {"P": 2023, "Q": 2024})
        # interest before the first purchase
        interest = booking(Kind.INTEREST, "2021-12-31", None, amount="5", account=CASH)
        self.assertEqual(data(example(interest))["firstYears"], {"P": 2021, "Q": 2024})
        # no losses were carried over before the flat tax
        old = booking(BUY, "2006-03-10", "1", ETF, P, amount="100")
        self.assertEqual(data(document([old], "2025-06-01"))["firstYears"], {"P": 2009})


class MovesTest(unittest.TestCase):
    """The scripts need them to find entries that belong to nothing any more, and deliveries that look like a move."""

    def test_deliveries_with_what_they_can_have_come_from(self):
        out = booking(DELIVERY_OUT, "2024-07-01", "7", ETF, P, uuid="out")
        arrived = booking(DELIVERY_IN, "2024-07-08", "7", ETF, portfolio("R"), amount="800", uuid="in")

        self.assertEqual(
            data(example(out, arrived))["arrivals"],
            [
                {
                    "id": "in",
                    "date": "07/08/2024",
                    "portfolio": "R",
                    "security": "S",
                    "sources": ["out"],
                    "isLikelyMoved": True,
                }
            ],
        )

        arrived = replace(arrived, shares=D(6))
        self.assertFalse(data(example(out, arrived))["arrivals"][0]["isLikelyMoved"])

    def test_transfers_with_the_purchases_they_could_take(self):
        self.assertEqual(data(example())["departures"], [{"id": "move", "choices": ["first", "second"]}])

    def test_the_transactions_a_remark_on_a_tranche_can_be_for(self):
        # the payment brings no shares
        self.assertEqual(data(example())["booked"], ["first", "second", "move", "sale"])


if __name__ == "__main__":
    unittest.main()
