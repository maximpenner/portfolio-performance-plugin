"""Shared by the tests: the import paths and the settings of a user interface."""

import sys
from pathlib import Path

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, and the library shared by all plugins
for folder in (PLUGIN, SHARED / "python"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from parse import read_document  # noqa: E402

SAMPLE = SHARED.parents[1] / "docs" / "api" / "input.example.json"


def sample_gui():
    with SAMPLE.open(encoding="utf-8") as stream:
        return read_document(stream).gui
