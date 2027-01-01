"""The part of a chart that is shown, and its bars: ``pp-chart-range.js``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import SHARED

from page_scripts import needs_engine, run_scripts

SCRIPTS = [SHARED / "web" / "pp-chart-range.js"]

AREA = {"left": 100, "top": 0, "right": 200, "bottom": 50}


def call(function, *arguments):
    """What the function returns for each of the arguments, which are lists."""
    return run_scripts(SCRIPTS, [("ppChartRange", function, entry) for entry in arguments])


def inside(*lines):
    """For each line, given as x and y of both ends, what is left of it in AREA, as such figures."""
    parts = call("inside", *([{"x": a, "y": b}, {"x": c, "y": d}, AREA] for a, b, c, d in lines))
    return [part and tuple(round(part[end][axis]) for end in ("from", "to") for axis in ("x", "y")) for part in parts]


@needs_engine
class ChartRangeTest(unittest.TestCase):
    def test_both_ends_of_a_range_are_shown(self):
        shown = call("shown", [[10, 11, 12, 13], {"from": 1, "to": 2}], [[10, 11], None])
        self.assertEqual(shown, [[11, 12], [10, 11]])

    def test_a_line_inside_stays_as_it_is(self):
        lines = [(110, 10, 190, 40), (100, 0, 200, 50), (150, 10, 150, 40), (150, 20, 150, 20)]

        self.assertEqual(inside(*lines), lines)
        for part in call("inside", *([{"x": a, "y": b}, {"x": c, "y": d}, AREA] for a, b, c, d in lines)):
            self.assertEqual((part["isFromCut"], part["isToCut"]), (False, False))

    def test_a_line_that_goes_on_outside_is_cut_off(self):
        level, both, steep = call(
            "inside",
            [{"x": 150, "y": 20}, {"x": 900, "y": 20}, AREA],
            [{"x": 900, "y": 20}, {"x": -900, "y": 20}, AREA],
            [{"x": 150, "y": -500}, {"x": 150, "y": 30}, AREA],
        )

        self.assertEqual((level["isFromCut"], level["isToCut"]), (False, True))
        self.assertEqual((both["isFromCut"], both["isToCut"]), (True, True))
        self.assertEqual((steep["isFromCut"], steep["isToCut"]), (True, False))
        self.assertAlmostEqual(level["to"]["x"], 200, delta=1)
        self.assertAlmostEqual(both["from"]["x"], 200, delta=1)
        self.assertAlmostEqual(both["to"]["x"], 100, delta=1)
        self.assertAlmostEqual(steep["from"]["y"], 0, delta=1)

    def test_a_line_outside_is_left_out(self):
        self.assertEqual(
            inside((0, 20, 90, 20), (210, 20, 300, 20), (110, -30, 190, -30), (110, 60, 190, 60), (0, 40, 110, 400)),
            [None] * 5,
        )


@needs_engine
class BarsTest(unittest.TestCase):
    def test_wide_bars_leave_air_between_the_categories(self):
        self.assertEqual(call("barsIn", [100, 1], [14, 1], [40, 2]), [0.6, 0.6, 0.6])

    def test_narrow_bars_take_some_of_the_air(self):
        one, two = call("barsIn", [10, 1], [20, 2])

        # 8 pixels for each bar
        self.assertAlmostEqual(one, 0.8)
        self.assertAlmostEqual(two, 0.8)

    def test_bars_of_many_categories_are_kept_apart(self):
        five, four, one = call("barsIn", [5, 1], [4, 1], [1, 3])

        # one pixel of air, and at least three quarters of the room for the bars
        self.assertAlmostEqual(five, 0.8)
        self.assertEqual((four, one), (0.75, 0.75))

    def test_bars_are_piled_if_two_are_on_the_same_side_of_zero(self):
        found = call(
            "isPiled",
            [[[1, 2], [0, 3]]],
            [[[0, -2], [1, -3]]],
            [[[1, 2], [-1, -3]]],
            [[[1, 0], [0, 3]]],
            [[[1, None], [None, 3]]],
            [[[1, 0], [-1, 0]]],
            [[[1, 2]]],
            [[]],
        )
        self.assertEqual(found, [True, True, False, False, False, False, False, False])


if __name__ == "__main__":
    unittest.main()
