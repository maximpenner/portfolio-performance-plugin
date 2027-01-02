#!/usr/bin/env python3
"""Plugin "timeline" for Portfolio Performance.

Every transaction of the file, on a timeline with one row per type and in a
table.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the transactions in order, with their fees and taxes
3. rendering    rendering/       the two tabs as an HTML page, built with shared "render"

"parse", "calculate" and "render" are in plugins/shared/python and used by
several plugins.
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
