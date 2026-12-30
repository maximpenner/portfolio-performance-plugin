"""Shared by the tests: the import paths and the sample document."""

import json
import sys
from pathlib import Path

# plugins/shared/python/tests/support.py -> plugins/shared
SHARED = Path(__file__).resolve().parents[2]

# the library, and what the tests of several plugins share
for folder in (SHARED / "python", SHARED / "testing"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from parse import Document, read_document  # noqa: E402

SAMPLE = SHARED.parents[1] / "docs" / "api" / "input.example.json"


def load_document() -> Document:
    """9 transactions in 2023 and 2024, which Portfolio Performance stores as 12 records."""
    with open(SAMPLE, encoding="utf-8") as stream:
        return read_document(stream)


def load_raw() -> dict:
    """The sample document as plain JSON, to change it before parsing."""
    with open(SAMPLE, encoding="utf-8") as stream:
        return json.load(stream)
