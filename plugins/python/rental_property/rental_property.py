#!/usr/bin/env python3
"""Plugin "rental_property" for Portfolio Performance.

A property that is bought with a loan, rented out and sold at the end of the
fixed interest period: the loan, the rent, the taxes and the cash flow of
each year, the gain and the return on the equity.

Nothing of the file open in Portfolio Performance is used but its currency:
the figures are entered in the page. The language of the user interface, its
format of numbers and the running year are read from the input as well.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the purchase the page starts with
3. rendering    rendering/       the fields, and the places for the results

"parse" and "render" are in plugins/shared/python and used by several plugins.

Every result depends on what is entered in the page. The calculation is
therefore done in the page, with the same split: calculating/plan.js and
rendering/cells.js.
"""

import sys
from pathlib import Path

# plugins/python/<plugin>/<plugin>.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from parse import read_document  # noqa: E402

from calculating import example_for  # noqa: E402
from rendering import render_page  # noqa: E402


def main() -> None:
    document = read_document(sys.stdin)
    sys.stdout.write(render_page(example_for(document.gui.today), document.gui, document.file.base_currency))


if __name__ == "__main__":
    main()
