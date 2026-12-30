#!/usr/bin/env python3
"""Shows all of the input, the data Portfolio Performance hands to the plugins.

This plugin asks for every section, other plugins get only those they ask for.

Use it to look up field names while writing a plugin: every top-level section
is listed with its size, and can be opened to see its content. Long lists are
cut to the first entries; the number of entries left out is stated.

The page is built with the shared "render". The input is not parsed with the
shared "parse": it is shown as it arrives, also where that knows no field.
"""

import json
import sys
from pathlib import Path

# plugins/python/<plugin>/<plugin>.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from render import Column, chip, code, heading, markup, page, paragraph, section, table  # noqa: E402

MAX_ITEMS = 3
MAX_TEXT = 200

COLUMNS = (
    Column("Section"),
    Column("Type"),
    Column("Entries", numeric=True),
    Column("Bytes", numeric=True),
    Column("Built in", numeric=True),
)


def main():
    raw = sys.stdin.read()
    sys.stdout.write(render_page(raw))


def render_page(raw):
    data = json.loads(raw)
    timings = data.get("timingsMillis", {})

    return page(
        "Show Input",
        markup(
            paragraph("%s bytes of JSON in total." % format(len(raw.encode("utf-8")), ",")),
            table(COLUMNS, [row(key, value, timings) for key, value in data.items()]),
            heading("Content", 2),
            *(content(key, value) for key, value in data.items()),
        ),
    )


def row(key, value, timings):
    # without spaces, as Portfolio Performance writes it
    size = len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    millis = "%s ms" % timings[key] if key in timings else ""
    return [key, kind(value), entries(value), format(size, ","), millis]


def content(key, value):
    """A section of the input, closed at first."""
    count = entries(value)
    summary = markup(key, " ", chip(count)) if count else key
    return section(summary, code(json.dumps(shorten(value), indent=2, ensure_ascii=False)))


def shorten(value):
    """Cuts long lists and long strings so the page stays readable."""
    if isinstance(value, dict):
        return {key: shorten(item) for key, item in value.items()}
    if isinstance(value, list):
        short = [shorten(item) for item in value[:MAX_ITEMS]]
        if len(value) > MAX_ITEMS:
            short.append("... %d more entries" % (len(value) - MAX_ITEMS))
        return short
    if isinstance(value, str) and len(value) > MAX_TEXT:
        return value[:MAX_TEXT] + "... (%d characters)" % len(value)
    return value


def kind(value):
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "list"
    return type(value).__name__


def entries(value):
    return format(len(value), ",") if isinstance(value, (dict, list)) else ""


if __name__ == "__main__":
    main()
