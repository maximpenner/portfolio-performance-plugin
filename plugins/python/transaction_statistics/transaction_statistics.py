#!/usr/bin/env python3
"""Plugin "transaction_statistics" for Portfolio Performance.

When and how much money came in and went out: of one kind of transaction at a
time, such as withdrawals, over time, by size, by rhythm and as a calendar.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     what each transaction moved, in the currency of the file
3. rendering    rendering/       the figures as an HTML page, built with shared "render"

"parse", "calculate" and "render" are in plugins/shared/python and used by
several plugins.

The period, the kind and the account are chosen in the page. What follows from
them is therefore calculated there, with the same split:
calculating/statistics.js and rendering/page.js.
"""

import sys
from pathlib import Path

# plugins/python/<plugin>/<plugin>.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from parse import read_document  # noqa: E402

from calculating import calculate  # noqa: E402
from rendering import render_page  # noqa: E402


def main() -> None:
    document = read_document(sys.stdin)
    results = calculate(document)
    sys.stdout.write(render_page(results, document.gui))


if __name__ == "__main__":
    main()
