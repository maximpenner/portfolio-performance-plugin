"""Shared by the tests: the import paths and the sample document."""

import sys
from pathlib import Path

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, the library shared by all plugins, and what their tests share
for folder in (PLUGIN, SHARED / "python", SHARED / "testing"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from parse import Document, read_document  # noqa: E402


def load_document() -> Document:
    """9 transactions from 2023-01-02 to 2024-08-01, with one security and two cash accounts."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)
