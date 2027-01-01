#!/usr/bin/env python3
"""Plugin "sankey_over_time" for Portfolio Performance.

A Sankey diagram of the securities in each securities account at the end of
every year and today, with what stayed, moved, came and left in between.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the holdings at the end of each year, and the way of the shares between them
3. rendering    rendering/       the figures as an HTML page, built with shared "render"

"parse", "calculate" and "render" are in plugins/shared/python and used by
several plugins.

What the diagram shows is chosen in the page. The blocks and bands are
therefore put together there, with the same split: calculating/diagram.js and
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
