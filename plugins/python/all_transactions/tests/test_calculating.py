import unittest
from datetime import date
from decimal import Decimal as D

from support import booking, load_document

from parse import TransactionKind as Kind

from calculating import KIND_ORDER, calculate
from calculating.listing import calculate_listing


class ListingTest(unittest.TestCase):
    def test_has_every_transaction_once_oldest_first(self):
        listing = calculate(load_document())

        # also the ones without a security: the deposit, the cash transfer, the fee, the tax refund, the interest
        self.assertEqual(
            [entry.transaction.uuid for entry in listing.entries],
            ["t1", "t3", "t4", "t6", "t7", "t9", "t10", "t11", "t12"],
        )
        self.assertEqual(listing.first, date(2023, 1, 2))
        self.assertEqual(listing.last, date(2024, 8, 1))

    def test_transactions_are_put_in_order(self):
        listing = calculate_listing(
            [booking(Kind.REMOVAL, "2024-03-01"), booking(Kind.DEPOSIT, "2023-01-01"), booking(Kind.FEE, "2023-06-01")]
        )

        self.assertEqual([entry.transaction.kind for entry in listing.entries], [Kind.DEPOSIT, Kind.FEE, Kind.REMOVAL])
        self.assertEqual((listing.first, listing.last), (date(2023, 1, 1), date(2024, 3, 1)))

    def test_fees_and_taxes_are_summed_per_transaction(self):
        entries = {entry.transaction.uuid: entry for entry in calculate(load_document()).entries}

        self.assertEqual((entries["t6"].fees, entries["t6"].taxes), (D("5"), D("7")))
        self.assertEqual((entries["t3"].fees, entries["t3"].taxes), (D("5"), D("0")))
        self.assertEqual((entries["t1"].fees, entries["t1"].taxes), (D("0"), D("0")))

    def test_only_the_types_that_occur_are_named_in_their_order(self):
        listing = calculate(load_document())

        self.assertEqual(
            listing.kinds,
            (
                Kind.PURCHASE,
                Kind.SALE,
                Kind.DIVIDEND,
                Kind.INTEREST,
                Kind.DEPOSIT,
                Kind.FEE,
                Kind.TAX_REFUND,
                Kind.CASH_TRANSFER,
                Kind.INBOUND_DELIVERY,
            ),
        )

    def test_every_type_has_a_row_of_its_own(self):
        listing = calculate_listing(booking(kind, "2024-01-01") for kind in Kind)

        # transfers apart from deliveries, inbound apart from outbound
        self.assertEqual(len(listing.kinds), len(Kind))
        self.assertEqual(listing.kinds, KIND_ORDER)
        self.assertEqual(set(KIND_ORDER), set(Kind))
        self.assertEqual(len(KIND_ORDER), len(set(KIND_ORDER)))

    def test_no_transactions(self):
        listing = calculate_listing([])

        self.assertEqual((listing.entries, listing.kinds, listing.first, listing.last), ((), (), None, None))


if __name__ == "__main__":
    unittest.main()
