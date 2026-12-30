import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

from support import load_document

from builders import DOLLAR, EURO, booking, dollars

from parse import TransactionKind

from calculating import calculate


class CalculateTest(unittest.TestCase):
    def test_sample_document(self):
        results = calculate(load_document())

        self.assertEqual((results.currency, results.left_out_since), ("EUR", None))
        self.assertEqual((results.days[0], results.days[-1]), (date(2023, 1, 2), date(2024, 8, 1)))
        self.assertEqual(len(results.net_worth.values), len(results.days))
        self.assertEqual((results.net_worth.values[0], results.net_worth.values[-1]), (D("1000.00"), D("1180.75")))

    def test_with_the_exchange_rates_of_the_file(self):
        deposits = (
            booking(TransactionKind.DEPOSIT, "2024-01-01", "7", EURO),
            booking(TransactionKind.DEPOSIT, "2024-01-02", "100", DOLLAR),
        )
        document = replace(load_document(), transactions=deposits, exchange_rates=dollars(("2024-01-01", "1.25")))

        self.assertEqual(calculate(document).net_worth.values, (D("7.00"), D("87.00")))

    def test_each_day_with_a_transaction_once_and_in_their_order(self):
        def booked(*days):
            deposits = tuple(booking(TransactionKind.DEPOSIT, day, "7", EURO) for day in days)
            return calculate(replace(load_document(), transactions=deposits)).booked

        self.assertEqual(booked("2024-03-01", "2024-02-28", "2024-03-05", "2024-03-01"), (0, 2, 6))
        # the days do not go back to a mistyped year
        self.assertEqual(booked("0024-03-01", "2024-03-01", "2024-03-05"), (36520, 36524))

    def test_a_file_without_transactions(self):
        results = calculate(replace(load_document(), transactions=()))

        self.assertEqual((results.days, results.booked, results.net_worth.values), ((), (), ()))


if __name__ == "__main__":
    unittest.main()
