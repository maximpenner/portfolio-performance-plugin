#!/usr/bin/env python3
"""Plugin "taxes_germany" for Portfolio Performance.

The German taxes on securities: the Vorabpauschale of every fund, the tax on
every sale and what was paid for both, the losses each bank sets off against
gains, and which shares to sell with the least tax. The tranches of every securities account,
first in, first out, carry their Vorabpauschale and the tax on it with them.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
                parsing/         what is entered in the page
2. calculating  calculating/     the tranches, the Vorabpauschale, the payments, the losses, the sales
3. rendering    rendering/       the figures as an HTML page, built with shared "render"

"parse", "calculate" and "render" are in plugins/shared/python and used by
several plugins.

What depends on what is entered in the page is calculated there, with the same
split: the scripts are in the same three folders. rendering/page.py lists them.
"""

import sys
from pathlib import Path

# plugins/python/<plugin>/<plugin>.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from parse import read_document  # noqa: E402

from calculating import calculate  # noqa: E402
from parsing import read_arrangements  # noqa: E402
from rendering import render_page  # noqa: E402


def main() -> None:
    document = read_document(sys.stdin)
    results = calculate(document, read_arrangements(document))
    sys.stdout.write(render_page(results, document.gui, document.file))


if __name__ == "__main__":
    main()
