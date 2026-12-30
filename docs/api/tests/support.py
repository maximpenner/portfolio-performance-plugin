"""Shared by the tests: the files of the interface, and what the code of the overlay says."""

import json
import re
from pathlib import Path
from typing import Dict, Set

# docs/api/tests/support.py -> api
API = Path(__file__).resolve().parents[1]
ROOT = API.parents[1]

# the part of Portfolio Performance that talks to the plugins
OVERLAY = ROOT.joinpath(
    "overlay", "name.abuchen.portfolio.ui", "src", "name", "abuchen", "portfolio", "ui", "plugins"
)


def read_json(name: str) -> Dict:
    """A file of docs/api/."""
    return json.loads(read(API / name))


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section(document: str, heading: str) -> str:
    """The text of a document from one heading to the next."""
    pattern = r"^#+ %s$(.*?)(?=^#|\Z)" % re.escape(heading)
    return re.search(pattern, read(API / document), re.MULTILINE | re.DOTALL).group(1)


def first_column(document: str, heading: str) -> Set[str]:
    """What the first column of the first table below a heading names, written as code: `name`."""
    table = re.search(r"(?:^\|.*\n)+", section(document, heading), re.MULTILINE).group(0)
    return {name for row in table.splitlines() for name in re.findall(r"`([^`]+)`", row.split("|")[1])}
