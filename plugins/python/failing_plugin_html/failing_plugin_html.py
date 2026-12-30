#!/usr/bin/env python3
"""Plugin that returns invalid HTML on purpose.

Use it to check that Portfolio Performance survives a broken page: the script
ends without an error, but instead of rendering its output, the page of the
plugin must list the problems below with their line and column.
"""

import json
import sys

# two problems: an end tag without a start tag, and an attribute value whose
# quote is never closed, so that the page ends in the middle of a tag
PAGE = """<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>failing_plugin_html</title></head>
<body>
<p>This page is broken on purpose. It was built from %d transactions.</p>
</span>
<a href="https://example.com>a link whose address never ends</a>
</body>
</html>
"""


def main():
    data = json.loads(sys.stdin.read())
    sys.stdout.write(PAGE % len(data.get("transactions", [])))


if __name__ == "__main__":
    main()
