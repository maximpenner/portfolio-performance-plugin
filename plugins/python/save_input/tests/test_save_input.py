import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# plugins/python/save_input/tests -> plugins/python/save_input
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import save_input  # noqa: E402
from save_input import indented  # noqa: E402

SAMPLE = Path(__file__).resolve().parents[4] / "docs" / "api" / "input.example.json"


class IndentedTest(unittest.TestCase):
    def test_one_value_per_line(self):
        text = indented('{"a":{"b":1,"c":"x"},"d":[{"e":null}]}')

        self.assertEqual(
            text,
            '{\n  "a": {\n    "b": 1,\n    "c": "x"\n  },\n  "d": [\n    {\n      "e": null\n    }\n  ]\n}\n',
        )

    def test_list_of_plain_values_stays_on_one_line(self):
        self.assertEqual(indented('{"prices":[["2024-01-02",12.5],["2024-01-03",13]]}').splitlines()[2:4], [
            '    ["2024-01-02", 12.5],',
            '    ["2024-01-03", 13]',
        ])

    def test_values_stay_as_they_are_written(self):
        text = indented('{"amount":1.10,"shares":123456789.123456789,"note":"a, b: {c} [d] \\"e\\""}')

        self.assertIn('"amount": 1.10,', text)
        self.assertIn('"shares": 123456789.123456789,', text)
        self.assertIn('"note": "a, b: {c} [d] \\"e\\""', text)

    def test_empty_object_and_list(self):
        self.assertEqual(indented('{"a":{},"b":[]}'), '{\n  "a": {},\n  "b": []\n}\n')

    def test_the_data_is_the_same(self):
        text = SAMPLE.read_text(encoding="utf-8")

        self.assertEqual(json.loads(indented(text)), json.loads(text))


class SaveTest(unittest.TestCase):
    def test_file_is_beside_the_plugins(self):
        plugins = Path(__file__).resolve().parents[3]

        target = save_input.ROOT / save_input.TARGET
        self.assertEqual(target, plugins.parent / "local" / "save_input" / "output" / "input.json")

    def test_folder_is_made_on_first_use(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "local" / "save_input" / "output" / "input.json"
            with mock.patch.object(save_input, "TARGET", target):
                save_input.save(b"{}")
                save_input.save(b"[]")

            self.assertEqual(target.read_bytes(), b"[]")
            self.assertEqual([path.name for path in target.parent.iterdir()], ["input.json"])


class PermissionTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.settings = self.root / "plugin.json"
        for name, value in (("ROOT", self.root), ("SETTINGS", self.settings)):
            patch = mock.patch.object(save_input, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def run_plugin(self) -> str:
        with mock.patch("sys.stdin", io.TextIOWrapper(io.BytesIO(b'{"a":1}'))), mock.patch("sys.stdout", io.StringIO()):
            save_input.main()
            return sys.stdout.getvalue()

    def saved(self):
        return [path.relative_to(self.root).as_posix() for path in (self.root / "local").rglob("*") if path.is_file()]

    def test_the_repository_does_not_allow_it(self):
        settings = json.loads((Path(__file__).resolve().parents[1] / "plugin.json").read_text(encoding="utf-8"))

        self.assertIs(settings["specific_settings"]["save_to_file"], False)

    def test_nothing_is_saved_unless_the_setting_is_true(self):
        for text in (
            '{"specific_settings": {"save_to_file": false}}',
            '{"specific_settings": {"save_to_file": "true"}}',
            '{"specific_settings": {"save_to_file": 1}}',
            '{"specific_settings": {"save_to_file": null}}',
            '{"specific_settings": {}}',
            '{"specific_settings": []}',
            '{"save_to_file": true}',
            '{"common_settings": {"save_to_file": true}, "specific_settings": {}}',
            "[]",
            "not JSON",
            "",
        ):
            with self.subTest(text):
                self.settings.write_text(text, encoding="utf-8")

                self.assertIn("Nothing was saved.", self.run_plugin())
                self.assertEqual(self.saved(), [])

    def test_nothing_is_saved_without_settings(self):
        self.assertIn("Nothing was saved.", self.run_plugin())
        self.assertEqual(self.saved(), [])

    def test_the_input_is_saved_if_the_setting_is_true(self):
        self.settings.write_text('{"specific_settings": {"save_to_file": true}}', encoding="utf-8")

        self.assertIn("The input was saved.", self.run_plugin())
        self.assertEqual(self.saved(), ["local/save_input/output/input.json"])


if __name__ == "__main__":
    unittest.main()
