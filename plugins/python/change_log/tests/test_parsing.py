import unittest
from dataclasses import replace
from datetime import datetime

from support import load_document

from parsing import parse_opening


class OpeningTest(unittest.TestCase):
    def test_the_file_is_as_it_was(self):
        document = load_document()
        opening = parse_opening(document)
        before = {transaction.uuid: transaction for transaction in opening.transactions}

        self.assertEqual(opening.opened_at, datetime(2024, 12, 31, 9, 15))
        self.assertIn("t0", before)
        self.assertNotIn("t12", before)
        # a security that is gone, and an account that had another name
        self.assertEqual(before["t0"].security.name, "Gone & Co.")
        self.assertEqual(before["t1"].account.name, "Cash")
        self.assertEqual(document.transactions[0].account.name, "Cash EUR")

    def test_a_document_without_the_section_has_no_opening(self):
        document = load_document()
        raw = {name: section for name, section in document.raw.items() if name != "atOpening"}

        self.assertIsNone(parse_opening(replace(document, raw=raw)))


if __name__ == "__main__":
    unittest.main()
