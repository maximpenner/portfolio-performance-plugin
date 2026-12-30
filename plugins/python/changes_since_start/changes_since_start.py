#!/usr/bin/env python3
"""Plugin "changes_since_start" for Portfolio Performance.

Compares the transactions of the file with those it had when it was opened:
which are new, which were deleted, and what was changed in the others.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
                parsing/         the file as it was when it was opened, as the same objects
2. calculating  calculating/     what differs between the two
3. rendering    rendering/       the differences as an HTML page, built with shared "render"

"parse" and "render" are in plugins/shared/python and used by several plugins.
"""

import sys
from pathlib import Path

# plugins/python/<plugin>/<plugin>.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from parse import read_document  # noqa: E402

from calculating import compare  # noqa: E402
from parsing import parse_opening  # noqa: E402
from rendering import render_page  # noqa: E402


def main() -> None:
    document = read_document(sys.stdin)
    opening = parse_opening(document)
    changes = compare(opening.transactions, document.transactions) if opening else None
    sys.stdout.write(render_page(changes, opening, document.gui))


if __name__ == "__main__":
    main()
