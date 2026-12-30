import unittest

from json_schema import problems_of


class JsonSchemaTest(unittest.TestCase):
    def assert_fits(self, document, schema):
        self.assertEqual(problems_of(document, schema), [])

    def assert_problem(self, document, schema, text):
        (problem,) = problems_of(document, schema)
        self.assertIn(text, problem)

    def test_types(self):
        fitting = {
            "object": {}, "array": [], "string": "", "boolean": True, "integer": 1, "number": 1.5, "null": None,
        }
        for name, value in fitting.items():
            self.assert_fits(value, {"type": name})
            for other in fitting:
                if name != other and (name, other) != ("integer", "number"):
                    self.assert_problem(value, {"type": other}, "must be %s" % other)

        self.assert_fits(None, {"type": ["string", "null"]})
        self.assert_problem(1, {"type": ["string", "null"]}, "must be string or null")

    def test_values(self):
        self.assert_problem(4, {"const": 3}, "must be 3")
        self.assert_problem("c", {"enum": ["a", "b"]}, "'c' is none of a, b")
        self.assert_problem("a1", {"pattern": "^[a-z]$"}, "does not have the form")
        self.assert_problem(0, {"minimum": 1}, "at least 1")
        self.assert_problem(9, {"maximum": 8}, "at most 8")
        for schema in ({"const": 3}, {"enum": [3]}, {"pattern": "x"}, {"minimum": 3}, {"maximum": 3}):
            self.assert_fits(3, schema)

    def test_fields(self):
        schema = {"required": ["a"], "properties": {"a": {"type": "string"}}}

        self.assert_fits({"a": ""}, schema)
        self.assert_problem({}, schema, "the document: 'a' is missing")
        self.assert_problem({"a": 1}, schema, "a: must be string")

    def test_a_field_without_a_name_in_the_schema_is_a_problem(self):
        self.assert_problem({"b": 1}, {"properties": {}}, "'b' is not known")
        self.assert_fits({"b": 1}, {"properties": {}, "additionalProperties": {"type": "integer"}})
        self.assert_problem({"b": ""}, {"additionalProperties": {"type": "integer"}}, "b: must be integer")

    def test_lists(self):
        self.assert_problem([1, ""], {"items": {"type": "integer"}}, "[1]: must be integer")

        pair = {"items": [{"type": "string"}, {"type": "number"}], "additionalItems": False, "minItems": 2}
        self.assert_fits(["a", 1], pair)
        self.assert_problem([1, 1], pair, "[0]: must be string")
        self.assert_problem(["a"], pair, "at least 2 entries")
        self.assert_problem(["a", 1, 1], pair, "at most 2 entries")

    def test_one_of_several_schemas(self):
        schema = {"anyOf": [{"type": "string", "enum": ["all"]}, {"type": "array", "items": {"enum": ["a"]}}]}

        self.assert_fits("all", schema)
        self.assert_fits(["a"], schema)
        self.assert_problem("none", schema, "'none' is none of all")
        self.assert_problem(["b"], schema, "'b' is none of a")

    def test_definitions(self):
        tree = {
            "definitions": {"tree": {"properties": {"children": {"items": {"$ref": "#/definitions/tree"}}}}},
            "$ref": "#/definitions/tree",
        }

        self.assert_fits({"children": [{"children": []}]}, tree)
        self.assert_problem({"children": [{"child": []}]}, tree, "children[0]: 'child' is not known")

    def test_a_keyword_that_is_not_checked_is_an_error(self):
        with self.assertRaises(ValueError):
            problems_of(1, {"multipleOf": 2})


if __name__ == "__main__":
    unittest.main()
