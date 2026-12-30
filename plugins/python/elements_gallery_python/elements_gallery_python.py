#!/usr/bin/env python3
"""Plugin "elements_gallery_python" for Portfolio Performance.

Shows every graphical element of plugins/shared/web once, one tab per element,
each with the HTML that makes it. Use it to see what is available and how the
elements look in the current theme of Portfolio Performance.

The data shown is made up. Only the language of the user interface and its
format of numbers and dates are read from the input, so the plugin has no
calculating stage: parsing is the shared "parse", rendering is rendering/.
"""

import sys
from pathlib import Path

# plugins/python/<plugin>/<plugin>.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from parse import read_document  # noqa: E402

from rendering import render_page  # noqa: E402


def main() -> None:
    document = read_document(sys.stdin)
    sys.stdout.write(render_page(document.gui))


if __name__ == "__main__":
    main()
