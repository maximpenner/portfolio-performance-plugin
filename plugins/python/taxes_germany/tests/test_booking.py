import unittest
from dataclasses import replace
from datetime import datetime
from decimal import Decimal as D

from support import BUY, DELIVERY_IN, DELIVERY_OUT, SELL, TRANSFER, booking, day, portfolio, security

from parse import StatedPosition, StatementOfAssets

from calculating.tranches import Origin, Part, Stay, Tranche, book, compare, cost_per_share, price_per_share
from calculating.tranches.tranche import add, shares_of, take_chosen, take_oldest
from parsing import Acquisition, Arrangements

S = security()
P = portfolio("P")
Q = portfolio("Q")
R = portfolio("R")


def part(when: str, shares: str, cost: str = "10", uuid: str = "purchase") -> Part:
    purchase = booking(BUY, when, shares, S, P, uuid=uuid)
    return Part(D(shares), purchase, D(cost), (Stay(purchase.date, P),))


def tranche(
    when: str, shares: str, price: str = "10", origin: Origin = Origin.PURCHASE, uuid: str = "purchase"
) -> Tranche:
    return Tranche(datetime.fromisoformat(when), (part(when, shares, price, uuid),), D(price), "EUR", origin)


def held(result, at=P, of=S):
    """The tranches of a security in a securities account as (day, shares, price)."""
    for position in result.positions:
        if (position.portfolio, position.security) == (at, of):
            return [(t.acquired.date().isoformat(), t.shares, t.price) for t in position.tranches]
    return []


class TrancheTest(unittest.TestCase):
    def test_oldest_tranche_comes_first(self):
        tranches = add((tranche("2024-03-01", "5"),), [tranche("2023-01-01", "2")])

        self.assertEqual([t.shares for t in tranches], [D(2), D(5)])

    def test_tranches_of_the_same_moment_keep_the_order_in_which_they_came(self):
        tranches = add((), [tranche("2024-03-01", "5", "10"), tranche("2024-03-01", "3", "11")])

        self.assertEqual([t.price for t in tranches], [D(10), D(11)])

    def test_same_time_and_same_price_is_one_tranche(self):
        first, second = tranche("2024-03-01", "5", uuid="a"), tranche("2024-03-01", "3", uuid="b")
        (one,) = add((first,), [second])

        self.assertEqual((one.shares, one.value), (D(8), D(80)))
        # it still knows which transaction brought which of them
        self.assertEqual(one.parts, first.parts + second.parts)

    def test_parts_that_went_the_same_way_are_one_part_again(self):
        whole = tranche("2024-03-01", "5")
        first, second, _ = take_oldest((whole,), D(2))

        self.assertEqual(add(second, first), (whole,))

    def test_another_price_or_another_time_is_another_tranche(self):
        tranches = add((tranche("2024-03-01", "5"),), [tranche("2024-03-01", "3", "11")])
        self.assertEqual(len(tranches), 2)

        tranches = add((tranche("2024-03-01T09:00:00", "5"),), [tranche("2024-03-01T10:00:00", "3")])
        self.assertEqual(len(tranches), 2)

    def test_the_oldest_shares_are_taken_and_the_tranche_they_end_in_is_split(self):
        taken, left, missing = take_oldest((tranche("2023-01-01", "4"), tranche("2024-01-01", "6")), D(5))

        self.assertEqual([(t.acquired.year, t.shares) for t in taken], [(2023, D(4)), (2024, D(1))])
        self.assertEqual([(t.acquired.year, t.shares) for t in left], [(2024, D(5))])
        self.assertEqual(missing, D(0))

    def test_take_more_than_there_is(self):
        taken, left, missing = take_oldest((tranche("2023-01-01", "4"),), D(5))

        self.assertEqual(shares_of(taken), D(4))
        self.assertEqual(left, ())
        self.assertEqual(missing, D(1))

    def test_a_tranche_of_two_purchases_is_split_in_the_order_in_which_they_came(self):
        both = add((tranche("2024-03-01", "5", uuid="a"),), [tranche("2024-03-01", "3", uuid="b")])
        (taken,), (left,), _ = take_oldest(both, D(6))

        self.assertEqual([(p.acquisition.uuid, p.shares) for p in taken.parts], [("a", D(5)), ("b", D(1))])
        self.assertEqual([(p.acquisition.uuid, p.shares) for p in left.parts], [("b", D(2))])

    def test_shares_can_be_chosen_by_the_transaction_that_brought_them(self):
        tranches = (tranche("2022-01-01", "4", uuid="a"), tranche("2023-01-01", "4", uuid="b"))
        taken, left, missing = take_chosen(tranches, {"b": D(3)}, D(3))

        self.assertEqual([(t.acquired.year, t.shares) for t in taken], [(2023, D(3))])
        self.assertEqual([(t.acquired.year, t.shares) for t in left], [(2022, D(4)), (2023, D(1))])
        self.assertEqual(missing, D(0))

    def test_what_was_not_chosen_is_taken_from_the_oldest(self):
        tranches = (tranche("2022-01-01", "4", uuid="a"), tranche("2023-01-01", "4", uuid="b"))
        taken, left, missing = take_chosen(tranches, {"b": D(3)}, D(6))

        self.assertEqual([(t.acquired.year, t.shares) for t in taken], [(2022, D(3)), (2023, D(3))])
        self.assertEqual([(t.acquired.year, t.shares) for t in left], [(2022, D(1)), (2023, D(1))])
        self.assertEqual(missing, D(0))

    def test_no_more_is_taken_than_was_asked_for_whatever_was_chosen(self):
        tranches = (tranche("2022-01-01", "4", uuid="a"), tranche("2023-01-01", "4", uuid="b"))
        taken, left, missing = take_chosen(tranches, {"b": D(4), "a": D(4), "unknown": D(9)}, D(5))

        self.assertEqual((shares_of(taken), shares_of(left), missing), (D(5), D(3), D(0)))
        # more than a tranche has: the rest comes from the others
        taken, left, missing = take_chosen(tranches, {"b": D(6)}, D(6))
        self.assertEqual([(t.acquired.year, t.shares) for t in taken], [(2022, D(2)), (2023, D(4))])
        self.assertEqual((shares_of(left), missing), (D(2), D(0)))
        # more than there is
        self.assertEqual(take_chosen(tranches, {"b": D(1)}, D(10))[2], D(2))

    def test_value(self):
        self.assertEqual(tranche("2023-01-01", "4", "2.5").value, D(10))
        self.assertIsNone(replace(tranche("2023-01-01", "4"), price=None).value)


class BookingTest(unittest.TestCase):
    def test_each_purchase_is_a_tranche(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1005", fee="5"),
                booking(BUY, "2024-02-01", "4", S, P, amount="480"),
            ]
        )

        self.assertEqual(held(result), [("2023-01-10", D(10), D(100)), ("2024-02-01", D(4), D(120))])

    def test_price_is_without_fees_and_taxes(self):
        purchase = booking(BUY, "2023-01-10", "10", S, P, amount="1008", fee="5", tax="3")

        self.assertEqual(price_per_share(purchase), D(100))

    def test_a_delivery_is_a_tranche_too(self):
        result = book([booking(DELIVERY_IN, "2023-01-10", "3", S, P, amount="30")])

        (position,) = result.positions
        self.assertEqual(position.tranches[0].origin, Origin.DELIVERY)
        self.assertEqual(position.shares, D(3))

    def test_a_sale_takes_the_oldest_shares(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2024-02-01", "4", S, P, amount="480"),
                booking(SELL, "2024-03-01", "12", S, P),
            ]
        )

        self.assertEqual(held(result), [("2024-02-01", D(2), D(120))])

    def test_a_security_that_was_sold_completely_is_not_listed(self):
        result = book(
            [booking(BUY, "2023-01-10", "10", S, P, amount="1000"), booking(DELIVERY_OUT, "2024-03-01", "10", S, P)]
        )

        self.assertEqual(result.positions, ())
        self.assertTrue(all(step.is_ok for step in result.steps))

    def test_securities_accounts_and_securities_are_kept_apart(self):
        other = security("S2", "Other ETF")
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2023-01-10", "5", other, P, amount="100"),
                booking(BUY, "2023-01-10", "7", S, Q, amount="700"),
                booking(SELL, "2024-01-10", "7", S, Q),
            ]
        )

        self.assertEqual(held(result, P, S), [("2023-01-10", D(10), D(100))])
        self.assertEqual(held(result, P, other), [("2023-01-10", D(5), D(20))])
        self.assertEqual(held(result, Q, S), [])

    def test_full_transfer_keeps_day_and_price_of_the_purchases(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2024-02-01", "4", S, P, amount="480"),
                booking(TRANSFER, "2024-06-01", "14", S, P, to=Q),
            ]
        )

        self.assertEqual(held(result, P), [])
        self.assertEqual(held(result, Q), [("2023-01-10", D(10), D(100)), ("2024-02-01", D(4), D(120))])

    def test_partial_transfer_moves_the_oldest_shares_and_splits_a_tranche(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2024-02-01", "4", S, P, amount="480"),
                booking(TRANSFER, "2024-06-01", "11", S, P, to=Q),
            ]
        )

        self.assertEqual(held(result, P), [("2024-02-01", D(3), D(120))])
        self.assertEqual(held(result, Q), [("2023-01-10", D(10), D(100)), ("2024-02-01", D(1), D(120))])

    def test_transferred_shares_are_sorted_among_those_already_there(self):
        result = book(
            [
                booking(BUY, "2022-05-01", "2", S, Q, amount="100"),
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2023-09-01", "3", S, Q, amount="330"),
                booking(TRANSFER, "2024-06-01", "10", S, P, to=Q),
                booking(SELL, "2024-07-01", "5", S, Q),
            ]
        )

        # sold from the receiving account: the 2 of 2022, then 3 of the transferred ones of January 2023
        self.assertEqual(held(result, Q), [("2023-01-10", D(7), D(100)), ("2023-09-01", D(3), D(110))])

    def test_a_tranche_moved_in_two_transfers_is_one_tranche_again(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(TRANSFER, "2024-07-01", "6", S, P, to=Q),
            ]
        )

        self.assertEqual(held(result, Q), [("2023-01-10", D(10), D(100))])

    def test_transfer_there_and_back(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "10", S, P, to=Q),
                booking(TRANSFER, "2024-07-01", "4", S, Q, to=P),
            ]
        )

        self.assertEqual(held(result, P), [("2023-01-10", D(4), D(100))])
        self.assertEqual(held(result, Q), [("2023-01-10", D(6), D(100))])

    def test_every_step_is_checked(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(SELL, "2024-07-01", "6", S, P),
            ]
        )

        checks = [[(c.portfolio.uuid, c.expected, c.actual) for c in step.checks] for step in result.steps]
        self.assertEqual(
            checks,
            [
                [("P", D(10), D(10))],
                # a transfer changes two securities accounts
                [("P", D(6), D(6)), ("Q", D(4), D(4))],
                [("P", D(0), D(0))],
            ],
        )
        self.assertTrue(all(step.is_ok for step in result.steps))


def history(result, at=P, of=S, number=0):
    """The history of a tranche as (kind, shares, held, arrived), without what a transfer does not have."""
    for position in result.positions:
        if (position.portfolio, position.security) == (at, of):
            return [
                (e.transaction.kind,) + tuple(figure for figure in (e.shares, e.held, e.arrived) if figure is not None)
                for e in position.tranches[number].history
            ]
    return []


class HistoryTest(unittest.TestCase):
    def test_a_tranche_begins_with_its_acquisition(self):
        result = book([booking(BUY, "2023-01-10", "10", S, P, amount="1000")])

        self.assertEqual(history(result), [(BUY, D(10), D(10))])

    def test_a_sale_of_a_part_is_told_to_the_shares_that_stay(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2024-02-01", "4", S, P, amount="480"),
                booking(SELL, "2024-03-01", "3", S, P),
                booking(DELIVERY_OUT, "2024-04-01", "2", S, P),
            ]
        )

        self.assertEqual(history(result), [(BUY, D(10), D(10)), (SELL, D(3), D(7)), (DELIVERY_OUT, D(2), D(5))])
        # the younger tranche was not touched
        self.assertEqual(history(result, number=1), [(BUY, D(4), D(4))])

    def test_a_sale_that_ends_in_a_tranche_tells_it_only_its_own_shares(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2024-02-01", "4", S, P, amount="480"),
                booking(SELL, "2024-03-01", "11", S, P),
            ]
        )

        self.assertEqual(history(result), [(BUY, D(4), D(4)), (SELL, D(1), D(3))])

    def test_a_transfer_of_a_part_is_told_to_both_parts(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
            ]
        )

        # 4 moved: 6 are left in the sending account, 4 are in the receiving one
        both = [(BUY, D(10), D(10)), (TRANSFER, D(4), D(6), D(4))]
        self.assertEqual(history(result, P), both)
        self.assertEqual(history(result, Q), both)

    def test_moved_shares_know_what_was_before_but_not_what_came_after_in_the_old_account(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(SELL, "2023-06-01", "1", S, P),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(SELL, "2024-07-01", "2", S, P),
                booking(SELL, "2024-08-01", "1", S, Q),
            ]
        )

        before = [(BUY, D(10), D(10)), (SELL, D(1), D(9)), (TRANSFER, D(4), D(5), D(4))]
        self.assertEqual(history(result, P), before + [(SELL, D(2), D(3))])
        self.assertEqual(history(result, Q), before + [(SELL, D(1), D(3))])

    def test_moved_twice(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "10", S, P, to=Q),
                booking(TRANSFER, "2024-07-01", "4", S, Q, to=R),
            ]
        )

        self.assertEqual(
            history(result, R),
            [(BUY, D(10), D(10)), (TRANSFER, D(10), D(0), D(10)), (TRANSFER, D(4), D(6), D(4))],
        )
        self.assertEqual([e.transaction.target_portfolio for e in held_tranche(result, R).history[1:]], [Q, R])

    def test_a_tranche_that_comes_together_again_has_the_history_of_both_parts(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(SELL, "2024-06-15", "1", S, Q),
                booking(SELL, "2024-06-20", "2", S, P),
                booking(TRANSFER, "2024-07-01", "4", S, P, to=Q),
            ]
        )

        self.assertEqual(
            history(result, Q),
            [
                (BUY, D(10), D(10)),
                # told once, although both parts know it
                (TRANSFER, D(4), D(6), D(4)),
                (SELL, D(1), D(3)),
                (SELL, D(2), D(4)),
                # the 4 arrive at the 3 that are there
                (TRANSFER, D(4), D(0), D(7)),
            ],
        )

    def test_what_only_one_of_the_two_parts_knows_stands_where_it_happened(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(SELL, "2024-06-15", "1", S, Q),
                # these are there first, although the others were sold from before they came
                booking(TRANSFER, "2024-07-01", "6", S, P, to=R),
                booking(TRANSFER, "2024-08-01", "3", S, Q, to=R),
            ]
        )

        self.assertEqual(
            [event.transaction.date.month for event in held_tranche(result, R).history], [1, 6, 6, 7, 8]
        )

    def test_there_and_back(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "10", S, P, to=Q),
                booking(TRANSFER, "2024-07-01", "4", S, Q, to=P),
            ]
        )

        self.assertEqual(
            history(result, P),
            [(BUY, D(10), D(10)), (TRANSFER, D(10), D(0), D(10)), (TRANSFER, D(4), D(6), D(4))],
        )

    def test_two_purchases_that_are_one_tranche(self):
        result = book(
            [booking(BUY, "2023-01-10", "10", S, P, amount="1000"), booking(BUY, "2023-01-10", "5", S, P, amount="500")]
        )

        self.assertEqual(history(result), [(BUY, D(10), D(10)), (BUY, D(5), D(15))])

    def test_shares_the_sending_account_did_not_hold(self):
        result = book(
            [booking(BUY, "2023-01-10", "10", S, P, amount="1000"), booking(TRANSFER, "2024-06-01", "12", S, P, to=Q)]
        )

        self.assertEqual(history(result, Q, number=1), [(TRANSFER, D(2), D(0), D(2))])

    def test_the_last_event_says_how_many_shares_the_tranche_has(self):
        result = book(
            [
                booking(BUY, "2022-05-01", "2", S, Q, amount="100"),
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2023-09-01", "3", S, Q, amount="330"),
                booking(TRANSFER, "2024-06-01", "7", S, P, to=Q),
                booking(SELL, "2024-07-01", "5", S, Q),
                booking(TRANSFER, "2024-08-01", "2", S, Q, to=R),
                booking(DELIVERY_IN, "2024-09-01", "1", S, R, amount="10"),
                booking(TRANSFER, "2024-10-01", "2", S, P, to=R),
            ]
        )

        tranches = [(position, t) for position in result.positions for t in position.tranches]
        self.assertEqual(len(tranches), 5)

        for position, tranche in tranches:
            last = tranche.history[-1]
            here = last.held if last.transaction.portfolio == position.portfolio else last.arrived
            self.assertEqual(here, tranche.shares, (position.portfolio.uuid, tranche.acquired))
            # in the order of booking, each transaction once
            numbers = [event.number for event in tranche.history]
            self.assertEqual(numbers, sorted(set(numbers)))


def held_tranche(result, at, of=S, number=0) -> Tranche:
    (position,) = [p for p in result.positions if (p.portfolio, p.security) == (at, of)]
    return position.tranches[number]


class OrderTest(unittest.TestCase):
    def test_within_a_day_shares_come_before_they_go(self):
        # entered by hand without a time of day, while the purchase has the time of the bank's document
        result = book(
            [
                booking(SELL, "2024-03-01", "10", S, P),
                booking(TRANSFER, "2024-03-01", "5", S, P, to=Q),
                booking(BUY, "2024-03-01T15:30:00", "15", S, P, amount="150"),
            ]
        )

        self.assertTrue(all(step.is_ok for step in result.steps))
        self.assertEqual(held(result, Q), [("2024-03-01", D(5), D(10))])

    def test_transfers_of_one_day_that_pass_shares_on(self):
        result = book(
            [
                booking(TRANSFER, "2024-03-01", "10", S, Q, to=R),
                booking(TRANSFER, "2024-03-01", "10", S, P, to=Q),
                booking(BUY, "2024-01-01", "10", S, P, amount="100"),
            ]
        )

        self.assertTrue(all(step.is_ok for step in result.steps))
        self.assertEqual(held(result, R), [("2024-01-01", D(10), D(10))])


class ImpossibleBookingTest(unittest.TestCase):
    def test_sale_of_more_shares_than_held_fails_the_check(self):
        result = book([booking(BUY, "2023-01-10", "10", S, P, amount="1000"), booking(SELL, "2024-03-01", "12", S, P)])

        (check,) = result.steps[1].checks
        self.assertEqual((check.expected, check.actual), (D(-2), D(0)))
        self.assertFalse(result.steps[1].is_ok)
        self.assertTrue(result.steps[0].is_ok)

    def test_transfer_of_more_shares_than_held(self):
        result = book(
            [booking(BUY, "2023-01-10", "10", S, P, amount="1000"), booking(TRANSFER, "2024-06-01", "12", S, P, to=Q)]
        )

        sending, receiving = result.steps[1].checks
        self.assertFalse(sending.is_ok)
        self.assertFalse(result.steps[1].is_ok)
        # the receiving account has all shares of the transfer; nothing is known about two of them
        self.assertTrue(receiving.is_ok)
        (old, unknown) = [p for p in result.positions if p.portfolio == Q][0].tranches
        self.assertEqual((old.shares, old.price), (D(10), D(100)))
        self.assertEqual((unknown.shares, unknown.price, unknown.origin), (D(2), None, Origin.UNKNOWN))

    def test_a_transaction_without_shares_is_not_booked(self):
        empty = [booking(kind, "2024-01-10", "0", S, P) for kind in (BUY, SELL, DELIVERY_IN, DELIVERY_OUT)]
        result = book([booking(BUY, "2023-01-10", "10", S, P)] + empty)

        self.assertEqual(len(result.steps), 1)


class PartsTest(unittest.TestCase):
    """What a tranche knows of its shares beyond their price: the purchase, its cost, and where they were."""

    def parts(self, result, at=P):
        """(day of the purchase, shares, cost of one share, [(day, securities account), ...]) of each part."""
        return [
            (
                p.acquisition.date.isoformat(),
                p.shares,
                p.cost,
                [(s.since.isoformat(), s.portfolio.uuid if s.portfolio else None) for s in p.stays],
            )
            for position in result.positions
            if position.portfolio == at
            for t in position.tranches
            for p in t.parts
        ]

    def test_the_cost_of_a_share_contains_the_fees_and_taxes_of_the_purchase(self):
        purchase = booking(BUY, "2023-01-10", "10", S, P, amount="1008", fee="5", tax="3")

        self.assertEqual((price_per_share(purchase), cost_per_share(purchase)), (D(100), D("100.8")))
        self.assertEqual(self.parts(book([purchase])), [("2023-01-10", D(10), D("100.8"), [("2023-01-10", "P")])])

    def test_shares_remember_every_securities_account_they_were_in(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(TRANSFER, "2025-07-01", "1", S, Q, to=R),
            ]
        )
        way = [("2023-01-10", "P"), ("2024-06-01", "Q"), ("2025-07-01", "R")]

        self.assertEqual(self.parts(result, P), [("2023-01-10", D(6), D(100), way[:1])])
        self.assertEqual(self.parts(result, Q), [("2023-01-10", D(3), D(100), way[:2])])
        self.assertEqual(self.parts(result, R), [("2023-01-10", D(1), D(100), way)])

        (moved,) = held_tranche(result, R).parts
        days = ("2023-01-09", "2023-01-10", "2024-05-31", "2024-06-01", "2025-06-30", "2025-07-01", "2026-01-01")
        self.assertEqual([moved.portfolio_on(day(d)) for d in days], [None, P, P, Q, Q, R, R])

    def test_halves_that_went_different_ways_stay_two_parts_of_one_tranche(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(TRANSFER, "2025-06-01", "6", S, P, to=Q),
            ]
        )

        self.assertEqual(held(result, Q), [("2023-01-10", D(10), D(100))])
        # at the end of 2024 four were in Q and six still in P
        self.assertEqual(
            [(p.shares, p.portfolio_on(day("2024-12-31"))) for p in held_tranche(result, Q).parts],
            [(D(4), Q), (D(6), P)],
        )

    def test_halves_that_were_moved_on_the_same_day_are_one_part_again(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
                booking(TRANSFER, "2024-06-01", "6", S, P, to=Q),
            ]
        )

        self.assertEqual(
            self.parts(result, Q), [("2023-01-10", D(10), D(100), [("2023-01-10", "P"), ("2024-06-01", "Q")])]
        )

    def test_two_purchases_of_the_same_moment_and_price_keep_their_own_cost(self):
        result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2023-01-10", "5", S, P, amount="505", fee="5"),
            ]
        )

        self.assertEqual(held(result), [("2023-01-10", D(15), D(100))])
        self.assertEqual([(p.shares, p.cost) for p in held_tranche(result, P).parts], [(D(10), D(100)), (D(5), D(101))])

    def test_shares_of_unknown_origin_have_no_cost(self):
        result = book([booking(TRANSFER, "2024-06-01", "2", S, P, to=Q)])

        self.assertEqual(self.parts(result, Q), [("2024-06-01", D(2), None, [("2024-06-01", "Q")])])


class StepsTest(unittest.TestCase):
    """What a transaction found, took and left."""

    def setUp(self):
        self.result = book(
            [
                booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
                booking(BUY, "2024-02-01", "4", S, P, amount="480"),
                booking(TRANSFER, "2024-06-01", "3", S, P, to=Q),
                booking(SELL, "2025-07-01", "8", S, P),
            ]
        )

    @staticmethod
    def shares(tranches):
        return [(t.acquired.year, t.shares) for t in tranches]

    def test_a_sale_names_the_tranches_it_took(self):
        sale = self.result.steps[-1]

        self.assertEqual(self.shares(sale.before), [(2023, D(7)), (2024, D(4))])
        self.assertEqual(self.shares(sale.taken), [(2023, D(7)), (2024, D(1))])
        self.assertEqual([self.shares(p.tranches) for p in sale.positions], [[(2024, D(3))]])

    def test_a_transfer_names_both_securities_accounts(self):
        transfer = self.result.steps[2]

        self.assertEqual(self.shares(transfer.taken), [(2023, D(3))])
        self.assertEqual(
            [(p.portfolio, self.shares(p.tranches)) for p in transfer.positions],
            [(P, [(2023, D(7)), (2024, D(4))]), (Q, [(2023, D(3))])],
        )

    def test_a_purchase_takes_nothing(self):
        self.assertEqual((self.result.steps[0].before, self.result.steps[0].taken), ((), ()))

    def test_what_was_held_at_the_end_of_a_day(self):
        def held_on(text):
            return [(p.portfolio, self.shares(p.tranches)) for p in self.result.positions_on(day(text))]

        self.assertEqual(held_on("2023-01-09"), [])
        self.assertEqual(held_on("2023-01-10"), [(P, [(2023, D(10))])])
        self.assertEqual(held_on("2024-05-31"), [(P, [(2023, D(10)), (2024, D(4))])])
        self.assertEqual(held_on("2024-06-01"), [(P, [(2023, D(7)), (2024, D(4))]), (Q, [(2023, D(3))])])
        self.assertEqual(self.result.positions_on(day("2025-07-01")), self.result.positions)

    def test_what_was_sold_completely_is_not_held(self):
        result = book([booking(BUY, "2023-01-10", "10", S, P), booking(SELL, "2023-02-10", "10", S, P)])

        self.assertEqual(len(result.positions_on(day("2023-02-09"))), 1)
        self.assertEqual(result.positions_on(day("2023-02-10")), ())


class ArrangementsTest(unittest.TestCase):
    """What the transactions themselves do not say."""

    OLD = booking(BUY, "2022-01-10", "10", S, P, amount="1000", uuid="old")
    YOUNG = booking(BUY, "2024-02-01", "4", S, P, amount="480", uuid="young")

    def test_a_transfer_that_took_the_younger_shares(self):
        transfer = booking(TRANSFER, "2024-06-01", "5", S, P, to=Q, uuid="transfer")
        chosen = Arrangements(chosen={"transfer": {"young": D(4), "old": D(1)}})
        result = book([self.OLD, self.YOUNG, transfer], chosen)

        self.assertEqual(held(result, P), [("2022-01-10", D(9), D(100))])
        self.assertEqual(held(result, Q), [("2022-01-10", D(1), D(100)), ("2024-02-01", D(4), D(120))])
        self.assertTrue(all(step.is_ok for step in result.steps))
        # without it the oldest are moved
        self.assertEqual(held(book([self.OLD, self.YOUNG, transfer]), Q), [("2022-01-10", D(5), D(100))])

    def test_a_delivery_out_and_the_delivery_in_that_belongs_to_it(self):
        result = book(
            [
                self.OLD,
                self.YOUNG,
                booking(DELIVERY_OUT, "2024-12-20", "11", S, P, uuid="out"),
                booking(DELIVERY_IN, "2025-01-08", "11", S, Q, amount="1500", uuid="in"),
            ],
            Arrangements(arrivals={"in": "out"}),
        )

        self.assertEqual(held(result, P), [("2024-02-01", D(3), D(120))])
        self.assertEqual(held(result, Q), [("2022-01-10", D(10), D(100)), ("2024-02-01", D(1), D(120))])
        (first,) = held_tranche(result, Q).parts
        # at the end of the year they were on their way
        days = ("2024-12-19", "2024-12-31", "2025-01-08")
        self.assertEqual([first.portfolio_on(day(d)) for d in days], [P, None, Q])
        self.assertTrue(all(step.is_ok for step in result.steps))
        self.assertEqual(
            history(result, Q),
            [(BUY, D(10), D(10)), (DELIVERY_OUT, D(10), D(0)), (DELIVERY_IN, D(10), D(10))],
        )

    def test_linked_deliveries_of_one_day_are_booked_like_a_transfer(self):
        # as it stands in the file: what comes in first
        arrival = booking(DELIVERY_IN, "2024-12-20", "10", S, Q, uuid="in")
        passed_on = booking(TRANSFER, "2024-12-20", "10", S, Q, to=R)
        departure = booking(DELIVERY_OUT, "2024-12-20", "10", S, P, uuid="out")

        result = book([arrival, passed_on, departure, self.OLD], Arrangements(arrivals={"in": "out"}))

        self.assertEqual(held(result, R), [("2022-01-10", D(10), D(100))])
        self.assertEqual(
            [step.transaction for step in result.steps],
            [self.OLD, departure, arrival, passed_on],
        )

    def test_shares_that_arrive_beyond_those_that_left_are_bought_on_that_day(self):
        result = book(
            [
                self.OLD,
                booking(DELIVERY_OUT, "2024-12-20", "6", S, P, uuid="out"),
                booking(DELIVERY_IN, "2024-12-27", "4", S, Q, amount="600", uuid="first"),
                booking(DELIVERY_IN, "2024-12-28", "4", S, R, amount="640", uuid="second"),
            ],
            Arrangements(arrivals={"first": "out", "second": "out"}),
        )

        self.assertEqual(held(result, Q), [("2022-01-10", D(4), D(100))])
        self.assertEqual(held(result, R), [("2022-01-10", D(2), D(100)), ("2024-12-28", D(2), D(160))])

    def test_a_delivery_in_before_the_delivery_out_is_a_purchase(self):
        result = book(
            [
                self.OLD,
                booking(DELIVERY_IN, "2024-12-19", "10", S, Q, amount="1500", uuid="in"),
                booking(DELIVERY_OUT, "2024-12-20", "10", S, P, uuid="out"),
            ],
            Arrangements(arrivals={"in": "out"}),
        )

        self.assertEqual(held(result, Q), [("2024-12-19", D(10), D(150))])

    def test_delivered_shares_that_were_bought_earlier(self):
        delivery = booking(DELIVERY_IN, "2025-03-01", "10", S, P, amount="1500", uuid="gift")
        known = Arrangements(acquired={"gift": Acquisition(day("2019-05-06"), D(80), "USD")})
        result = book([self.YOUNG, delivery], known)

        self.assertEqual(held(result), [("2019-05-06", D(10), D(80)), ("2024-02-01", D(4), D(120))])
        gift = held_tranche(result, P)
        self.assertEqual((gift.currency, gift.origin, gift.parts[0].cost), ("USD", Origin.DELIVERY, D(80)))
        # before everything that was bought on this day
        self.assertEqual(gift.acquired, datetime(2019, 5, 6))
        # they are in the account from the delivery on
        self.assertEqual([s.since for s in gift.parts[0].stays], [day("2025-03-01")])

        # only the day is known: what the delivery says counts
        result = book([delivery], Arrangements(acquired={"gift": Acquisition(day("2019-05-06"))}))
        self.assertEqual(held(result), [("2019-05-06", D(10), D(150))])
        self.assertEqual(held_tranche(result, P).currency, "EUR")


class ComparisonTest(unittest.TestCase):
    BOOKINGS = [
        booking(BUY, "2023-01-10", "10", S, P, amount="1000"),
        booking(TRANSFER, "2024-06-01", "4", S, P, to=Q),
    ]

    def statement(self, when: str, *positions):
        return StatementOfAssets(
            date=day(when),
            positions=tuple(StatedPosition(at, S, D(shares)) for at, shares in positions),
        )

    def test_equal(self):
        comparisons = compare(book(self.BOOKINGS), self.statement("2024-12-31", (P, "6"), (Q, "4")))

        self.assertEqual([(c.portfolio, c.tranches, c.stated) for c in comparisons], [(P, D(6), D(6)), (Q, D(4), D(4))])
        self.assertTrue(all(c.is_ok for c in comparisons))

    def test_difference_is_found_on_either_side(self):
        comparisons = compare(book(self.BOOKINGS), self.statement("2024-12-31", (P, "6"), (R, "1")))

        self.assertEqual(
            {c.portfolio.uuid: (c.tranches, c.stated, c.is_ok) for c in comparisons},
            {"P": (D(6), D(6), True), "Q": (D(4), D(0), False), "R": (D(0), D(1), False)},
        )

    def test_compared_for_the_day_of_the_statement(self):
        # the transfer is dated after the day for which Portfolio Performance counted
        comparisons = compare(book(self.BOOKINGS), self.statement("2024-01-01", (P, "10")))

        self.assertEqual([(c.portfolio, c.tranches, c.stated) for c in comparisons], [(P, D(10), D(10))])


if __name__ == "__main__":
    unittest.main()
