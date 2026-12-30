#!/usr/bin/env python3
"""Plugin "progression" for Portfolio Performance.

The net worth on each day of a period, with its highest and its lowest point,
the largest drawdown, the longest time until a top was reached again, and the
exponential curve that comes closest to it.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the net worth, day by day, with shared "calculate"
3. rendering    rendering/       the figures as an HTML page, built with shared "render"

"parse", "calculate" and "render" are in plugins/shared/python and used by
several plugins.

The period is entered in the page. What is found in it is therefore calculated
there, with the same split: calculating/extremes.js and exponential.js, and
rendering/page.js.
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
