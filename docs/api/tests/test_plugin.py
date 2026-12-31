import json
import re
import subprocess
import sys
import unittest

from json_schema import problems_of
from support import API, OVERLAY, ROOT, first_column, read, read_json

SCHEMA = read_json("plugin.schema.json")
COMMON = SCHEMA["properties"]["common_settings"]["properties"]
SETTINGS = read(OVERLAY / "registry" / "PluginSettings.java")
HELLO_PYTHON = ROOT / "plugins" / "python" / "hello_python"
HELLO_JAVASCRIPT = ROOT / "plugins" / "javascript" / "hello_javascript"
SHORTEST = {"script": "example.py", "input_version": "0.1.0"}


def problems(common, **others):
    return problems_of(dict({"common_settings": common, "specific_settings": {}}, **others), SCHEMA)


def code_blocks(document):
    """The examples of a document, each with its language."""
    return re.findall(r"^```(\w+)\n(.*?)^```$", read(API / document), re.MULTILINE | re.DOTALL)


class SchemaAndCodeTest(unittest.TestCase):
    def test_the_code_reads_the_fields_of_the_schema(self):
        read_by_name = set(re.findall(r'\(common, "(\w+)"|common\.get\("(\w+)"\)|SCRIPT = "(\w+)"', SETTINGS))
        self.assertEqual({name for names in read_by_name for name in names if name}, set(COMMON))
        self.assertEqual(
            set(re.findall(r'(?:COMMON|SPECIFIC) = "(\w+)"', SETTINGS)), set(SCHEMA["properties"]) - {"$schema"}
        )

    def test_sections(self):
        sections = re.findall(r'builders\.put\("(\w+)"', read(OVERLAY / "input" / "PluginInput.java"))
        whole, some = COMMON["required_data"]["anyOf"]
        self.assertEqual(some["items"]["enum"], sections)
        self.assertEqual(whole["enum"], re.findall(r'ALL_SECTIONS = "(\w+)"', SETTINGS))

    def test_time_limit(self):
        self.assertEqual(
            [COMMON["timeout_seconds"][name] for name in ("default", "maximum")],
            [int(re.search(pattern, SETTINGS).group(1)) for pattern in (
                r"DEFAULT_TIMEOUT = Duration\.ofSeconds\((\d+)\)", r"MAX_TIMEOUT_SECONDS = (\d+)",
            )],
        )

    def test_languages(self):
        endings = re.findall(r'"[.](\w+)"', read(OVERLAY / "registry" / "ScriptLanguage.java"))
        self.assertIn("(%s)$" % "|".join(endings), COMMON["script"]["pattern"])


class SchemaTest(unittest.TestCase):
    def test_the_script_and_the_version_of_the_input_are_enough(self):
        self.assertEqual(problems(SHORTEST), [])

    def test_what_is_wrong_is_found(self):
        wrong = [
            {"input_version": "0.1.0"},
            {"script": "example.py"},
            dict(SHORTEST, script="../example.py"),
            dict(SHORTEST, script="example.exe"),
            dict(SHORTEST, timeout_seconds=0),
            dict(SHORTEST, timeout_seconds=3601),
            dict(SHORTEST, required_data="some"),
            dict(SHORTEST, required_data=["prices"]),
            dict(SHORTEST, input_version="1.0"),
            dict(SHORTEST, input_version=3),
            dict(SHORTEST, shared_version="1.0"),
            dict(SHORTEST, stateful="yes"),
            dict(SHORTEST, statefull=True),
        ]
        for common in wrong:
            self.assertEqual(len(problems(common)), 1, common)
        self.assertEqual(len(problems(SHORTEST, other_settings={})), 1)


class DocumentTest(unittest.TestCase):
    def test_the_table_names_every_common_setting(self):
        text = read(API / "plugin.md").split("The common settings are the same fields")[1]
        table = re.search(r"(?:^\|.*\n)+", text, re.MULTILINE).group(0)
        self.assertEqual(re.findall(r"^\| `(\w+)` \|", table, re.MULTILINE), list(COMMON))

    def test_the_first_table_names_every_group(self):
        self.assertEqual(first_column("plugin.md", "The settings of a plugin"), set(SCHEMA["properties"]))

    def test_the_example_fits_the_schema(self):
        (example,) = [json.loads(code) for language, code in code_blocks("plugin.md") if language == "json"]
        self.assertEqual(problems_of(example, SCHEMA), [])
        self.assertEqual(list(example["common_settings"]), list(COMMON))

    def test_the_overview_shows_the_shortest_plugins_as_they_are(self):
        shown = [code for language, code in code_blocks("README.md") if language in ("python", "js", "json")]
        self.assertEqual(shown, [
            read(HELLO_PYTHON / "hello_python.py"),
            read(HELLO_JAVASCRIPT / "hello_javascript.js"),
            read(HELLO_PYTHON / "plugin.json"),
        ])


class ShortestPluginTest(unittest.TestCase):
    def test_it_reads_the_example(self):
        run = subprocess.run(
            [sys.executable, "-B", str(HELLO_PYTHON / "hello_python.py")],
            input=read(API / "input.example.json").replace('"label": "small"', '"label": "a <b>"').encode("utf-8"),
            stdout=subprocess.PIPE,
            check=True,
        )
        page = run.stdout.decode("utf-8")
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("<p>Hello! The file a &lt;b&gt; has 9 transactions.</p>", page)


if __name__ == "__main__":
    unittest.main()
