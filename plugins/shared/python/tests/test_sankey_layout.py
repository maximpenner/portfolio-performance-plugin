"""Where a Sankey diagram has its blocks and bands: ``pp-sankey-layout.js`` of ``plugins/shared/web``, run outside
of a page together with the libraries it uses.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import SHARED

from page_scripts import needs_engine, run_scripts

WEB = SHARED / "web"
SCRIPTS = [
    WEB / "vendor" / "d3-array" / "d3-array.min.js",
    WEB / "vendor" / "d3-sankey" / "d3-sankey.min.js",
    WEB / "pp-sankey-layout.js",
]
# 100 pixels for the blocks of a column, and 300 from one column to the next
AREA = {"left": 50, "right": 360, "top": 0, "bottom": 100, "blockWidth": 10, "padding": 5}


def block(id_, column, value, group=None):
    return {"id": id_, "column": column, "label": id_, "value": value, "group": group}


def layout_of(columns, blocks, bands, lanes=None, **area):
    data = {"columns": ["c%d" % index for index in range(columns)], "blocks": blocks, "bands": bands, "lanes": lanes}
    return run_scripts(SCRIPTS, [("ppSankeyLayout", "of", (data, dict(AREA, **area)))])[0]


def most_blocks(columns, blocks, lanes=None):
    data = {"columns": [""] * columns, "blocks": blocks, "lanes": lanes}
    return run_scripts(SCRIPTS, [("ppSankeyLayout", "mostBlocks", (data,))])[0]


def height(place):
    return place["bottom"] - place["top"]


@needs_engine
class SankeyLayoutTest(unittest.TestCase):
    def test_blocks_are_as_tall_as_their_values_in_every_column(self):
        found = layout_of(2, [block("a", 0, 30), block("b", 0, 10), block("c", 1, 80)], [])

        a, b, c = (height(place) for place in found["blocks"])
        self.assertAlmostEqual(a / b, 3)
        self.assertAlmostEqual(c / b, 8)

    def test_the_fullest_column_has_room(self):
        found = layout_of(2, [block("a", 0, 30), block("b", 1, 80), block("c", 1, 20)], [])

        for place in found["blocks"]:
            self.assertGreaterEqual(place["top"], -0.001)
            self.assertLessEqual(place["bottom"], 100.001)
        # the padding above, and the one between the two
        self.assertAlmostEqual(sum(height(place) for place in found["blocks"][1:]), 90)

    def test_the_columns_from_the_left_to_the_right(self):
        found = layout_of(3, [block("a", 0, 1), block("b", 2, 1)], [], right=660)

        self.assertEqual([place["left"] for place in found["blocks"]], [50, 650])
        self.assertEqual([place["right"] for place in found["blocks"]], [60, 660])

    def test_a_single_column(self):
        found = layout_of(1, [block("a", 0, 5)], [{"to": "a", "end": 5}])

        self.assertEqual(found["blocks"][0]["left"], 50)
        self.assertAlmostEqual(height(found["bands"][0]["right"]), height(found["blocks"][0]))

    def test_the_order_of_the_blocks_stays(self):
        # without an order, the bands would cross less if the two changed places
        blocks = [block("a", 0, 10), block("b", 0, 10), block("c", 1, 10), block("d", 1, 10)]
        bands = [{"from": "a", "to": "d", "start": 10, "end": 10}, {"from": "b", "to": "c", "start": 10, "end": 10}]
        a, b, c, d = layout_of(2, blocks, bands)["blocks"]

        self.assertLess(a["bottom"], b["top"])
        self.assertLess(c["bottom"], d["top"])

    def test_groups_are_further_apart_than_the_blocks_of_a_group(self):
        blocks = [block("a", 0, 40, "x"), block("b", 0, 40, "x"), block("c", 0, 40, "y")]
        a, b, c = layout_of(1, blocks, [])["blocks"]

        self.assertAlmostEqual(b["top"] - a["bottom"], 5)
        self.assertAlmostEqual(c["top"] - b["bottom"], 10)
        self.assertEqual([place["isFirstOfGroup"] for place in (a, b, c)], [True, False, True])

    def test_a_band_has_a_width_of_its_own_at_each_end(self):
        found = layout_of(
            2, [block("a", 0, 40), block("b", 1, 80)], [{"from": "a", "to": "b", "start": 40, "end": 80}]
        )
        (band,), (a, b) = found["bands"], found["blocks"]

        self.assertEqual((band["left"]["x"], band["right"]["x"]), (a["right"], b["left"]))
        self.assertAlmostEqual(height(band["left"]), height(a))
        self.assertAlmostEqual(height(band["right"]), height(b))
        self.assertFalse(band["isOpen"])

    def test_bands_fill_their_block_in_the_order_of_what_they_lead_to_and_the_open_one_is_last(self):
        blocks = [block("a", 0, 40), block("b", 1, 10), block("c", 1, 20)]
        bands = [
            {"from": "a", "start": 10},
            {"from": "a", "to": "c", "start": 20, "end": 20},
            {"from": "a", "to": "b", "start": 10, "end": 10},
        ]
        found = layout_of(2, blocks, bands)
        gone, to_c, to_b = (band["left"] for band in found["bands"])
        a = found["blocks"][0]

        self.assertAlmostEqual(to_b["top"], a["top"])
        self.assertAlmostEqual(to_c["top"], to_b["bottom"])
        self.assertAlmostEqual(gone["top"], to_c["bottom"])
        self.assertAlmostEqual(gone["bottom"], a["bottom"])

    def test_a_band_in_the_open_ends_before_the_next_column_as_wide_as_at_its_block(self):
        found = layout_of(2, [block("a", 0, 10), block("b", 1, 10)], [{"from": "a", "start": 5}, {"to": "b", "end": 5}])
        gone, come = found["bands"]

        self.assertEqual((gone["left"]["x"], gone["right"]["x"]), (60, 104))
        self.assertEqual((come["left"]["x"], come["right"]["x"]), (306, 350))
        for band in (gone, come):
            self.assertTrue(band["isOpen"])
            self.assertAlmostEqual(height(band["left"]), height(band["right"]))

    def test_a_band_that_leads_nowhere_is_left_out(self):
        blocks = [block("a", 0, 10), block("b", 2, 10)]
        bands = [
            {"from": "a", "to": "b", "start": 1, "end": 1},
            {"from": "a", "to": "missing", "start": 1, "end": 1},
            {"start": 1},
            {"from": "a", "to": None, "start": 1},
        ]

        self.assertEqual([band["index"] for band in layout_of(3, blocks, bands)["bands"]], [3])

    def test_blocks_without_a_value(self):
        found = layout_of(2, [block("a", 0, 0), block("b", 1, 0)], [{"from": "a", "to": "b", "start": 0, "end": 0}])

        self.assertEqual([height(place) for place in found["blocks"]], [0, 0])
        self.assertEqual(height(found["bands"][0]["left"]), 0)


@needs_engine
class LanesTest(unittest.TestCase):
    # x becomes smaller, y larger; z is there in the last column only
    BLOCKS = [
        block("x0", 0, 60, "x"), block("y0", 0, 10, "y"),
        block("x1", 1, 10, "x"), block("y1", 1, 20, "y"), block("z1", 1, 5, "z"),
    ]

    def test_a_group_keeps_its_place_where_it_needs_less(self):
        x0, y0, x1, y1, z1 = layout_of(2, self.BLOCKS, [], lanes=["x", "y", "z"])["blocks"]

        self.assertAlmostEqual(x0["top"], x1["top"])
        self.assertAlmostEqual(y0["top"], y1["top"])
        # twice the padding below the highest block of the group before
        self.assertAlmostEqual(y1["top"] - x0["bottom"], 10)
        self.assertAlmostEqual(z1["top"] - y1["bottom"], 10)

    def test_without_lanes_the_others_take_the_room(self):
        x0, y0, x1, y1, _ = layout_of(2, self.BLOCKS, [])["blocks"]

        self.assertLess(y1["top"], x0["bottom"])

    def test_the_lanes_fill_the_height_and_the_scale_is_the_same_everywhere(self):
        found = layout_of(2, self.BLOCKS, [], lanes=["x", "y", "z"])["blocks"]

        self.assertAlmostEqual(found[0]["top"], 5)
        self.assertAlmostEqual(found[4]["bottom"], 100)
        for place, entry in zip(found, self.BLOCKS):
            # 100 less 5 above and twice 10 between the lanes, for 60 + 20 + 5
            self.assertAlmostEqual(height(place), entry["value"] * 75 / 85)

    def test_the_order_is_the_one_of_the_lanes_and_a_group_they_do_not_name_is_last(self):
        x0, y0, _, _, z1 = layout_of(2, self.BLOCKS, [], lanes=["nothing", "z", "y"])["blocks"]

        self.assertAlmostEqual(z1["top"], 5)
        self.assertLess(z1["bottom"], y0["top"])
        self.assertLess(y0["bottom"], x0["top"])

    def test_the_padding_counts_for_the_height_of_a_lane(self):
        # the column with the smaller sum is the higher one: it has three blocks
        blocks = [block("a", 0, 31, "x")] + [block("b%d" % index, 1, 10, "x") for index in range(3)]
        found = layout_of(2, blocks + [block("y", 0, 30, "y")], [], lanes=["x", "y"])["blocks"]

        self.assertAlmostEqual(found[4]["top"] - found[3]["bottom"], 10)
        self.assertAlmostEqual(found[2]["top"] - found[1]["bottom"], 5)
        self.assertAlmostEqual(found[4]["bottom"], 100)

    def test_bands_lie_at_their_blocks(self):
        bands = [{"from": "x0", "to": "x1", "start": 20, "end": 10}, {"from": "x0", "to": "y1", "start": 5, "end": 6}]
        found = layout_of(2, self.BLOCKS, bands, lanes=["x", "y", "z"])
        (stays, moves), (x0, _, x1, y1, _) = found["bands"], found["blocks"]

        self.assertAlmostEqual(stays["left"]["top"], x0["top"])
        self.assertAlmostEqual(stays["right"]["bottom"], x1["bottom"])
        self.assertAlmostEqual(moves["left"]["top"], stays["left"]["bottom"])
        self.assertAlmostEqual(moves["right"]["top"], y1["top"])
        self.assertAlmostEqual(height(moves["right"]) / height(y1), 6 / 20)

    def test_very_many_blocks_still_have_a_height(self):
        found = layout_of(1, [block(str(index), 0, 1, "x") for index in range(60)], [], lanes=["x"])["blocks"]

        # half of the 95 pixels for the blocks
        self.assertAlmostEqual(sum(height(place) for place in found), 47.5)
        self.assertAlmostEqual(found[-1]["bottom"], 100)

    def test_blocks_without_a_value(self):
        found = layout_of(1, [block("a", 0, 0, "x")], [], lanes=["x"])

        self.assertEqual(height(found["blocks"][0]), 0)

    def test_for_how_many_blocks_there_must_be_room(self):
        blocks = [
            block("a", 0, 1, "x"), block("b", 0, 1, "x"), block("c", 0, 1, "y"),
            block("d", 1, 1, "x"), block("e", 1, 1, "y"), block("f", 1, 1, "y"),
        ]

        self.assertEqual(most_blocks(2, blocks), 3)
        self.assertEqual(most_blocks(2, blocks, lanes=["x", "y"]), 4)


if __name__ == "__main__":
    unittest.main()
