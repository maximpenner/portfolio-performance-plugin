"""Compares a JSON document with a JSON Schema, as far as the schemas in docs/api/ need it.

Python has nothing for this in its standard library. Every keyword the
schemas use is either checked here or listed as one that only describes; any
other keyword is an error, so that nothing in a schema goes unchecked.

It is stricter than JSON Schema in one point: a field the schema does not
name is a problem, unless "additionalProperties" allows it. Portfolio
Performance may add a field, and the schema must then name it.
"""

import re
from typing import Any, Dict, Iterator, List

DESCRIBING = {"$schema", "title", "description", "default", "definitions"}

IS_TYPE = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "boolean": lambda value: isinstance(value, bool),
    # for Python, true and false are whole numbers too
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    "null": lambda value: value is None,
}


def problems_of(document: Any, schema: Dict) -> List[str]:
    """What is wrong with the document, each with the place in it; empty if it fits the schema."""
    return list(_check(document, schema, schema, ""))


def _check(value: Any, schema: Dict, root: Dict, place: str) -> Iterator[str]:
    for keyword, expected in schema.items():
        if keyword in DESCRIBING:
            continue
        if keyword not in KEYWORDS:
            raise ValueError("the keyword %r of the schema is not known here" % keyword)
        for problem in KEYWORDS[keyword](value, expected, schema, root, place):
            yield problem


def _problem(place: str, text: str) -> Iterator[str]:
    yield "%s: %s" % (place or "the document", text)


def _ref(value, expected, schema, root, place):
    target = root
    for name in expected[2:].split("/"):
        target = target[name]
    return _check(value, target, root, place)


def _type(value, expected, schema, root, place):
    names = expected if isinstance(expected, list) else [expected]
    return () if any(IS_TYPE[name](value) for name in names) else _problem(place, "must be %s" % " or ".join(names))


def _const(value, expected, schema, root, place):
    return () if value == expected else _problem(place, "must be %r" % (expected,))


def _enum(value, expected, schema, root, place):
    return () if value in expected else _problem(place, "%r is none of %s" % (value, ", ".join(map(str, expected))))


def _pattern(value, expected, schema, root, place):
    fits = not isinstance(value, str) or re.search(expected, value)
    return () if fits else _problem(place, "%r does not have the form %s" % (value, expected))


def _minimum(value, expected, schema, root, place):
    fits = not IS_TYPE["number"](value) or value >= expected
    return () if fits else _problem(place, "must be at least %s" % expected)


def _maximum(value, expected, schema, root, place):
    fits = not IS_TYPE["number"](value) or value <= expected
    return () if fits else _problem(place, "must be at most %s" % expected)


def _min_items(value, expected, schema, root, place):
    fits = not isinstance(value, list) or len(value) >= expected
    return () if fits else _problem(place, "must have at least %d entries" % expected)


def _any_of(value, expected, schema, root, place):
    attempts = [list(_check(value, option, root, place)) for option in expected]
    # the option that comes closest says best what is wrong
    return () if [] in attempts else attempts[-1 if isinstance(value, list) else 0]


def _required(value, expected, schema, root, place):
    if isinstance(value, dict):
        for name in expected:
            if name not in value:
                yield from _problem(place, "%r is missing" % name)


def _properties(value, expected, schema, root, place):
    if isinstance(value, dict):
        for name, content in value.items():
            if name in expected:
                yield from _check(content, expected[name], root, "%s.%s" % (place, name) if place else name)
            elif schema.get("additionalProperties", False) is False:
                yield from _problem(place, "%r is not known" % name)


def _additional_properties(value, expected, schema, root, place):
    if isinstance(value, dict) and isinstance(expected, dict):
        for name, content in value.items():
            if name not in schema.get("properties", {}):
                yield from _check(content, expected, root, "%s.%s" % (place, name))


def _items(value, expected, schema, root, place):
    if isinstance(value, list):
        # a list of schemas: one for each place
        pairs = zip(value, expected) if isinstance(expected, list) else ((entry, expected) for entry in value)
        for number, (entry, wanted) in enumerate(pairs):
            yield from _check(entry, wanted, root, "%s[%d]" % (place, number))


def _additional_items(value, expected, schema, root, place):
    too_many = expected is False and isinstance(value, list) and len(value) > len(schema["items"])
    return _problem(place, "must have at most %d entries" % len(schema["items"])) if too_many else ()


KEYWORDS = {
    "$ref": _ref,
    "type": _type,
    "const": _const,
    "enum": _enum,
    "pattern": _pattern,
    "minimum": _minimum,
    "maximum": _maximum,
    "minItems": _min_items,
    "anyOf": _any_of,
    "required": _required,
    "properties": _properties,
    "additionalProperties": _additional_properties,
    "items": _items,
    "additionalItems": _additional_items,
}
