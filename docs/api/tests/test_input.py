import re
import unittest

from json_schema import problems_of
from support import API, OVERLAY, first_column, read, read_json, section

SCHEMA = read_json("input.schema.json")
SECTIONS = re.findall(r'builders\.put\("(\w+)"', read(OVERLAY / "input" / "PluginInput.java"))


def names_in(schema):
    """The name of every field, at any depth."""
    names = set(schema.get("properties", {}))
    inner = [*schema.get("properties", {}).values(), *schema.get("definitions", {}).values()]
    inner.extend(schema[keyword] for keyword in ("items", "additionalProperties") if keyword in schema)
    return names.union(*(names_in(part) for part in inner if isinstance(part, dict)))


class SchemaAndCodeTest(unittest.TestCase):
    """That a real document fits the schema is tested in Portfolio Performance, by InputSchemaTest."""

    def test_version(self):
        version = re.search(r'API_VERSION = "(.+)";', read(OVERLAY / "input" / "PluginInput.java")).group(1)
        self.assertEqual(SCHEMA["properties"]["apiVersion"]["const"], version)

    def test_the_document_names_the_version(self):
        self.assertIn("`apiVersion` is `%s`" % SCHEMA["properties"]["apiVersion"]["const"], read(API / "input.md"))

    def test_sections(self):
        self.assertTrue(SECTIONS)
        always = {
            "apiVersion", "generatedAt", "app", "gui", "file", "pluginState", "errors", "timingsMillis",
        }
        self.assertEqual(set(SCHEMA["properties"]), always.union(SECTIONS))

    def test_the_code_writes_the_fields_of_the_schema(self):
        written = set()
        for file in sorted((OVERLAY / "input").glob("*.java")):
            written.update(re.findall(r'\b(?:add|addProperty|put)\("(\w+)"', read(file)))
        colors = re.findall(r'colors\.put\("(\w+)"', read(OVERLAY / "theme" / "PluginTheme.java"))

        # handed to section(), which adds them
        in_calls = {"app", "gui", "file"}
        self.assertEqual(names_in(SCHEMA), written.union(colors, in_calls))
        self.assertEqual(set(SCHEMA["properties"]["gui"]["properties"]["colors"]["properties"]), set(colors))


class ExampleTest(unittest.TestCase):
    def setUp(self):
        self.example = read_json("input.example.json")

    def test_the_example_fits_the_schema(self):
        self.assertEqual(problems_of(self.example, SCHEMA), [])

    def test_the_example_has_every_section(self):
        self.assertEqual(set(self.example), set(SCHEMA["properties"]))

    def test_everything_referred_to_is_there(self):
        known = {item["uuid"] for name in ("securities", "accounts", "portfolios") for item in self.example[name]}
        records = {
            record["uuid"]
            for name in ("accounts", "portfolios")
            for owner in self.example[name]
            for record in owner["transactions"]
        }

        for transaction in self.example["transactions"]:
            self.assertIn(transaction["uuid"], records)
            for field in ("security", "account", "portfolio", "targetAccount", "targetPortfolio"):
                if field in transaction:
                    self.assertIn(transaction[field], known)

    def test_the_figures_add_up(self):
        statement, performance = self.example["statementOfAssets"], self.example["performance"]
        self.assertEqual(sum(position["value"] for position in statement["positions"]), statement["totalAssets"])

        parts = performance["breakdown"]
        added = ("openingValue", "capitalGains", "realizedCapitalGains", "earnings", "currencyGains", "transfers")
        self.assertEqual(sum(parts[name] for name in added) - parts["fees"] - parts["taxes"], parts["closingValue"])
        self.assertEqual(parts["closingValue"], statement["totalAssets"])


class DocumentTest(unittest.TestCase):
    """The tables of input.md name what the schema names."""

    def test_sections(self):
        self.assertEqual(first_column("input.md", "Sections"), set(SCHEMA["properties"]))

    def test_fields(self):
        definitions = SCHEMA["definitions"]
        tables = {
            "Transactions": definitions["transaction"],
            "`atOpening`": definitions["atOpening"],
            "`gui.format`": SCHEMA["properties"]["gui"]["properties"]["format"],
        }
        for heading, schema in tables.items():
            self.assertEqual(first_column("input.md", heading), set(schema["properties"]), heading)

    def test_types_of_transactions(self):
        text = section("input.md", "Transactions")
        for name in SCHEMA["definitions"]["transaction"]["properties"]["type"]["enum"]:
            self.assertIn("`%s`" % name, text)

    def test_fields_of_the_performance(self):
        text = section("input.md", "`performance`")
        performance = SCHEMA["definitions"]["performance"]["properties"]
        for name in [*performance, *performance["breakdown"]["properties"], *performance["series"]["properties"]]:
            self.assertIn("`%s`" % name, text)

    def test_colors_and_font(self):
        colors = SCHEMA["properties"]["gui"]["properties"]["colors"]["properties"]
        variables = {"--pp-" + re.sub("([A-Z])", r"-\1", name).lower() for name in colors}
        variables.update(re.findall(r'"[;"\\]*(--pp-font-[a-z]+):', read(OVERLAY / "theme" / "PluginTheme.java")))
        self.assertEqual(first_column("input.md", "Colors and font"), variables)


if __name__ == "__main__":
    unittest.main()
