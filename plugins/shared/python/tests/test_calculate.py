import unittest
from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal as D
from typing import Optional

import support  # noqa: F401 - sets the import path

from calculate import (
    Change,
    Currencies,
    References,
    changes_of,
    fees_of,
    in_booking_order,
    moves_shares,
    take,
    taxes_of,
)
from parse import ExchangeRates, Money, Portfolio, Quote, Security, Transaction, TransactionKind, Unit, UnitKind

Kind = TransactionKind

S = Security(uuid="S", name="Example ETF", currency="EUR", isin=None, wkn=None, ticker=None, retired=False)
P = Portfolio(uuid="P", name="Depot P", retired=False, reference_account=None)
Q = Portfolio(uuid="Q", name="Depot Q", retired=False, reference_account=None)
R = Portfolio(uuid="R", name="Depot R", retired=False, reference_account=None)


def booking(kind: Kind, when: str, shares: Optional[str], at: Optional[Portfolio] = P, to=None, of=S) -> Transaction:
    return Transaction(
        uuid="%s %s %s" % (kind.value, when, shares),
        kind=kind,
        date_time=datetime.fromisoformat(when),
        amount=Money(D(0), "EUR"),
        shares=D(shares) if shares is not None else None,
        security=of,
        portfolio=at,
        target_portfolio=to,
    )


@dataclass(frozen=True)
class Lot:
    name: str
    shares: D


class MovesSharesTest(unittest.TestCase):
    def test_a_purchase_a_sale_a_delivery_and_a_transfer_move_shares(self):
        for kind in (
            Kind.PURCHASE,
            Kind.SALE,
            Kind.INBOUND_DELIVERY,
            Kind.OUTBOUND_DELIVERY,
            Kind.SECURITY_TRANSFER,
        ):
            self.assertTrue(moves_shares(booking(kind, "2024-01-10", "1")), kind)

    def test_without_security_account_or_shares_nothing_moves(self):
        self.assertFalse(moves_shares(booking(Kind.PURCHASE, "2024-01-10", "1", of=None)))
        self.assertFalse(moves_shares(booking(Kind.PURCHASE, "2024-01-10", "1", at=None)))
        self.assertFalse(moves_shares(booking(Kind.PURCHASE, "2024-01-10", None)))
        self.assertFalse(moves_shares(booking(Kind.PURCHASE, "2024-01-10", "0")))

    def test_a_dividend_names_shares_but_moves_none(self):
        self.assertFalse(moves_shares(booking(Kind.DIVIDEND, "2024-01-10", "10")))


class AmountsTest(unittest.TestCase):
    def test_fees_and_taxes_are_added_up_apart(self):
        parts = ((UnitKind.FEE, "1.5"), (UnitKind.TAX, "7"), (UnitKind.FEE, "2"), (UnitKind.GROSS_VALUE, "100"))
        sale = replace(
            booking(Kind.SALE, "2024-01-10", "1"),
            units=tuple(Unit(kind, Money(D(amount), "EUR")) for kind, amount in parts),
        )

        self.assertEqual((fees_of(sale), taxes_of(sale)), (D("3.5"), D(7)))

    def test_without_fees_and_taxes_they_are_zero(self):
        purchase = booking(Kind.PURCHASE, "2024-01-10", "1")

        self.assertEqual((fees_of(purchase), taxes_of(purchase)), (0, 0))


class OrderTest(unittest.TestCase):
    def test_chronological(self):
        late = booking(Kind.PURCHASE, "2024-02-01", "4")
        early = booking(Kind.PURCHASE, "2023-01-10", "10")

        self.assertEqual(in_booking_order([late, early]), [early, late])

    def test_within_a_day_shares_come_before_they_go(self):
        # entered by hand without a time of day, while the purchase has the time of the bank's document
        sale = booking(Kind.SALE, "2024-03-01", "10")
        delivery = booking(Kind.OUTBOUND_DELIVERY, "2024-03-01", "1")
        transfer = booking(Kind.SECURITY_TRANSFER, "2024-03-01", "5", to=Q)
        purchase = booking(Kind.PURCHASE, "2024-03-01T15:30:00", "15")
        arrival = booking(Kind.INBOUND_DELIVERY, "2024-03-01T16:00:00", "1")

        self.assertEqual(
            in_booking_order([sale, delivery, transfer, arrival, purchase]),
            [purchase, arrival, transfer, sale, delivery],
        )

    def test_the_time_of_day_orders_what_is_of_one_kind(self):
        second = booking(Kind.SALE, "2024-03-01T12:00:00", "1")
        first = booking(Kind.SALE, "2024-03-01T09:00:00", "2")

        self.assertEqual(in_booking_order([second, first]), [first, second])

    def test_a_transfer_that_passes_shares_on_comes_after_the_one_that_brings_them(self):
        second = booking(Kind.SECURITY_TRANSFER, "2024-03-01", "10", at=Q, to=R)
        first = booking(Kind.SECURITY_TRANSFER, "2024-03-01", "10", at=P, to=Q)

        self.assertEqual(in_booking_order([second, first]), [first, second])

    def test_transfers_in_a_circle_are_all_booked(self):
        there = booking(Kind.SECURITY_TRANSFER, "2024-03-01", "10", at=P, to=Q)
        back = booking(Kind.SECURITY_TRANSFER, "2024-03-01", "10", at=Q, to=P)

        self.assertEqual(in_booking_order([there, back]), [there, back])

    def test_deliveries_that_belong_together_are_booked_like_a_transfer(self):
        arrival = booking(Kind.INBOUND_DELIVERY, "2024-03-01", "10", at=Q)
        other = booking(Kind.INBOUND_DELIVERY, "2024-03-01", "2", at=Q)
        passed_on = booking(Kind.SECURITY_TRANSFER, "2024-03-01", "10", at=Q, to=R)
        departure = booking(Kind.OUTBOUND_DELIVERY, "2024-03-01", "10", at=P)
        day = [arrival, other, passed_on, departure]

        self.assertEqual(
            in_booking_order(day, {arrival.uuid: departure.uuid}), [other, departure, arrival, passed_on]
        )
        # without knowing it: what comes in, the transfer, what goes out
        self.assertEqual(in_booking_order(day), [arrival, other, passed_on, departure])

    def test_what_moves_no_shares_is_left_out(self):
        purchase = booking(Kind.PURCHASE, "2024-01-10", "10")
        dividend = booking(Kind.DIVIDEND, "2024-02-01", "10")
        broken = booking(Kind.SALE, "2024-03-01", "10", at=None)

        self.assertEqual(in_booking_order([dividend, broken, purchase]), [purchase])


class ChangesTest(unittest.TestCase):
    def test_what_comes_in(self):
        for kind in (Kind.PURCHASE, Kind.INBOUND_DELIVERY):
            self.assertEqual(changes_of(booking(kind, "2024-01-10", "2.5")), (Change(P, S, D("2.5")),))

    def test_what_goes_out(self):
        for kind in (Kind.SALE, Kind.OUTBOUND_DELIVERY):
            self.assertEqual(changes_of(booking(kind, "2024-01-10", "2.5")), (Change(P, S, D("-2.5")),))

    def test_a_transfer_changes_both_securities_accounts(self):
        transfer = booking(Kind.SECURITY_TRANSFER, "2024-01-10", "4", to=Q)

        self.assertEqual(changes_of(transfer), (Change(P, S, D(-4)), Change(Q, S, D(4))))

    def test_a_transfer_to_nowhere_only_takes(self):
        self.assertEqual(changes_of(booking(Kind.SECURITY_TRANSFER, "2024-01-10", "4")), (Change(P, S, D(-4)),))

    def test_what_moves_no_shares_changes_nothing(self):
        self.assertEqual(changes_of(booking(Kind.DIVIDEND, "2024-01-10", "10")), ())
        self.assertEqual(changes_of(booking(Kind.SALE, "2024-01-10", "10", at=None)), ())

    def test_the_key_is_the_securities_account_and_the_security(self):
        self.assertEqual(Change(Q, S, D(1)).key, ("Q", "S"))


class TakeTest(unittest.TestCase):
    def test_takes_the_oldest_and_splits_the_lot_it_ends_in(self):
        taken, left, missing = take((Lot("old", D(4)), Lot("new", D(6))), D(5))

        self.assertEqual(taken, (Lot("old", D(4)), Lot("new", D(1))))
        self.assertEqual(left, (Lot("new", D(5)),))
        self.assertEqual(missing, D(0))

    def test_takes_a_whole_lot_without_leaving_an_empty_one(self):
        taken, left, missing = take((Lot("old", D(4)), Lot("new", D(6))), D(4))

        self.assertEqual((taken, left, missing), ((Lot("old", D(4)),), (Lot("new", D(6)),), D(0)))

    def test_more_than_there_is(self):
        taken, left, missing = take((Lot("old", D(4)),), D(5))

        self.assertEqual((taken, left, missing), ((Lot("old", D(4)),), (), D(1)))
        self.assertEqual(take((), D(3)), ((), (), D(3)))

    def test_nothing_to_take(self):
        lots = (Lot("old", D(4)),)

        self.assertEqual(take(lots, D(0)), ((), lots, D(0)))
        self.assertEqual(take(lots, D(-2)), ((), lots, D(0)))

    def test_the_lots_handed_over_stay_as_they_are(self):
        lots = [Lot("old", D(4)), Lot("new", D(6))]
        take(lots, D(5))

        self.assertEqual(lots, [Lot("old", D(4)), Lot("new", D(6))])


class CurrenciesTest(unittest.TestCase):
    def rates(self, base: str, term: str, *values: str) -> ExchangeRates:
        quotes = tuple(Quote(date(2024, 1, day), D(value)) for day, value in enumerate(values, start=1))
        return ExchangeRates(base=base, term=term, rates=quotes)

    def test_same_currency(self):
        self.assertEqual(Currencies("EUR", ()).rate("USD", "USD"), D(1))

    def test_with_the_last_rate_against_the_base_currency(self):
        # one EUR cost 1.25 USD, now 1.6
        currencies = Currencies("EUR", [self.rates("EUR", "USD", "1.25", "1.6")])

        self.assertEqual(currencies.rate("USD", "EUR"), D("0.625"))
        self.assertEqual(currencies.rate("EUR", "USD"), D("1.6"))

    def test_rate_written_the_other_way_round(self):
        # one CHF costs 1.25 EUR
        currencies = Currencies("EUR", [self.rates("CHF", "EUR", "1.25")])

        self.assertEqual(currencies.rate("CHF", "EUR"), D("1.25"))
        self.assertEqual(currencies.rate("EUR", "CHF"), D("0.8"))

    def test_two_foreign_currencies_through_the_base_currency(self):
        currencies = Currencies("EUR", [self.rates("EUR", "USD", "1.6"), self.rates("EUR", "GBP", "0.8")])

        # one GBP is 1.25 EUR, which are 2 USD
        self.assertEqual(currencies.rate("GBP", "USD"), D(2))

    def test_with_the_rate_of_a_day(self):
        # of the 1st, the 2nd and the 3rd of January 2024
        currencies = Currencies("EUR", [self.rates("EUR", "USD", "1.25", "1.6", "2")])

        self.assertEqual(currencies.rate("USD", "EUR", date(2024, 1, 2)), D("0.625"))
        # the last one before that day, or the first one known
        self.assertEqual(currencies.rate("USD", "EUR", date(2024, 5, 1)), D("0.5"))
        self.assertEqual(currencies.rate("USD", "EUR", date(2023, 5, 1)), D("0.8"))
        self.assertEqual(currencies.rate("EUR", "USD", date(2024, 1, 1)), D("1.25"))

    def test_an_amount_in_the_base_currency(self):
        currencies = Currencies("EUR", [ExchangeRates("EUR", "USD", (Quote(date(2024, 1, 2), D("1.25")),))])

        self.assertEqual(currencies.to_base(D(50), "USD", date(2024, 6, 3)), D(40))
        self.assertEqual(currencies.to_base(D(50), "USD"), D(40))
        self.assertEqual(currencies.to_base(D(50), "EUR", date(2020, 1, 1)), D(50))
        self.assertIsNone(currencies.to_base(D(50), "GBP", date(2024, 6, 3)))

    def test_without_a_rate(self):
        currencies = Currencies("EUR", [self.rates("EUR", "USD"), self.rates("EUR", "JPY", "0")])

        self.assertIsNone(currencies.rate("USD", "EUR"))
        self.assertIsNone(currencies.rate("JPY", "EUR"))
        self.assertIsNone(currencies.rate("EUR", "CHF"))
        self.assertIsNone(currencies.rate(None, "EUR"))
        self.assertIsNone(currencies.rate("EUR", None))


class ReferencesTest(unittest.TestCase):
    FIRST = "3f9a2c71-aaaa-4c61-9a7e-5a1e7f6b9d10"
    # the first ten signs are those of FIRST
    ALIKE = "3f9a2c71-aabb-4c61-9a7e-5a1e7f6b9d10"
    OTHER = "7D1A52C6-0c1f-4c61-9a7e-5a1e7f6b9d10"

    def setUp(self):
        self.first, self.alike, self.other = (
            replace(booking(Kind.PURCHASE, "2024-01-10", "1"), uuid=uuid)
            for uuid in (self.FIRST, self.ALIKE, self.OTHER)
        )

    def test_the_code_is_the_start_of_the_uuid(self):
        references = References([self.first, self.other])

        self.assertEqual(references.code_of(self.first), "ppta-3f9a2c71")
        self.assertEqual(references.code_of(self.other), "ppta-7d1a52c6")

    def test_the_code_is_longer_where_two_transactions_start_alike(self):
        references = References([self.first, self.alike, self.other])

        self.assertEqual(references.code_of(self.first), "ppta-3f9a2c71aaa")
        self.assertEqual(references.code_of(self.alike), "ppta-3f9a2c71aab")
        self.assertEqual(references.code_of(self.other), "ppta-7d1a52c6")
        for transaction in (self.first, self.alike, self.other):
            (found,) = references.found_in(references.code_of(transaction))
            self.assertIs(found.transaction, transaction)

    def test_a_short_uuid_is_a_code_as_a_whole(self):
        short = replace(self.first, uuid="t1")
        references = References([short, replace(self.first, uuid="t12")])

        self.assertEqual(references.code_of(short), "ppta-t1")
        (found,) = references.found_in("ppta-t1")
        self.assertIs(found.transaction, short)

    def test_no_code_can_tell_two_transactions_with_one_uuid_apart(self):
        twin = replace(self.first, shares=D(2))
        references = References([self.first, twin])

        self.assertEqual(references.code_of(twin), "ppta-3f9a2c71")
        self.assertIsNone(references.found_in("ppta-3f9a2c71")[0].transaction)

    def test_codes_are_found_anywhere_in_a_text(self):
        references = References([self.first, self.other])

        text = "Tax 2024 (PPTA-3F9A2C71), see ppta-7d1a52c6. Again ppta-3f9a2c71!"
        self.assertEqual(
            [(found.code, found.transaction) for found in references.found_in(text)],
            [("ppta-3f9a2c71", self.first), ("ppta-7d1a52c6", self.other)],
        )

    def test_text_without_a_code(self):
        references = References([self.first])

        for text in (None, "", "ppta", "ppta-", "ppta 3f9a2c71", "xppta-3f9a2c71", "3f9a2c71"):
            self.assertEqual(references.found_in(text), (), text)

    def test_a_code_that_does_not_stand_for_one_transaction(self):
        references = References([self.first, self.alike])

        # several, none, one that lost its last sign, and one with a sign too many
        found = references.found_in("ppta-3f9a2c71 ppta-00000000 ppta-3f9a2c7 ppta-3f9a2c71aabx")
        self.assertEqual([len(reference.transactions) for reference in found], [2, 0, 0, 0])
        self.assertEqual([reference.transaction for reference in found], [None] * 4)

        # a longer code than needed is right too
        self.assertIs(references.found_in("ppta-3f9a2c71aaaa4c")[0].transaction, self.first)


if __name__ == "__main__":
    unittest.main()
