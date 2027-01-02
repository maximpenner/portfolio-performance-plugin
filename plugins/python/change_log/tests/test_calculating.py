import unittest
from dataclasses import replace
from decimal import Decimal

from support import deposit, load_document

from parse import Account, Money, Security, TransactionKind, Unit, UnitKind

from calculating import Field, compare
from parsing import parse_opening

CASH = Account(uuid="A", name="Cash", currency="EUR", retired=False)
OTHER = Account(uuid="B", name="Cash", currency="EUR", retired=False)


def fee(amount: str, forex: str = None) -> Unit:
    original = {"forex": Money(Decimal(forex), "USD"), "exchange_rate": Decimal("0.9")} if forex else {}
    return Unit(kind=UnitKind.FEE, amount=Money(Decimal(amount), "EUR"), **original)


class CompareTest(unittest.TestCase):
    def test_the_sample(self):
        document = load_document()
        changes = compare(parse_opening(document).transactions, document.transactions)

        self.assertEqual([one.uuid for one in changes.added], ["t12"])
        self.assertEqual([one.uuid for one in changes.deleted], ["t0"])
        self.assertEqual([one.now.uuid for one in changes.changed], ["t3"])
        self.assertEqual(changes.changed[0].fields, (Field.DATE, Field.AMOUNT, Field.FEES))
        self.assertFalse(changes.is_empty)

    def test_the_same_transactions_in_another_order_are_no_change(self):
        one, two = deposit("1"), deposit("2")

        self.assertTrue(compare([one, two], [two, one]).is_empty)

    def test_every_list_has_the_latest_first(self):
        old = [deposit("1", "2024-01-01"), deposit("2", "2024-01-02"), deposit("3", "2024-01-03")]
        new = [replace(one, uuid="new " + one.uuid) for one in old]
        noted = [replace(one, note="x") for one in old]

        self.assertEqual([one.uuid for one in compare([], new).added], ["new 3", "new 2", "new 1"])
        self.assertEqual([one.uuid for one in compare(old, []).deleted], ["3", "2", "1"])
        self.assertEqual([one.now.uuid for one in compare(old, noted).changed], ["3", "2", "1"])


class DifferenceTest(unittest.TestCase):
    def fields(self, **values):
        """What is different after these values of a deposit were replaced."""
        before = deposit("1", account=CASH, units=(fee("1"),))
        changed = compare([before], [replace(before, **values)]).changed
        return changed[0].fields if changed else ()

    def test_every_field_is_compared(self):
        day = deposit("1", "2024-01-01T10:00").date_time
        security = Security(uuid="S", name="S", currency="EUR", isin=None, wkn=None, ticker=None, retired=False)

        for field, values in {
            Field.KIND: {"kind": TransactionKind.REMOVAL},
            Field.DATE: {"date_time": day},
            Field.SECURITY: {"security": security},
            Field.SHARES: {"shares": Decimal(1)},
            Field.AMOUNT: {"amount": Money(Decimal(1), "USD")},
            Field.TARGET_AMOUNT: {"target_amount": Money(Decimal(1), "USD")},
            Field.FEES: {"units": (fee("1", forex="1.1"),)},
            Field.ACCOUNT: {"account": OTHER},
            Field.TARGET_ACCOUNT: {"target_account": OTHER},
            Field.EX_DATE: {"ex_date": day.date()},
            Field.NOTE: {"note": "x"},
            Field.SOURCE: {"source": "x"},
        }.items():
            self.assertEqual(self.fields(**values), (field,))

        tax = replace(fee("2"), kind=UnitKind.TAX)
        gross = replace(fee("2"), kind=UnitKind.GROSS_VALUE)
        self.assertEqual(self.fields(units=(tax, gross)), (Field.FEES, Field.TAXES, Field.GROSS_VALUE))

    def test_a_figure_written_with_more_digits_is_the_same(self):
        self.assertEqual(self.fields(amount=Money(Decimal("1.00"), "EUR")), ())

    def test_another_name_is_no_change(self):
        self.assertEqual(self.fields(account=replace(CASH, name="Renamed")), ())

    def test_an_account_the_file_no_longer_has_is_a_change(self):
        self.assertEqual(self.fields(account=None, dangling=("account",)), (Field.ACCOUNT,))

        # neither is known, but only one of them is named by the transaction
        before = deposit("1")
        now = replace(before, dangling=("account",))
        self.assertEqual(compare([before], [now]).changed[0].fields, (Field.ACCOUNT,))


if __name__ == "__main__":
    unittest.main()
