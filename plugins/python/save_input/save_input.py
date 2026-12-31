#!/usr/bin/env python3
"""Saves all of the input, the data Portfolio Performance hands to the plugins, as a file, if the user allows it.

It saves nothing by default. Only the user can allow it, by hand, in the file
"plugin.json" of this plugin:

    "specific_settings": {
      "save_to_file": true
    }

Without it, the page says that nothing was saved and how to switch it on.

This plugin asks for every section, other plugins get only those they ask for.

With the file, a plugin can be run and debugged without Portfolio Performance:

    cd local/save_input/output
    python3 -B ../../../plugins/python/taxes_germany/taxes_germany.py < input.json > page.html

The file is in the folder this plugin has in "local", and it is replaced each time
the page of the plugin is opened while saving is allowed. It contains everything that is in the file
open in Portfolio Performance, so it is not part of the repository: Git ignores
the folder "local".

The file is written with line breaks and indentation, so that it can be read.
Every value stays exactly as Portfolio Performance wrote it.
"""

import json
import os
import re
import sys
from pathlib import Path

# plugins/python/save_input/save_input.py -> plugins/shared/python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "python"))

from render import element, key_values, markup, notice, page, paragraph  # noqa: E402

# plugins/python/save_input/save_input.py -> the folder of the repository
ROOT = Path(__file__).resolve().parents[3]

# the folder for what this plugin writes: Portfolio Performance saves the files that are in it after the run
OUTPUT = Path("local", "save_input", "output")
TARGET = OUTPUT / "input.json"

# where the user allows this plugin to save
SETTINGS = Path(__file__).resolve().with_name("plugin.json")
SETTING = "save_to_file"

EXAMPLE = "python3 -B plugins/python/taxes_germany/taxes_germany.py < %s > %s"

INDENT = "  "

# a text in quotes, a bracket or separator, or any other value: a number, true, false, null
_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[{}\[\],:]|[^\s{}\[\],:"]+')
_CLOSING = {"{": "}", "[": "]"}


def may_save() -> bool:
    """Whether the user has allowed it. Anything but a plain true means no, also settings that cannot be read."""
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))["specific_settings"][SETTING] is True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def indented(text: str) -> str:
    """The same JSON with one value per line.

    The values are not read and written again, only set apart: a number keeps
    every digit it has. A list of plain values, such as a price with its date,
    stays on one line.
    """
    tokens = _TOKEN.findall(text)
    parts = []
    depth = 0
    position = 0

    while position < len(tokens):
        token = tokens[position]

        if token == "[":
            end = _end_of_plain_list(tokens, position)
            if end:
                values = [value for value in tokens[position + 1 : end] if value != ","]
                parts.append("[" + ", ".join(values) + "]")
                position = end + 1
                continue

        if token in _CLOSING:
            if tokens[position + 1 : position + 2] == [_CLOSING[token]]:
                parts.append(token + _CLOSING[token])
                position += 2
                continue
            depth += 1
            parts.append(token + "\n" + INDENT * depth)
        elif token in ("}", "]"):
            depth -= 1
            parts.append("\n" + INDENT * depth + token)
        elif token == ",":
            parts.append(",\n" + INDENT * depth)
        elif token == ":":
            parts.append(": ")
        else:
            parts.append(token)

        position += 1

    return "".join(parts) + "\n"


def _end_of_plain_list(tokens, start: int) -> int:
    """Where the list that starts here ends; 0 if it contains objects or lists."""
    for position in range(start + 1, len(tokens)):
        if tokens[position] == "]":
            return position
        if tokens[position] in _CLOSING:
            return 0
    return 0


def save(content: bytes) -> None:
    """Writes the file completely or not at all."""
    target = ROOT / TARGET
    target.parent.mkdir(parents=True, exist_ok=True)
    unfinished = target.with_name(target.name + ".tmp")
    unfinished.write_bytes(content)
    os.replace(unfinished, target)


def not_saved_page() -> str:
    return markup(
        notice("Nothing was saved."),
        paragraph("This plugin only saves something if you allow it. To do so, change this setting by hand:"),
        key_values([("File", "plugins/python/save_input/plugin.json"), ("Setting", '"%s": true' % SETTING)]),
        paragraph(
            "Then open this page again. From then on, all data of the open file is saved each time you open this page. "
            "To stop this, set the setting back to false.",
            muted=True,
        ),
    )


def saved_page(size: int) -> str:
    return markup(
        notice("The input was saved."),
        key_values([("File", TARGET.as_posix()), ("Size", "%s bytes" % format(size, ","))]),
        paragraph(
            "The file is in the folder of the repository. It contains all data of the file that is open in "
            "Portfolio Performance.",
            muted=True,
        ),
        paragraph(
            "Each time you open this page, the file is replaced. To stop this, set \"%s\" to false in plugin.json."
            % SETTING,
            muted=True,
        ),
        paragraph("To run a plugin with this file, use this command in the folder of the repository:"),
        paragraph(element("code", EXAMPLE % (TARGET.as_posix(), (OUTPUT / "page.html").as_posix()))),
    )


def main() -> None:
    if may_save():
        content = indented(sys.stdin.buffer.read().decode("utf-8")).encode("utf-8")
        save(content)
        body = saved_page(len(content))
    else:
        body = not_saved_page()

    sys.stdout.write(page("Save input", body))


if __name__ == "__main__":
    main()
