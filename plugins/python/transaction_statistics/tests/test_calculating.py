import unittest
from decimal import Decimal as D

from support import document

from builders import DOLLAR, EURO, booking, dollars, security
from calculating import Group, calculate
from parse import Money, TransactionKind as Kind, Unit, UnitKind

FUND = security(("2024-01-02", "10"))


def costs(fees, taxes, currency="EUR"):
    return tuple(
        Unit(kind=kind, amount=Money(D(amount), currency))
        for kind, amount in ((UnitKind.FEE, fees), (UnitKind.TAX, taxes))
    )


def flows(*transactions, **others):
    return [(flow.group, flow.amount) for flow in calculate(document(*transactions, **others)).flows]


class GroupsTest(unittest.TestCase):
    def test_every_kind_has_its_group_and_its_sign(self):
        expected = {
            Kind.DEPOSIT: (Group.DEPOSITS, 7),
            Kind.REMOVAL: (Group.WITHDRAWALS, -7),
            Kind.PURCHASE: (Group.PURCHASES, -7),
            Kind.SALE: (Group.SALES, 7),
            Kind.DIVIDEND: (Group.DIVIDENDS, 7),
            Kind.INTEREST: (Group.INTEREST, 7),
            Kind.INTEREST_CHARGE: (Group.INTEREST, -7),
            Kind.FEE: (Group.FEES, -7),
            Kind.FEE_REFUND: (Group.FEES, 7),
            Kind.TAX: (Group.TAXES, -7),
            Kind.TAX_REFUND: (Group.TAXES, 7),
            Kind.INBOUND_DELIVERY: (Group.DELIVERIES, 7),
            Kind.OUTBOUND_DELIVERY: (Group.DELIVERIES, -7),
            # between the accounts of the file
            Kind.CASH_TRANSFER: None,
            Kind.SECURITY_TRANSFER: None,
        }
        self.assertEqual(set(expected), set(Kind))

        for kind, flow in expected.items():
            found = flows(booking(kind, "2024-01-02", "7", EURO, shares="1", of=FUND))
            self.assertEqual(found, [flow] if flow else [], kind)

    def test_fees_and_taxes_within_a_transaction_are_in_their_groups_too(self):
        sale = booking(Kind.SALE, "2024-01-02", "100", EURO, shares="1", of=FUND, units=costs("3", "5"))

        self.assertEqual(flows(sale), [(Group.SALES, 100), (Group.FEES, -3), (Group.TAXES, -5)])

    def test_a_fee_is_not_counted_twice(self):
        fee = booking(Kind.FEE, "2024-01-02", "9", EURO, units=costs("9", "1"))

        self.assertEqual(flows(fee), [(Group.FEES, -9)])

    def test_an_amount_of_nothing_is_left_out(self):
        # the whole dividend was kept as a tax
        dividend = booking(Kind.DIVIDEND, "2024-01-02", "0", EURO, of=FUND, units=costs("0", "4"))

        self.assertEqual(flows(dividend), [(Group.TAXES, -4)])


class AmountsTest(unittest.TestCase):
    def test_the_exchange_rate_of_the_day(self):
        rates = dollars(("2024-01-01", "1.25"), ("2024-02-01", "2"))
        found = flows(
            booking(Kind.REMOVAL, "2024-01-15", "10", DOLLAR),
            booking(Kind.DIVIDEND, "2024-02-15", "10", DOLLAR, of=FUND, units=costs("0", "4", "USD")),
            rates=rates,
        )

        self.assertEqual(found, [(Group.WITHDRAWALS, -8), (Group.DIVIDENDS, 5), (Group.TAXES, -2)])

    def test_a_currency_without_a_rate_is_named(self):
        found = calculate(
            document(booking(Kind.DEPOSIT, "2024-01-02", "1", DOLLAR), booking(Kind.DEPOSIT, "2024-01-03", "2", EURO))
        )

        self.assertEqual((found.not_counted, [flow.amount for flow in found.flows]), (("USD",), [2]))

    def test_the_oldest_comes_first_with_its_account_and_its_code(self):
        late = booking(Kind.DEPOSIT, "2024-03-01", "1", DOLLAR)
        early = booking(Kind.INBOUND_DELIVERY, "2024-01-01", "2", shares="1", of=FUND)
        found = calculate(document(late, early, rates=dollars(("2024-01-01", "1"))))

        self.assertEqual([flow.transaction for flow in found.flows], [early, late])
        # a delivery has no cash account
        self.assertEqual(found.accounts, ("Cash USD", "Depot"))
        self.assertEqual([found.accounts[flow.account] for flow in found.flows], ["Depot", "Cash USD"])
        self.assertTrue(all(flow.code.startswith("ppta-") for flow in found.flows))

    def test_without_transactions(self):
        found = calculate(document())

        self.assertEqual((found.flows, found.accounts, found.not_counted), ((), (), ()))


if __name__ == "__main__":
    unittest.main()
