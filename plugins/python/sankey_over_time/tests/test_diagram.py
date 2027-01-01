"""What is put together in the page: ``diagram.js``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import PLUGIN

from page_scripts import needs_engine, run_scripts

SCRIPTS = [PLUGIN / "calculating" / "diagram.js"]


def holding(day, account, security, value, paid=1):
    return {
        "day": day, "account": account, "security": security, "shares": 1, "price": value, "value": value, "paid": paid,
    }


def flow(day, security, source, target, before=None, after=None, paid=1, received=None, deliveries=False):
    return {
        "day": day, "security": security, "source": source, "target": target, "shares": 1, "valueBefore": before,
        "valueAfter": after, "paid": paid, "received": received, "hasDeliveries": deliveries,
    }


def diagram(holdings, flows=(), measure="value", limit=0.1):
    data = {"holdings": holdings, "flows": list(flows)}
    return run_scripts(SCRIPTS, [("holdingsDiagram", "of", (data, {"measure": measure, "limit": limit}))])[0]


def shown(found):
    return [(block["day"], block["account"], block["security"], block["size"]) for block in found["blocks"]]


@needs_engine
class DiagramTest(unittest.TestCase):
    def test_blocks_come_by_day_account_and_security_and_the_combined_one_last(self):
        found = diagram(
            [
                holding(1, 0, 0, 900), holding(0, 1, 0, 400), holding(0, 0, 3, 10), holding(0, 0, 2, 20),
                holding(0, 0, 1, 500),
            ]
        )

        self.assertEqual(shown(found), [(0, 0, 1, 500), (0, 0, None, 30), (0, 1, 0, 400), (1, 0, 0, 900)])
        self.assertEqual(sorted(found["blocks"][1]["members"]), [2, 3])

    def test_what_was_large_once_is_never_combined(self):
        found = diagram(
            [
                holding(0, 0, 0, 90), holding(0, 0, 1, 10), holding(1, 0, 0, 1000), holding(1, 0, 1, 1),
                holding(1, 0, 2, 1), holding(1, 0, 3, 1),
            ]
        )

        self.assertEqual([entry[2] for entry in shown(found)], [0, 1, 0, 1, None])

    def test_all_securities_accounts_count_together(self):
        # 6 in each of two accounts are 12 of 112
        holdings = [holding(0, 0, 0, 100), holding(0, 0, 1, 6), holding(0, 1, 1, 6), holding(0, 1, 2, 0)]

        self.assertEqual([entry[2] for entry in shown(diagram(holdings))], [0, 1, 1, 2])

    def test_one_small_security_alone_stays_as_it_is(self):
        self.assertEqual([entry[2] for entry in shown(diagram([holding(0, 0, 0, 99), holding(0, 0, 1, 1)]))], [0, 1])

    def test_without_a_limit_nothing_is_combined(self):
        holdings = [holding(0, 0, 0, 1000), holding(0, 0, 1, 1), holding(0, 0, 2, 0)]

        self.assertEqual([entry[2] for entry in shown(diagram(holdings, limit=0))], [0, 1, 2])

    def test_bands_lead_from_block_to_block_with_the_value_at_each(self):
        holdings = [holding(0, 0, 0, 40), holding(1, 1, 0, 60)]
        found = diagram(holdings, [flow(1, 0, 0, 1, 40, 60), flow(0, 0, None, 0, None, 40), flow(1, 0, 0, None, 5)])
        ids = [block["id"] for block in found["blocks"]]
        moved, came, left = found["bands"]

        self.assertEqual((moved["from"], moved["to"], moved["start"], moved["end"]), (*ids, 40, 60))
        self.assertEqual((came["to"], came["end"], "from" in came), (ids[0], 40, False))
        self.assertEqual((left["from"], left["start"], "to" in left), (ids[0], 5, False))

    def test_the_amount_paid_is_the_same_at_both_ends(self):
        found = diagram([holding(0, 0, 0, 40, paid=7)], [flow(1, 0, 0, 0, 40, 60, paid=7)], measure="paid")

        self.assertEqual(shown(found), [(0, 0, 0, 7)])
        self.assertEqual((found["bands"][0]["start"], found["bands"][0]["end"]), (7, 7))

    def test_bands_of_combined_securities_are_added_up(self):
        holdings = [holding(0, 0, 0, 1000), holding(0, 0, 1, 10), holding(0, 0, 2, 20)]
        flows = [
            flow(1, 1, 0, None, 10, paid=8, received=11),
            flow(1, 2, 0, None, 20, paid=15, received=25, deliveries=True),
            flow(1, 0, 0, None, 1000, received=1),
        ]
        small, large = diagram(holdings, flows)["bands"]

        self.assertEqual((small["start"], small["paid"], small["received"]), (30, 23, 36))
        self.assertEqual((small["hasDeliveries"], small["members"], small["valueAfter"]), (True, [1, 2], None))
        self.assertEqual(large["start"], 1000)


if __name__ == "__main__":
    unittest.main()
