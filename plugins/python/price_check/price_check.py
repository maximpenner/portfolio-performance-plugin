#!/usr/bin/env python3
"""Plugin "price_check" for Portfolio Performance.

Lists for every security of the file how complete its prices are: how many
each year has, the largest gaps between them, how old the last one is, and
where prices are missing while shares were held.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the days with a price, the gaps and what is missing
3. rendering    rendering/       the figures as an HTML page, built with shared "render"

"parse" and "render" are in plugins/shared/python and used by several plugins, and
so is "calculate": the order in which transactions are booked and the shares
they move are the same here as in "sanity_check".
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
    sys.stdout.write(render_page(calculate(document), document.gui))


if __name__ == "__main__":
    main()
