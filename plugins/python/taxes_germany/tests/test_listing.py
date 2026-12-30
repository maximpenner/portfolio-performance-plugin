"""The order in which accounts are listed, and that it changes no figure."""

import unittest
from dataclasses import replace

from example import P, Q, example
from page_parts import data_of, render
from support import portfolio

from calculating.listing import accounts_by_name


class AccountsByNameTest(unittest.TestCase):
    def test_capitals_and_accents_make_no_difference(self):
        names = ["Zebra", "\u00d6sterreich", "alpha", "Ost", "Beta", "\u00c4rzte", "Arzt"]
        accounts = [replace(portfolio(str(place)), name=name) for place, name in enumerate(names)]

        self.assertEqual(
            [account.name for account in accounts_by_name(accounts)],
            ["alpha", "Arzt", "\u00c4rzte", "Beta", "Ost", "\u00d6sterreich", "Zebra"],
        )

    def test_the_same_name_stays_in_its_order(self):
        accounts = [replace(portfolio(uuid), name="Depot") for uuid in "CAB"]
        self.assertEqual([account.uuid for account in accounts_by_name(accounts)], ["C", "A", "B"])

    def test_another_name_changes_only_what_is_listed(self):
        """What the page calculates with is in the order of the file: the losses are used up in it."""
        names = {P.uuid: "Zebra", Q.uuid: "Alpha"}

        def renamed(one):
            return one and replace(one, name=names.get(one.uuid, one.name))

        file = example()
        other = replace(
            file,
            portfolios=tuple(renamed(one) for one in file.portfolios),
            transactions=tuple(
                replace(one, portfolio=renamed(one.portfolio), target_portfolio=renamed(one.target_portfolio))
                for one in file.transactions
            ),
        )
        before, after = data_of(render(file)), data_of(render(other))

        self.assertEqual(before["rows"], after["rows"])
        self.assertEqual([one for one in before["accountOrder"] if one in names], ["P", "Q"])
        self.assertEqual([one for one in after["accountOrder"] if one in names], ["Q", "P"])


if __name__ == "__main__":
    unittest.main()
