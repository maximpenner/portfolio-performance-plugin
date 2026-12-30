#!/usr/bin/env python3
"""Plugin "box_spread" for Portfolio Performance.

The conditions of a loan taken by selling a box spread: the seller receives
the price of the box now and pays back the difference of its two strikes at
expiry. The page says what is received, what is paid back and which interest
rate per year that is.

Nothing of the file open in Portfolio Performance is used: the conditions are
entered in the page. Only the language of the user interface and its format
of numbers are read from the input.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the conditions the page starts with
3. rendering    rendering/       the fields, and the places for the results

"parse" and "render" are in plugins/shared/python and used by several plugins.

Every result depends on what is entered in the page. The calculation is
therefore done in the page, with the same split: calculating/loan.js and
rendering/loan_cells.js.
"""

import sys
from pathlib import Path

# plugins/python/<plugin>/<plugin>.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from parse import read_document  # noqa: E402

from calculating import EXAMPLE  # noqa: E402
from rendering import render_page  # noqa: E402


def main() -> None:
    document = read_document(sys.stdin)
    sys.stdout.write(render_page(EXAMPLE, document.gui))


if __name__ == "__main__":
    main()
