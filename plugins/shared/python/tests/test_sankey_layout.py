"""Where a Sankey diagram has its blocks and bands, and in which order: ``pp-sankey-layout.js`` and
``pp-sankey-order.js`` of ``plugins/shared/web``, run outside of a page together with the libraries they use.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest
from itertools import permutations

from support import SHARED

from page_scripts import needs_engine, run_scripts

WEB = SHARED / "web"
SCRIPTS = [
    WEB / "vendor" / "d3-array" / "d3-array.min.js",
    WEB / "vendor" / "d3-sankey" / "d3-sankey.min.js",
    WEB / "pp-sankey-layout.js",
    WEB / "pp-sankey-order.js",
]
# 100 pixels for the blocks of a column, and 300 from one column to the next
AREA = {"left": 50, "right": 360, "top": 0, "bottom": 100, "blockWidth": 10, "padding": 5}


def block(id_, column, value, group=None):
    return {"id": id_, "column": column, "label": id_, "value": value, "group": group}


def data_of(columns, blocks, bands, lanes=None, lines=None):
    names = ["c%d" % index for index in range(columns)]
    return {"columns": names, "blocks": blocks, "bands": bands, "lanes": lanes, "lines": lines}


def layout_of(columns, blocks, bands, lanes=None, lines=None, **area):
    data = data_of(columns, blocks, bands, lanes, lines)
    return run_scripts(SCRIPTS, [("ppSankeyLayout", "of", (data, dict(AREA, **area)))])[0]


def with_fewest_turns(data):
    return run_scripts(SCRIPTS, [("ppSankeyOrder", "withFewestTurns", (data, AREA))])[0]


def turns_of(*diagrams):
    """Of the bands of each, as they are drawn."""
    layouts = run_scripts(SCRIPTS, [("ppSankeyLayout", "of", (data, AREA)) for data in diagrams])
    return run_scripts(SCRIPTS, [("ppSankeyOrder", "turnsOf", (layout["bands"],)) for layout in layouts])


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

        # the same if each of them is a group
        names = [str(index) for index in range(60)]
        found = layout_of(1, [block(name, 0, 1, name) for name in names], [], lanes=names)["blocks"]
        self.assertAlmostEqual(sum(height(place) for place in found), 47.5)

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


@needs_engine
class LinesTest(unittest.TestCase):
    BLOCKS = LanesTest.BLOCKS

    def test_no_lines_unless_they_are_wanted(self):
        self.assertEqual(layout_of(2, self.BLOCKS, [])["lines"], [])

    def test_in_lanes_they_are_level_and_above_the_name_of_the_next_group(self):
        names = ["x", "y", "z"]
        found = layout_of(2, self.BLOCKS, [], lanes=names, lines=names)
        x0, y0, _, y1, z1 = found["blocks"]

        # three paddings between the groups: one above the line, and two below it for the name
        self.assertAlmostEqual(y0["top"] - x0["bottom"], 15)
        for line, top in zip(found["lines"], (y0["top"], z1["top"])):
            self.assertAlmostEqual(line[0], top - 10)
            self.assertAlmostEqual(line[1], top - 10)
        self.assertEqual(len(found["lines"]), 2)
        self.assertAlmostEqual(z1["bottom"], 100)

    def test_in_lanes_they_are_level_also_if_a_group_is_missing_at_the_end(self):
        names = ["x", "y", "z"]
        blocks = [block("x0", 0, 9, "x"), block("y0", 0, 9, "y"), block("x1", 1, 9, "x"), block("z1", 1, 9, "z")]
        found = layout_of(2, blocks, [], lanes=names, lines=names)

        self.assertAlmostEqual(found["lines"][0][0], found["blocks"][1]["top"] - 10)
        self.assertAlmostEqual(found["lines"][0][1], found["lines"][0][0])

    def test_without_lanes_they_are_between_the_groups_of_each_column(self):
        found = layout_of(2, self.BLOCKS, [], lines=["x", "y", "z"])
        x0, y0, x1, y1, z1 = found["blocks"]
        first, second = found["lines"]

        self.assertTrue(x0["bottom"] < first[0] < y0["top"])
        self.assertTrue(x1["bottom"] < first[1] < y1["top"])
        self.assertTrue(y1["bottom"] < second[1] < z1["top"])
        self.assertAlmostEqual(second[1], z1["top"] - 10)
        self.assertAlmostEqual(first[1], y1["top"] - 10)
        # it makes way for what is above it, and not by more than it has to
        self.assertAlmostEqual(first[0], x0["bottom"] + 5)
        # z is not in the first column, but y is at the bottom there
        self.assertGreater(second[0], y0["bottom"])

    def test_without_lanes_they_are_level_where_there_is_room(self):
        blocks = [block("x0", 0, 2, "x"), block("x1", 1, 5, "x"), block("y1", 1, 50, "y"), block("y2", 2, 5, "y")]
        bands = [{"from": "x0", "to": "x1", "start": 2, "end": 5}, {"from": "y1", "to": "y2", "start": 5, "end": 5}]
        found = layout_of(3, blocks, bands, lines=["x", "y"])
        line = found["lines"][0]

        # the first column has nothing below it, and the last one nothing above it
        self.assertLess(found["blocks"][0]["bottom"], line[0])
        self.assertLess(line[2], found["blocks"][3]["top"])
        self.assertAlmostEqual(line[0], line[1])

    def test_with_very_many_blocks_they_still_cross_none(self):
        blocks = [block("%s%d" % (name, index), 0, 1, name) for name in "xy" for index in range(30)]
        for lanes in (None, ["x", "y"]):
            found = layout_of(1, blocks, [], lanes=lanes, lines=["x", "y"])
            self.assertLess(found["blocks"][29]["bottom"], found["lines"][0][0])
            self.assertLess(found["lines"][0][0], found["blocks"][30]["top"])


def chain(name, values, group):
    """A block in each column, and the bands between them."""
    blocks = [dict(block(name + str(column), column, value, group), label=name) for column, value in enumerate(values)]
    bands = [
        {"from": name + str(column), "to": name + str(column + 1), "start": value, "end": values[column + 1]}
        for column, value in enumerate(values[:-1])
    ]
    return blocks, bands


def chains(*parts):
    """Several of them, with the blocks column by column."""
    made = [chain(*part) for part in parts]
    blocks = sorted((entry for blocks, _ in made for entry in blocks), key=lambda entry: entry["column"])
    return blocks, [band for _, bands in made for band in bands]


@needs_engine
class FewestTurnsTest(unittest.TestCase):
    def names(self, data, column=0):
        return [entry["label"] for entry in data["blocks"] if entry["column"] == column]

    def test_what_changes_its_height_goes_below_what_does_not(self):
        parts = chains(("grows", (5, 40), "x"), ("same", (20, 20), "x"))
        data = data_of(2, *parts, lanes=["x"])
        found = with_fewest_turns(data)

        before, after = turns_of(data, found)
        self.assertGreater(before, 20)
        self.assertEqual(after, 0)
        for column in (0, 1):
            self.assertEqual(self.names(found, column), ["same", "grows"])

    def test_groups_between_which_something_is_moved_are_side_by_side(self):
        blocks = [block("a0", 0, 10, "a"), block("m0", 0, 30, "m"), block("b1", 1, 10, "b"), block("m1", 1, 30, "m")]
        bands = [{"from": "a0", "to": "b1", "start": 10, "end": 10}, {"from": "m0", "to": "m1", "start": 30, "end": 30}]
        names = ["a", "m", "b"]
        # a name without blocks is not in the order that is found
        data = data_of(2, blocks, bands, lanes=names + ["nothing"], lines=names)
        found = with_fewest_turns(data)

        self.assertEqual(sorted(found["lanes"]), sorted(names))
        self.assertEqual(found["lanes"], found["lines"])
        self.assertNotEqual(found["lanes"][1], "m")
        self.assertLess(*turns_of(found, data))

    def test_every_block_is_still_there_and_the_groups_stay_together(self):
        blocks, bands = chains(
            ("a", (10, 30, 5), "x"), ("b", (20, 20, 20), "x"), ("c", (5, 1, 15), "y"), ("d", (8, 8, 30), "y")
        )
        for lanes in (None, ["x", "y"]):
            data = data_of(3, blocks, bands, lanes=lanes)
            found = with_fewest_turns(data)

            self.assertEqual(sorted(entry["id"] for entry in found["blocks"]), sorted(entry["id"] for entry in blocks))
            self.assertEqual((found["bands"], found["lanes"] is None), (bands, lanes is None))
            self.assertLessEqual(*turns_of(found, data))
            for column in range(3):
                groups = [entry["group"] for entry in found["blocks"] if entry["column"] == column]
                self.assertEqual(len([1 for a, b in zip(groups, groups[1:]) if a != b]), 1)

    def test_without_lanes_it_is_the_best_of_all_orders_of_few_blocks(self):
        parts = (("a", (30, 2, 30), "x"), ("b", (5, 30, 5), "x"), ("c", (20, 2, 2), "x"), ("d", (1, 9, 20), "x"))
        given = data_of(3, *chains(*parts))
        found, before, *others = turns_of(
            with_fewest_turns(given), given, *(data_of(3, *chains(*order)) for order in permutations(parts))
        )

        self.assertLess(found, before)
        self.assertAlmostEqual(found, min(others))

    def test_in_lanes_it_is_the_best_of_all_orders_of_few_blocks(self):
        parts = (("a", (30, 2, 30), "x"), ("b", (5, 30, 5), "x"), ("c", (20, 18, 20), "x"), ("d", (1, 2, 3), "y"))
        given = data_of(3, *chains(*parts), lanes=["x", "y"])
        found, before, *others = turns_of(
            with_fewest_turns(given),
            given,
            *(data_of(3, *chains(*order), lanes=[order[0][2]]) for order in permutations(parts)),
        )

        self.assertLess(found, before)
        self.assertAlmostEqual(found, min(others))

    def test_the_given_order_stays_if_no_other_one_is_better(self):
        # where q is alone it comes first, so an order of its own would put it above p
        blocks = [
            dict(block("q0", 0, 5, "x"), label="q"),
            dict(block("p1", 1, 5, "x"), label="p"),
            dict(block("q1", 1, 5, "x"), label="q"),
        ]

        self.assertEqual(with_fewest_turns(data_of(2, blocks, [], lanes=["x"]))["blocks"], blocks)

    def test_a_band_in_the_open_is_the_last_one_at_its_block_also_for_the_search(self):
        # what was there before stays level if it is at the top, whatever was bought
        blocks = [
            dict(block("b0", 0, 20, "x"), label="b"),
            dict(block("c0", 0, 20, "x"), label="c"),
            dict(block("a0", 0, 10, "x"), label="a"),
            dict(block("a1", 1, 30, "x"), label="a"),
        ]
        bands = [{"to": "a1", "end": 20}, {"from": "a0", "to": "a1", "start": 10, "end": 10}]
        given = data_of(2, blocks, bands, lanes=["x"])

        found, before = turns_of(with_fewest_turns(given), given)
        self.assertGreater(before, 20)
        self.assertEqual(found, 0)

    def test_the_room_between_blocks_and_between_groups_counts(self):
        # without it another order would look like the best one
        def entry(name, column, value):
            return dict(block("%s_%d" % (name, column), column, value, name[0]), label=name)

        blocks = [
            entry("a1", 0, 30), entry("b1", 0, 10), entry("c1", 0, 30), entry("c2", 0, 20),
            entry("a1", 1, 30), entry("b1", 1, 2), entry("c2", 1, 30),
        ]
        bands = [
            {"from": "c2_0", "to": "c2_1", "start": 2, "end": 2},
            {"from": "c1_0", "to": "a1_1", "start": 5, "end": 5},
            {"from": "a1_0", "to": "b1_1", "start": 1, "end": 1},
        ]
        best = sorted(blocks, key=lambda entry: (entry["column"], ["c2", "c1", "a1", "b1"].index(entry["label"])))
        given = data_of(2, blocks, bands, lanes=["a", "b", "c"])

        found, before, least = turns_of(with_fewest_turns(given), given, data_of(2, best, bands, lanes=["c", "a", "b"]))
        self.assertLess(found, before)
        self.assertAlmostEqual(found, least)

    def test_it_finds_the_best_order_of_several_groups(self):
        # each of them moves something to another one that is far away, or sells it
        names = "abcdef"
        blocks = [block(name + str(column), column, 10, name) for column in (0, 1) for name in names]
        pairs = ("ad", "da", "be", "eb", "cf", "fc")
        bands = [{"from": a + "0", "to": b + "1", "start": 6, "end": 6} for a, b in pairs]
        bands += [{"from": name + "0", "start": 4} for name in names]

        def given(order):
            return data_of(2, sorted(blocks, key=lambda entry: order.index(entry["group"])), bands, lanes=list(order))

        found, before, best = turns_of(with_fewest_turns(given(names)), given(names), given("adbecf"))
        self.assertLess(found, before)
        self.assertAlmostEqual(found, best)

    def test_what_only_gets_wider_or_narrower_does_not_turn(self):
        def band(left, right):
            return {"left": dict(zip(("top", "bottom"), left)), "right": dict(zip(("top", "bottom"), right))}

        bands = [band((10, 20), (10, 40)), band((10, 20), (5, 25)), band((10, 20), (10.5, 20.5))]
        self.assertEqual(run_scripts(SCRIPTS, [("ppSankeyOrder", "turnsOf", (bands,))])[0], 0)
        # 7 and 9 down, 8 up: each as far as its end that moves less, and 20 for each
        bands = [band((10, 20), (17, 29)), band((20, 30), (12, 20))]
        self.assertEqual(run_scripts(SCRIPTS, [("ppSankeyOrder", "turnsOf", (bands,))])[0], 7 + 8 + 40)


if __name__ == "__main__":
    unittest.main()
