#!/usr/bin/env python3
"""Writes the test files of this folder and what must come out of them.

    python3 testfiles_pp/make_testfiles.py            write the files
    python3 testfiles_pp/make_testfiles.py --check    only say whether the files are up to date

Each test file is told once, as a story in scenarios/: the securities, the
accounts, what was booked, and the tranches that must be left; for loss_pots
and sales also what is entered in the plugin, and the losses of each year; for sales the
tax on them as well. From a story come two files:

    <name>.xml             the file for Portfolio Performance
    expected/<name>.json   the bookings, the tranches, the losses and the taxes, for verify.py

Running the script again writes the same files, character for character.
"""

import json
import sys
from pathlib import Path
from typing import Dict

# no __pycache__ folders between the files of the repository
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from scenarios import all_stories  # noqa: E402
from writer import to_expectation, to_xml  # noqa: E402


def files() -> Dict[Path, str]:
    """Every file with its content."""
    result: Dict[Path, str] = {}
    for story in all_stories():
        result[HERE / story.file_name] = to_xml(story)
        expectation = json.dumps(to_expectation(story), indent=2, ensure_ascii=False) + "\n"
        result[HERE / "expected" / (Path(story.file_name).stem + ".json")] = expectation
    return result


def outdated() -> Dict[Path, str]:
    """The files that are missing or differ from what the stories say."""
    return {
        path: content
        for path, content in files().items()
        if not path.is_file() or path.read_text(encoding="utf-8") != content
    }


def main() -> int:
    check_only = sys.argv[1:] == ["--check"]
    if sys.argv[1:] and not check_only:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    changed = outdated()

    if check_only:
        for path in changed:
            print("not up to date: %s" % path.relative_to(HERE))
        return 1 if changed else 0

    for path, content in changed.items():
        path.parent.mkdir(exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print("wrote %s" % path.relative_to(HERE))
    print("%d of %d files written, the others were up to date" % (len(changed), len(files())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
