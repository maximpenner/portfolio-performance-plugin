"""Finds the files of the graphical elements in ``plugins/shared/web``."""

import json
from pathlib import Path
from typing import List, NamedTuple, Sequence, Tuple

# .../plugins/shared/python/render/assets.py -> .../plugins/shared/web
WEB = Path(__file__).resolve().parents[2] / "web"

# which files every page needs, and which only pages with a certain element;
# kept in the web folder because it is the same for every language
MANIFEST = "assets.json"


class Assets(NamedTuple):
    styles: Tuple[str, ...]
    scripts: Tuple[str, ...]


def assets_for(body: str, scripts: Sequence[str] = ()) -> Assets:
    """The files a page needs, in loading order.

    :param body: the files of an element are added if its tag is in it
    :param scripts: the scripts of the plugin itself; the files of a library are added if
        one of them contains a text the list names for it ("mentionedAs")
    """
    manifest = json.loads(read(MANIFEST))

    needed_styles: List[str] = []
    needed_scripts: List[str] = []

    def add(files: dict) -> None:
        needed_styles.extend(files["styles"])
        needed_scripts.extend(files["scripts"])

    add(manifest["always"])
    for tag, files in manifest["elements"].items():
        is_called = any(text in script for text in files.get("mentionedAs", ()) for script in scripts)
        if "<" + tag in body or is_called:
            add(files)

    return Assets(tuple(needed_styles), tuple(needed_scripts))


def read(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")
