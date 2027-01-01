"""Shared by the tests: the import paths, the sample document, and the page as the tests look at it."""

import json
import re
import sys
from dataclasses import replace
from pathlib import Path

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, the library shared by all plugins, and what their tests share
for folder in (PLUGIN, SHARED / "python", SHARED / "testing"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from parse import Document, Format, read_document  # noqa: E402

from calculating import EXAMPLE  # noqa: E402
from rendering import render_page  # noqa: E402
from rendering.cells import DATA_ID  # noqa: E402
from rendering.entries import SECTIONS  # noqa: E402

GERMAN = Format(decimal_separator=",", grouping_separator=".", date_pattern="dd.MM.yyyy")

_DATA = '<script type="application/json" id="%s">' % DATA_ID


def load_document() -> Document:
    """Only its language, its format of numbers, its day and its currency matter to this plugin."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def render(example=EXAMPLE, number_format=None, currency: str = "EUR") -> str:
    gui = load_document().gui
    return render_page(example, gui if number_format is None else replace(gui, format=number_format), currency)


def content_of(html: str) -> str:
    """Only the content: the scripts after it mention the elements in their comments."""
    return html[html.index("<body>") : html.index(_DATA)]


def data_of(html: str) -> dict:
    """What the page hands to its script."""
    return json.loads(re.search(re.escape(_DATA) + "(.*?)</script>", html, re.DOTALL).group(1))


def entries_of(example=EXAMPLE, **changes) -> dict:
    """What the script of the page hands to the calculation, by the names the fields have in the page."""
    entries = {}
    for _, entries_of_section in SECTIONS:
        for entry in entries_of_section:
            value = getattr(example, entry.of)
            entries[entry.name] = value if isinstance(value, str) else float(value)

    unknown = set(changes) - set(entries)
    assert not unknown, unknown
    entries.update(changes)
    return entries


def made_of(html: str) -> dict:
    """The parts of the page that its script looks for, for ``page.js``."""
    content = content_of(html)
    selects = re.findall(r'<select [^>]*data-property-choice="([^"]*)">(.*?)</select>', content)

    inputs = re.findall(r'<input type="text" value="([^"]*)"[^>]* data-property-figure="([^"]*)">', content)
    cells = re.findall(r'<span data-property-row="([^"]*)" data-property="([^"]*)">', content)

    return {
        "figures": [[name, value] for value, name in inputs],
        "choices": [
            [
                name,
                re.search(r'<option value="([^"]*)" selected>', options).group(1),
                re.findall(r'<option value="([^"]*)"', options),
            ]
            for name, options in selects
        ],
        "cells": [list(cell) for cell in cells],
        "charts": [
            [name, made]
            for name, made in re.findall(
                r'data-property-chart="([^"]*)"><pp-chart><script type="application/json">(.*?)</script>', content
            )
        ],
        "tables": [
            [name, re.findall(r"<th(?: class=\"([^\"]*)\")?>", head)]
            for name, head in re.findall(r'data-property-table="([^"]*)"><table[^>]*><thead>(.*?)</thead>', content)
        ],
        "notices": re.findall(r'data-property-notice="([^"]*)" hidden>', content),
    }
