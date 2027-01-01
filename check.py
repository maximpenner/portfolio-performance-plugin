#!/usr/bin/env python3
"""Checks this repository without Portfolio Performance.

    python3 check.py

- the interface in docs/api/: its definitions name what the code of the overlay
  names, and its example and its documents fit them
- plugins/plugins.json, the plugin folders and the table in README.md name
  the same plugins, in the same groups, and every plugin has its settings in
  the file plugin.json of its folder, as docs/api/plugin.schema.json defines them
- VERSION has the version of this repository
- every plugin fits the versions of the input and of the shared files, and
  what plugins/shared/version.json says about them is true
- every file named in plugins/shared/web/assets.json exists
- every link between the documents leads somewhere
- docs/README.md lists every document of docs/, every document in the folder of a
  plugin and every plugin
- every Python plugin turns the example input into a page and passes its
  unit tests, alone in a folder: without the other plugins, and without
  plugins/shared unless its settings say that it uses it
- the unit tests of the shared code and of the test files pass; tests that need
  a program this computer does not have are skipped, and their number is shown
- the test files in testfiles_pp/ are what their stories say

Not checked: the folder local/, which is not part of the repository. Not
checked either, because they need Portfolio Performance: the Java code in
overlay/, the JavaScript plugins, and the plugins with the test files. See
docs/patching-and-building.md and docs/testfiles.md.

The exit code is 0 if everything is in order, otherwise 1.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent
PLUGINS = ROOT / "plugins"
API = ROOT / "docs" / "api"
SAMPLE = API / "input.example.json"

sys.dont_write_bytecode = True
sys.path.insert(0, str(API / "tests"))

from json_schema import problems_of  # noqa: E402

# folder in plugins/ -> the file ending of its entry scripts
LANGUAGE_FOLDERS = {"python": ".py", "javascript": ".js"}

# folder in plugins/ -> how the README calls the language; Portfolio Performance takes it from the file ending
LANGUAGE_NAMES = {"python": "Python", "javascript": "JavaScript"}

# plugins that exist to show how Portfolio Performance handles a failed run -> what their error says
EXPECTED_TO_FAIL = {"failing_plugin_script": "This plugin fails on purpose"}

# what Git ignores in the folder of a plugin: data of a person that older builds kept there, not part of the plugin
LEFT_BY_A_RUN = ("plugin_state.json*", "input.json*", "__pycache__")

# what belongs to this copy of the repository alone, made on first use; Git ignores it
LOCAL = ROOT / "local"

# how the name of a folder starts in which a plugin runs alone; the same in LocalFolder.java
TEST_FOLDER = "check-"

TIMEOUT_SECONDS = 60

# what could not be checked on this computer, said below the check it belongs to
left_out: List[str] = []

# the settings of a plugin, a file in its folder, and what must be in it
SETTINGS_FILE = "plugin.json"
SETTINGS_SCHEMA = API / "plugin.schema.json"
INPUT_SCHEMA = API / "input.schema.json"
COMMON = "common_settings"

# the version of this repository, which apply.sh hands to Portfolio Performance
VERSION_FILE = ROOT / "VERSION"

# the version of the shared files: the first number goes up when something a plugin may use is changed or removed,
# the second when something is added, the third when an error is corrected
SHARED_VERSION_FILE = PLUGINS / "shared" / "version.json"

# the form of both
VERSION = re.compile(r"(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})")

Problems = List[str]


def listed_groups() -> List[Dict]:
    return json.loads((PLUGINS / "plugins.json").read_text(encoding="utf-8"))["groups"]


def folders_of(group: Dict) -> List[str]:
    """The folders of the plugins of a group, as the list names them. A group that is not as it must be has none."""
    folders = group.get("plugins") if isinstance(group, dict) else None
    return [folder for folder in folders if isinstance(folder, str)] if isinstance(folders, list) else []


def listed_folders() -> List[str]:
    """The folders of the plugins of all groups, in the order of the list."""
    return [folder for group in listed_groups() for folder in folders_of(group)]


def name_of(folder: str) -> str:
    """The name of a plugin is the name of its folder."""
    return Path(folder).name


def settings_of(folder: str) -> Dict:
    """The common settings of a plugin; empty if there are none. check_plugin_list() reports what is wrong."""
    try:
        settings = json.loads((PLUGINS / folder / SETTINGS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    common = settings.get(COMMON) if isinstance(settings, dict) else None
    return common if isinstance(common, dict) else {}


def settings_schema() -> Dict:
    return json.loads(SETTINGS_SCHEMA.read_text(encoding="utf-8"))


def relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


# ------------------------------------------------------------------ checks


def check_api() -> Problems:
    """The definitions, the example and the documents of the interface, against each other and against the code."""
    return run_tests(API / "tests", relative(API))


def check_plugin_list() -> Problems:
    """plugins.json against the folders: one folder per plugin, with its settings and a script of the same name."""
    problems = check_groups()
    folders = listed_folders()

    # Portfolio Performance tells plugins apart by their name, on some systems without regard to case
    names = [name_of(folder).lower() for folder in folders]
    for name in sorted({name for name in names if names.count(name) > 1}):
        problems.append("plugins.json has more than one plugin named %r" % name)

    for folder in folders:
        parts = folder.split("/")
        if len(parts) != 2 or parts[0] not in LANGUAGE_FOLDERS:
            problems.append("plugins.json names the folder %r, expected <language>/<name>" % folder)
        elif not (PLUGINS / folder).is_dir():
            problems.append("the folder %s of plugins.json does not exist" % folder)
        else:
            problems.extend(check_settings(folder))

    for language in LANGUAGE_FOLDERS:
        for path in sorted(path for path in (PLUGINS / language).iterdir() if path.is_dir()):
            if "%s/%s" % (language, path.name) not in folders:
                problems.append("the folder %s is not listed in plugins.json" % relative(path))

    return problems


def check_groups() -> Problems:
    """Each group has a name of its own, a description and a list of plugins that is not empty."""
    problems = []
    names = []

    for number, group in enumerate(listed_groups(), start=1):
        name = group.get("display_name") if isinstance(group, dict) else None
        if not isinstance(name, str) or not name.strip():
            problems.append('group %d of plugins.json has no "display_name"' % number)
            continue

        names.append(name)
        description = group.get("description")
        if not isinstance(description, str) or not description.strip():
            problems.append('the group %r of plugins.json has no "description"' % name)

        if not isinstance(group.get("plugins"), list):
            problems.append('the group %r of plugins.json has no list "plugins"' % name)
        elif not group["plugins"]:
            problems.append("the group %r of plugins.json has no plugins" % name)
        elif len(folders_of(group)) != len(group["plugins"]):
            problems.append("the group %r of plugins.json must name each plugin by its folder, as a text" % name)

    for name in sorted({name for name in names if names.count(name) > 1}):
        problems.append("plugins.json has more than one group %r" % name)

    return problems


def check_settings(folder: str) -> Problems:
    """The file with the settings of a plugin.

    Portfolio Performance has a default for most of the common settings. The
    plugins of this repository have every one of them, in one order.
    """
    file = PLUGINS / folder / SETTINGS_FILE
    try:
        settings = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return ["%s cannot be read: %s" % (relative(file), error)]

    schema = settings_schema()
    problems = problems_of(settings, schema)
    if problems:
        return ["%s: %s" % (relative(file), problem) for problem in problems]

    if (file.parent / settings.get("$schema", "")).resolve() != SETTINGS_SCHEMA:
        problems.append('"$schema" must lead to %s' % relative(SETTINGS_SCHEMA))

    plugin = settings[COMMON]
    fields = list(schema["properties"][COMMON]["properties"])
    if list(plugin) != fields:
        problems.append("the common settings must be these, in this order: %s" % ", ".join(fields))

    problems.extend(check_input_version(plugin))
    problems.extend(check_needed_version(plugin))

    script = name_of(folder) + LANGUAGE_FOLDERS[folder.split("/")[0]]
    if plugin["script"] != script:
        problems.append("the script is %r, expected %s" % (plugin["script"], script))
    elif not (PLUGINS / folder / script).is_file():
        problems.append("the script %s does not exist" % script)

    return ["%s: %s" % (relative(file), problem) for problem in problems]


def check_input_version(plugin: Dict) -> Problems:
    """The version of the input a plugin was written for, against the one of its definition."""
    needed, version = plugin["input_version"], input_version()
    if fits(version_of(version), version_of(needed)):
        return []
    return ["it needs version %s of the input, which has version %s" % (needed, version)]


def input_version() -> str:
    return json.loads(INPUT_SCHEMA.read_text(encoding="utf-8"))["properties"]["apiVersion"]["const"]


def fits(version: Tuple[int, ...], needed: Tuple[int, ...]) -> bool:
    """Whether what was written for one version works with another, as in VersionNumber.java."""
    return version[0] == needed[0] and version >= needed


def check_needed_version(plugin: Dict) -> Problems:
    """The version of the shared files a plugin was written for, against the one they have."""
    needed = plugin.get("shared_version")
    if plugin.get("uses_shared") is not True:
        return [] if needed is None else ['"shared_version" must be null for a self-contained plugin']

    needed_parts, parts = version_of(needed), shared_version()
    if needed_parts is None:
        return ['"shared_version" must be a version like "0.1.0"']
    # what is wrong with the version of the shared files is reported once, not for each plugin
    if parts is None or fits(parts, needed_parts):
        return []
    return ['it needs version %s of plugins/shared, which has version %s' % (needed, shared_facts()["version"])]


def version_of(text: object) -> Optional[Tuple[int, ...]]:
    """The three numbers of a version; None if the text is no version."""
    match = VERSION.fullmatch(text) if isinstance(text, str) else None
    return tuple(int(number) for number in match.groups()) if match else None


def check_version() -> Problems:
    text = VERSION_FILE.read_text(encoding="utf-8") if VERSION_FILE.is_file() else ""
    return [] if version_of(text.strip()) else ['%s must have a version like "0.1.0"' % relative(VERSION_FILE)]


def shared_facts() -> Dict:
    """What the shared files say about themselves; empty if that cannot be read."""
    try:
        content = json.loads(SHARED_VERSION_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return content if isinstance(content, dict) else {}


def shared_version() -> Optional[Tuple[int, ...]]:
    return version_of(shared_facts().get("version"))


def check_shared_version() -> Problems:
    """What version.json says about the shared files, against these files."""
    facts = shared_facts()
    problems = []

    if version_of(facts.get("version")) is None:
        problems.append('"version" must be a version like "0.1.0"')

    if not isinstance(facts.get("description"), str) or not facts["description"].strip():
        problems.append('"description" is missing')

    source = (PLUGINS / "shared" / "python" / "parse" / "document.py").read_text(encoding="utf-8")
    supported = re.search(r'^SUPPORTED_API_VERSION = "(.+)"$', source, re.MULTILINE)
    if supported is None or facts.get("input_version") != supported[1]:
        problems.append('"input_version" is not the SUPPORTED_API_VERSION of parse/document.py')
    elif supported[1] != input_version():
        problems.append('"input_version" is not the version of the input, %s' % input_version())

    vendor = PLUGINS / "shared" / "web" / "vendor"
    libraries = {folder.name: library_version(folder) for folder in vendor.iterdir() if folder.is_dir()}
    if facts.get("libraries") != libraries:
        problems.append('"libraries" must be %s' % json.dumps(libraries, sort_keys=True))

    history = facts.get("history")
    entries = [entry for entry in history if isinstance(entry, dict)] if isinstance(history, list) else []
    if not entries or entries[0].get("version") != facts.get("version"):
        problems.append('the first entry of "history" must be the one of this version')
    for entry in entries:
        is_dated = re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(entry.get("date")))
        if not is_dated or not isinstance(entry.get("changes"), list) or not entry["changes"]:
            problems.append('"history": version %s needs a "date" and "changes"' % entry.get("version"))

    return ["%s: %s" % (relative(SHARED_VERSION_FILE), problem) for problem in problems]


def library_version(folder: Path) -> Optional[str]:
    """The version a library names in the comment its script starts with."""
    for script in sorted(folder.glob("*.js")):
        with script.open(encoding="utf-8") as stream:
            found = re.search(r"\bv?(\d+\.\d+\.\d+)\b", stream.read(400))
        if found:
            return found[1]
    return None


def check_readme_table() -> Problems:
    """The table "Existing Plugins" of the README against plugins.json: the same groups, in the same order."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = re.search(r"^## Existing Plugins$(.*?)^## ", readme, re.MULTILINE | re.DOTALL)
    if not section:
        return ['README.md has no section "Existing Plugins"']

    in_readme = re.findall(r"^\| ([^|`]+?) \| `([^`]+)` \| ([^|]+?) \|", section.group(1), re.MULTILINE)
    in_list = [
        (group.get("display_name"), name_of(folder), LANGUAGE_NAMES.get(folder.split("/")[0]))
        for group in listed_groups()
        for folder in folders_of(group)
    ]

    if in_readme == in_list:
        return []

    problems = ["the table of plugins in README.md differs from plugins.json:"]
    problems.append("  README.md:    %s" % ", ".join("%s: %s (%s)" % row for row in in_readme))
    problems.append("  plugins.json: %s" % ", ".join("%s: %s (%s)" % row for row in in_list))
    return problems


def check_assets() -> Problems:
    """Every file of a graphical element that assets.json names."""
    web = PLUGINS / "shared" / "web"
    manifest = json.loads((web / "assets.json").read_text(encoding="utf-8"))

    problems = []
    for group in [manifest["always"]] + list(manifest["elements"].values()):
        for name in group["styles"] + group["scripts"]:
            if not (web / name).is_file():
                problems.append("assets.json names %s, which does not exist" % name)

    return problems


def check_links() -> Problems:
    """Links from one document of the repository to a file or a heading of another."""
    problems = []
    documents = [
        path
        for path in ROOT.rglob("*.md")
        if "vendor" not in path.parts and LOCAL not in path.parents
    ]

    for document in sorted(documents):
        text = document.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:", target):
                continue

            path, _, anchor = target.partition("#")
            file = (document.parent / path).resolve() if path else document

            if not file.exists():
                problems.append("%s links to %s, which does not exist" % (relative(document), target))
            elif anchor and file.suffix == ".md" and anchor not in anchors_of(file):
                problems.append("%s links to %s, a heading that does not exist" % (relative(document), target))

    return problems


def check_document_list() -> Problems:
    """docs/README.md, the list of the documents: those of docs/, every plugin and its documents."""
    index = ROOT / "docs" / "README.md"
    if not index.is_file():
        return ["%s does not exist" % relative(index)]

    text = index.read_text(encoding="utf-8")
    linked = {(index.parent / target).resolve() for target in re.findall(r"\]\(([^)#\s:]+\.md)", text)}
    named = re.findall(r"^\| [^|]+ \| `([^`]+)` \|", text, re.MULTILINE)
    listed = [name_of(folder) for folder in listed_folders()]

    problems = [
        "%s does not link to %s" % (relative(index), relative(document))
        for pattern in ("docs/**/*.md", "plugins/*/*/docs/*.md")
        for document in sorted(ROOT.glob(pattern))
        if document != index and document not in linked
    ]
    if named != listed:
        problems.append("the table of plugins in %s differs from plugins.json:" % relative(index))
        problems.append("  %s: %s" % (relative(index), ", ".join(named)))
        problems.append("  plugins.json: %s" % ", ".join(listed))

    return problems


def anchors_of(document: Path) -> List[str]:
    """The headings of a document the way a link names them."""
    headings = re.findall(r"^#+ (.+)$", document.read_text(encoding="utf-8"), re.MULTILINE)
    return [re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings]


def uses_shared(folder: str) -> bool:
    return settings_of(folder).get("uses_shared") is True


@contextmanager
def alone(folder: str, is_tested: bool = False) -> Iterator[Path]:
    """A plugins folder with nothing but this plugin, and the shared folder if the plugin says that it uses it.

    What the plugin takes from anywhere else is missing there. Its tests also
    find docs/api/ beside it, with the example input. The folder is in local/
    and is deleted at the end; until then Portfolio Performance shows it as
    test content (LocalFolder.java). Gives the folder of the plugin in it.
    """
    LOCAL.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=TEST_FOLDER, dir=str(LOCAL)) as temporary:
        plugins = Path(temporary) / "plugins"
        ignore = shutil.ignore_patterns(*LEFT_BY_A_RUN)
        shutil.copytree(str(PLUGINS / folder), str(plugins / folder), ignore=ignore)
        if uses_shared(folder):
            shutil.copytree(str(PLUGINS / "shared"), str(plugins / "shared"), ignore=ignore)
        if is_tested:
            shutil.copytree(str(API), str(Path(temporary) / API.relative_to(ROOT)), ignore=ignore)
        yield plugins / folder


def python_plugins() -> List[str]:
    """The folders of the plugins whose script exists; check_plugin_list() reports the others."""
    return [
        folder for folder in listed_folders() if (PLUGINS / folder / (name_of(folder) + ".py")).is_file()
    ]


def hint(folder: str) -> str:
    return "" if uses_shared(folder) else ' (run without plugins/shared: "uses_shared" is not true)'


def check_python_plugins() -> Problems:
    """Runs every Python plugin the way Portfolio Performance does, but alone."""
    problems = []
    sample = SAMPLE.read_bytes()

    for folder in python_plugins():
        name = name_of(folder)
        with alone(folder) as copy:
            result = run_plugin(copy / (name + ".py"), sample)

        output = result.stdout.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n").lower()
        errors = result.stderr.decode("utf-8", errors="replace").strip()
        last_line = " ".join(errors.splitlines()[-1:])
        expected = EXPECTED_TO_FAIL.get(name)

        if expected:
            if result.returncode == 0:
                problems.append("%s: ended without an error, but it exists to fail" % name)
            elif expected not in last_line:
                problems.append("%s: failed for another reason than its own: %s%s" % (name, last_line, hint(folder)))
        elif result.returncode != 0:
            problems.append("%s: exit code %d: %s%s" % (name, result.returncode, last_line, hint(folder)))
        elif not output.startswith(("<!doctype html", "<html")):
            problems.append("%s: the output does not start with <!DOCTYPE html> or <html>" % name)

    return problems


def run_plugin(script: Path, sample: bytes) -> "subprocess.CompletedProcess[bytes]":
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")

    return subprocess.run(
        [sys.executable, str(script)],
        input=sample,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(script.parent),
        env=environment,
        timeout=TIMEOUT_SECONDS,
        check=False,
    )


def check_unit_tests() -> Problems:
    """The tests of the shared code, of the test files and of each plugin, each set in its own process."""
    problems = run_tests(PLUGINS / "shared" / "python" / "tests", "plugins/shared")
    problems.extend(run_tests(ROOT / "testfiles_pp" / "tests", "testfiles_pp"))

    for folder in python_plugins():
        with alone(folder, is_tested=True) as copy:
            tests = copy / "tests"
            if tests.is_dir():
                problems.extend(run_tests(tests, "%s%s" % (name_of(folder), hint(folder))))

    return problems


def run_tests(folder: Path, name: str) -> Problems:
    result = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(folder)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        cwd=str(folder.parent),
        check=False,
    )
    lines = result.stdout.decode("utf-8", errors="replace").splitlines()
    if result.returncode == 0:
        # the last line: "OK" or "OK (skipped=3)"
        skipped = re.search(r"skipped=(\d+)", lines[-1])
        if skipped:
            left_out.append("not run: %s tests of %s, see the comment at their top" % (skipped.group(1), name))
        return []

    return ["the tests of %s fail:" % name] + ["  " + line for line in lines]


def check_test_files() -> Problems:
    """The test files and what must come out of them are written from stories; are they up to date?"""
    script = ROOT / "testfiles_pp" / "make_testfiles.py"
    run = subprocess.run(
        [sys.executable, "-B", str(script), "--check"],
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
        check=False,
    )
    if run.returncode == 0:
        return []

    said = (run.stdout + run.stderr).strip().splitlines()
    return said + ["write them again: python3 %s" % relative(script)]


# -------------------------------------------------------------------- main


CHECKS = [
    ("interface between Portfolio Performance and a plugin", check_api),
    ("plugins.json and the plugin folders", check_plugin_list),
    ("version of the repository", check_version),
    ("version of the shared files", check_shared_version),
    ("table of plugins in README.md", check_readme_table),
    ("files of the graphical elements", check_assets),
    ("links between the documents", check_links),
    ("list of the documents", check_document_list),
    ("Python plugins with the example input", check_python_plugins),
    ("unit tests", check_unit_tests),
    ("test files for Portfolio Performance", check_test_files),
]


def main() -> int:
    failed = False

    for title, check in CHECKS:
        problems = check()
        failed = failed or bool(problems)

        print("%-6s %s" % ("FAILED" if problems else "ok", title))
        for line in problems + left_out:
            print("       " + line)
        left_out.clear()

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
