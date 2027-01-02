#!/usr/bin/env python3
"""Plugin "nw_in_fiat_and_assets" for Portfolio Performance.

The net worth on each day from the first to the last transaction, in the currency
of the file and converted into an asset that is chosen in the page.

The work is done in three stages:

1. parsing      shared "parse"   the document from Portfolio Performance as objects
2. calculating  calculating/     the net worth and the price of each asset, day by day
3. rendering    rendering/       the figures as an HTML page, built with shared "render"

"parse", "calculate" and "render" are in plugins/shared/python and used by
several plugins.

Which asset is shown is chosen in the page. The conversion is therefore done
there, with the same split: calculating/conversion.js and rendering/page.js.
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
    sys.stdout.write(render_page(results, document.gui, document.file))


if __name__ == "__main__":
    main()
