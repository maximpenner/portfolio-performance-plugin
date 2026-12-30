"""What is typed into the time filter: ``pp-period-times.js`` of ``plugins/shared/web``, run outside of a page.

It needs ``node`` or ``gjs``, see ``plugins/shared/testing/page_scripts.py``.
Without either the tests are skipped.
"""

import unittest

from support import SHARED

from page_scripts import needs_engine, run_scripts

SCRIPTS = [SHARED / "web" / "pp-period-times.js"]


def call(function, *arguments):
    """What the function returns for each of the arguments, which are lists."""
    return run_scripts(SCRIPTS, [("ppPeriodTimes", function, entry) for entry in arguments])


@needs_engine
class PeriodTimesTest(unittest.TestCase):
    def test_a_time_as_it_is_typed(self):
        typed = ["9:30", "09.30", "930", " 0930 ", "0:00", "23:59"]
        self.assertEqual(
            call("timeOf", *([text] for text in typed)), ["09:30", "09:30", "09:30", "09:30", "00:00", "23:59"]
        )

    def test_what_is_no_time(self):
        self.assertEqual(call("timeOf", *([text] for text in ("", "9", "24:00", "12:60", "9:3", "noon"))), [""] * 6)

    def test_without_a_time_all_of_the_day_is_included(self):
        self.assertEqual(call("startOf", ["2024-02-01", ""], ["2024-02-01", "09:30"]), [
            "2024-02-01T00:00", "2024-02-01T09:30",
        ])
        self.assertEqual(call("endOf", ["2024-02-01", ""], ["2024-02-01", "09:30"]), [
            "2024-02-01T23:59", "2024-02-01T09:30",
        ])

    def test_without_a_day_there_is_no_limit(self):
        self.assertEqual(call("startOf", ["", "09:30"]) + call("endOf", ["", ""]), ["", ""])

    def test_a_period_that_ends_before_it_begins(self):
        early, late = "2024-02-01T09:30", "2024-02-01T09:31"

        self.assertEqual(
            call("isBackwards", [late, early], [early, late], [early, early], ["", early], [late, ""]),
            [True, False, False, False, False],
        )


if __name__ == "__main__":
    unittest.main()
