#!/usr/bin/env python3
"""Plugin "private_property" for Portfolio Performance.

How expensive a property to live in should be at most, if it is to be free of
debt after some years: three rules of thumb each give a highest price, and the
lowest of them counts.

Nothing of the file open in Portfolio Performance is used but its currency:
the figures are entered in the page. The language of the user interface and
its format of numbers are read from the input as well.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the household the page starts with
3. rendering    rendering/       the fields, and the places for the results

"parse" and "render" are in plugins/shared/python and used by several plugins.

Every result depends on what is entered in the page. The calculation is
therefore done in the page, with the same split: calculating/budget.js and
rendering/cells.js.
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
    sys.stdout.write(render_page(EXAMPLE, document.gui, document.file.base_currency))


if __name__ == "__main__":
    main()
