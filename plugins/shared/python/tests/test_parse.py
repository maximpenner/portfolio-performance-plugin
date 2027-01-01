import io
import unittest
from datetime import date, datetime
from decimal import Decimal

from support import load_document, load_raw

from parse import Money, Quote, TransactionKind, UnitKind, UnsupportedInput, parse_document, read_document


class DocumentTest(unittest.TestCase):
    def setUp(self):
        self.document = load_document()

    def test_reads_gui_and_file(self):
        self.assertEqual(self.document.gui.locale, "en-US")
        self.assertEqual(self.document.gui.format.decimal_separator, ".")
        self.assertEqual(self.document.gui.format.grouping_separator, ",")
        self.assertEqual(self.document.gui.format.date_pattern, "MM/dd/yyyy")
        self.assertEqual(self.document.gui.theme, "light")
        self.assertEqual(self.document.gui.colors["background"], "#ffffff")
        self.assertEqual(self.document.gui.today, date(2024, 12, 31))
        self.assertEqual(self.document.gui.reporting_period.start, date(2023, 12, 31))
        self.assertEqual(self.document.file.base_currency, "EUR")

    def test_reads_prices_oldest_first(self):
        security = self.document.securities[0]
        self.assertEqual(len(security.prices), 4)
        self.assertEqual(security.prices[0], Quote(date(2023, 1, 2), Decimal("50")))
        self.assertEqual(security.prices[2], Quote(date(2024, 1, 2), Decimal("58.5")))

    def test_last_price_is_the_newest_of_the_history_and_the_one_fetched_last(self):
        raw = load_raw()
        del raw["securities"][0]["latest"]
        only_history = parse_document(raw).securities[0]
        self.assertIsNone(only_history.latest)
        self.assertEqual(only_history.last_price, Quote(date(2024, 12, 30), Decimal("66")))

        raw["securities"][0]["latest"] = {"date": "2024-12-31", "value": 67.5, "high": 68}
        newer = parse_document(raw).securities[0]
        self.assertEqual(newer.latest, Quote(date(2024, 12, 31), Decimal("67.5")))
        self.assertEqual(newer.last_price, newer.latest)

        # on the same day the one fetched last counts
        raw["securities"][0]["latest"] = {"date": "2024-12-30", "value": 66.5}
        self.assertEqual(parse_document(raw).securities[0].last_price.value, Decimal("66.5"))

        # an old one does not replace the history
        raw["securities"][0]["latest"] = {"date": "2024-06-28", "value": 60}
        self.assertEqual(parse_document(raw).securities[0].last_price.value, Decimal("66"))

        # neither does one without a date: it belongs to no day
        raw["securities"][0]["latest"] = {"value": 60}
        undated = parse_document(raw).securities[0]
        self.assertIsNone(undated.latest)
        self.assertEqual(undated.last_price.value, Decimal("66"))

        raw["securities"][0]["prices"] = []
        del raw["securities"][0]["latest"]
        self.assertIsNone(parse_document(raw).securities[0].last_price)

    def test_reads_exchange_rates_oldest_first(self):
        (rates,) = self.document.exchange_rates
        self.assertEqual((rates.base, rates.term), ("EUR", "USD"))
        self.assertEqual(
            rates.rates,
            (Quote(date(2023, 1, 2), Decimal("1.07")), Quote(date(2024, 2, 29), Decimal("1.08"))),
        )

    def test_reads_what_the_page_of_the_plugin_kept(self):
        self.assertEqual(self.document.plugin_state, {"limit": 1000, "shown": ["a", "b"]})

    def test_nothing_kept_yet(self):
        raw = load_raw()
        del raw["pluginState"]

        self.assertIsNone(parse_document(raw).plugin_state)

    def test_reads_the_shares_portfolio_performance_counts_itself(self):
        statement = self.document.statement_of_assets

        self.assertEqual(statement.date, date(2024, 12, 31))
        (position,) = statement.positions
        self.assertEqual(position.portfolio.name, "Depot")
        self.assertEqual(position.security.uuid, "S1")
        self.assertEqual(position.shares, Decimal("1.5"))

    def test_sections_that_were_not_asked_for_are_empty(self):
        raw = load_raw()
        del raw["exchangeRates"]
        del raw["statementOfAssets"]
        del raw["securities"][0]["prices"]

        document = parse_document(raw)
        self.assertEqual(document.exchange_rates, ())
        self.assertIsNone(document.statement_of_assets)
        self.assertEqual(document.securities[0].prices, ())

    def test_stops_if_portfolio_performance_could_not_build_a_section(self):
        raw = load_raw()
        del raw["securities"]
        raw["errors"] = [{"section": "securities", "message": "java.lang.IllegalStateException"}]

        with self.assertRaisesRegex(UnsupportedInput, r"securities \(java.lang.IllegalStateException\)"):
            parse_document(raw)

    def test_names_sections_it_does_not_read_itself(self):
        raw = load_raw()
        raw["errors"] = [{"section": "atOpening", "message": "x"}]

        self.assertEqual(parse_document(raw).errors, (("atOpening", "x"),))

    def test_rejects_other_versions(self):
        for version in (None, 3, "3", "0.1", "0.0.9", "1.0.0", "v0.1.0"):
            raw = dict(load_raw(), apiVersion=version)
            with self.assertRaisesRegex(UnsupportedInput, "apiVersion %s, but apiVersion 0.1.0" % version):
                parse_document(raw)

        with self.assertRaises(UnsupportedInput):
            read_document(io.StringIO("{}"))

    def test_rejects_a_version_that_portfolio_performance_does_not_read(self):
        # VersionNumber.java: a number has no leading zero and at most six digits
        for version in ("00.1.0", "0.01.0", "0.1.00", "0.1000000.0", "0.1.1000000", "0,1,0"):
            with self.assertRaisesRegex(UnsupportedInput, "apiVersion %s, but apiVersion 0.1.0" % version):
                parse_document(dict(load_raw(), apiVersion=version))

        highest = "0.999999.999999"
        self.assertEqual(parse_document(dict(load_raw(), apiVersion=highest)).api_version, highest)

    def test_reads_what_was_added_or_corrected_later(self):
        for version in ("0.1.0", "0.1.1", "0.2.0", "0.10.0"):
            self.assertEqual(parse_document(dict(load_raw(), apiVersion=version)).api_version, version)

    def test_rejects_input_that_is_not_json(self):
        with self.assertRaises(UnsupportedInput):
            read_document(io.StringIO("<html>"))


class TransactionsTest(unittest.TestCase):
    def setUp(self):
        self.transactions = {t.uuid: t for t in load_document().transactions}

    def test_every_event_is_one_transaction(self):
        self.assertEqual(
            sorted(self.transactions),
            sorted(["t1", "t3", "t4", "t6", "t7", "t9", "t10", "t11", "t12"]),
        )

    def test_transactions_are_ordered_by_time(self):
        moments = [t.date_time for t in load_document().transactions]
        self.assertEqual(moments, sorted(moments))

    def test_purchase_knows_both_accounts(self):
        purchase = self.transactions["t3"]
        self.assertIs(purchase.kind, TransactionKind.PURCHASE)
        self.assertEqual(purchase.portfolio.name, "Depot")
        self.assertEqual(purchase.account.name, "Cash EUR")
        self.assertEqual(purchase.security.isin, "DE0000000001")
        self.assertEqual(purchase.shares, Decimal("10"))
        self.assertEqual(purchase.amount, Money(Decimal("505"), "EUR"))

    def test_units_are_kept_with_exact_amounts(self):
        sale = self.transactions["t6"]
        self.assertEqual(sale.date_time, datetime(2024, 2, 1, 9, 30))
        self.assertEqual([u.amount.amount for u in sale.units_of(UnitKind.FEE)], [Decimal("5")])
        self.assertEqual([u.amount.amount for u in sale.units_of(UnitKind.TAX)], [Decimal("7")])

        dividend = self.transactions["t4"]
        self.assertEqual(dividend.amount.amount, Decimal("7.5"))
        self.assertEqual(dividend.ex_date, date(2023, 5, 30))

    def test_transfer_is_seen_from_the_sending_side(self):
        transfer = self.transactions["t7"]
        self.assertIs(transfer.kind, TransactionKind.CASH_TRANSFER)
        self.assertEqual(transfer.account.name, "Cash EUR")
        self.assertEqual(transfer.target_account.name, "Cash USD")
        self.assertEqual(transfer.target_amount, Money(Decimal("108"), "USD"))

    def test_nothing_dangles_in_a_file_that_is_whole(self):
        self.assertEqual([t.dangling for t in self.transactions.values()], [()] * 9)

    def test_what_the_file_does_not_have_is_none_and_named(self):
        raw = load_raw()
        purchase, transfer = raw["transactions"][1], raw["transactions"][4]
        purchase.update(security="gone", portfolio="gone", account="gone")
        transfer.update(targetAccount="gone")
        raw["transactions"].append(dict(transfer, uuid="t13", type="SECURITY_TRANSFER", targetPortfolio="gone"))

        transactions = {t.uuid: t for t in parse_document(raw).transactions}

        broken = transactions["t3"]
        self.assertEqual(broken.dangling, ("security", "account", "portfolio"))
        self.assertEqual((broken.security, broken.account, broken.portfolio), (None, None, None))

        self.assertEqual(transactions["t7"].dangling, ("target_account",))
        self.assertIsNone(transactions["t7"].target_account)
        self.assertEqual(transactions["t7"].account.name, "Cash EUR")

        self.assertEqual(transactions["t13"].dangling, ("target_account", "target_portfolio"))

    def test_what_the_input_does_not_name_is_none_but_does_not_dangle(self):
        deposit = self.transactions["t1"]

        self.assertEqual((deposit.security, deposit.portfolio, deposit.dangling), (None, None, ()))

    def test_transaction_without_a_date_is_named(self):
        raw = load_raw()
        del raw["transactions"][0]["dateTime"]

        with self.assertRaisesRegex(UnsupportedInput, "%s has no date" % raw["transactions"][0]["uuid"]):
            parse_document(raw)


class UnknownTypesTest(unittest.TestCase):
    """A newer Portfolio Performance may book types this library has never seen."""

    def test_unknown_transaction_type_is_named(self):
        raw = load_raw()
        deposit = raw["transactions"][0]
        deposit["type"] = "BARTER"

        with self.assertRaises(UnsupportedInput) as raised:
            parse_document(raw)

        message = str(raised.exception)
        for part in ("'BARTER'", deposit["uuid"], "DEPOSIT"):
            self.assertIn(part, message)

    def test_unknown_part_of_an_amount_is_named(self):
        raw = load_raw()
        dividend = next(t for t in raw["transactions"] if t.get("units"))
        dividend["units"][0]["type"] = "TIP"

        with self.assertRaises(UnsupportedInput) as raised:
            parse_document(raw)

        self.assertIn("'TIP'", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
