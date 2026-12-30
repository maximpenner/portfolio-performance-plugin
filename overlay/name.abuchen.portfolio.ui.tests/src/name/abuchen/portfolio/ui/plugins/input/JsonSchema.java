package name.abuchen.portfolio.ui.plugins.input;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.regex.Pattern;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;

/**
 * Compares a document with "docs/api/input.schema.json" of the overlay, a JSON
 * Schema. It knows the keywords this file uses; any other one is an error, so
 * that nothing in the schema goes unchecked.
 * <p>
 * It is stricter than JSON Schema in one point: a field the schema does not
 * name is a problem. It also remembers which fields it has seen, to find those
 * the schema names and no document has.
 */
@SuppressWarnings("nls")
/* package */ final class JsonSchema
{
    private static final String DEFINITIONS = "#/definitions/";

    /** say something about a field, nothing to check */
    private static final Set<String> DESCRIBING = Set.of("$schema", "title", "description", "definitions");

    private final JsonObject root;
    private final Set<String> seen = new TreeSet<>();

    /* package */ JsonSchema(JsonObject root)
    {
        this.root = root;
    }

    /**
     * @return what is wrong with the document, each with the place in it;
     *         empty if it fits
     */
    /* package */ List<String> problemsOf(JsonElement document)
    {
        List<String> problems = new ArrayList<>();
        check(document, root, "", "", problems);
        return problems;
    }

    /** @return the fields the schema names and no document so far had */
    /* package */ Set<String> unseen()
    {
        Set<String> fields = new TreeSet<>();
        collect(root, "", fields);
        root.getAsJsonObject("definitions").entrySet()
                        .forEach(e -> collect(e.getValue().getAsJsonObject(), e.getKey(), fields));
        fields.removeAll(seen);
        return fields;
    }

    private static void collect(JsonObject schema, String name, Set<String> fields)
    {
        if (schema.has("properties"))
        {
            for (Map.Entry<String, JsonElement> field : schema.getAsJsonObject("properties").entrySet())
            {
                fields.add(name + "." + field.getKey());
                collect(field.getValue().getAsJsonObject(), name + "." + field.getKey(), fields);
            }
        }

        for (String keyword : List.of("items", "additionalProperties"))
        {
            if (schema.has(keyword) && schema.get(keyword).isJsonObject())
                collect(schema.getAsJsonObject(keyword), name + "[]", fields);
        }
    }

    /**
     * @param name
     *            of the part of the schema, as {@link #collect} makes it
     * @param place
     *            in the document
     */
    private void check(JsonElement value, JsonObject schema, String name, String place, List<String> problems)
    {
        for (Map.Entry<String, JsonElement> keyword : schema.entrySet())
        {
            JsonElement expected = keyword.getValue();

            switch (keyword.getKey())
            {
                case "$ref" -> {
                    String definition = expected.getAsString().substring(DEFINITIONS.length());
                    check(value, root.getAsJsonObject("definitions").getAsJsonObject(definition), definition, place,
                                    problems);
                }
                case "type" -> require(isOfType(value, expected.getAsString()), place, "must be " + expected, problems);
                case "const" -> require(value.equals(expected), place, "must be " + expected, problems);
                case "enum" -> require(expected.getAsJsonArray().contains(value), place,
                                value + " is none of " + expected, problems);
                case "pattern" -> require(Pattern.compile(expected.getAsString()).matcher(value.getAsString()).find(),
                                place, value + " does not have the form " + expected, problems);
                case "required" -> expected.getAsJsonArray()
                                .forEach(field -> require(value.getAsJsonObject().has(field.getAsString()), place,
                                                field + " is missing", problems));
                case "minItems" -> require(value.getAsJsonArray().size() >= expected.getAsInt(), place,
                                "must have at least " + expected + " entries", problems);
                case "additionalItems" -> require(
                                value.getAsJsonArray().size() <= schema.getAsJsonArray("items").size(), place,
                                "has too many entries", problems);
                case "items" -> checkItems(value.getAsJsonArray(), expected, name, place, problems);
                case "properties" -> checkFields(value.getAsJsonObject(), expected.getAsJsonObject(), name, place,
                                problems);
                case "additionalProperties" -> value.getAsJsonObject().entrySet()
                                .forEach(e -> check(e.getValue(), expected.getAsJsonObject(), name + "[]",
                                                place + "." + e.getKey(), problems));
                default -> {
                    if (!DESCRIBING.contains(keyword.getKey()))
                        throw new IllegalStateException("unknown keyword of the schema: " + keyword.getKey());
                }
            }

            // the keywords after "type" rely on it
            if (keyword.getKey().equals("type") && !isOfType(value, expected.getAsString()))
                return;
        }
    }

    private void checkFields(JsonObject value, JsonObject fields, String name, String place, List<String> problems)
    {
        for (Map.Entry<String, JsonElement> field : value.entrySet())
        {
            String key = field.getKey();
            require(fields.has(key), place, "\"" + key + "\" is not named in the schema", problems);

            if (fields.has(key))
            {
                seen.add(name + "." + key);
                check(field.getValue(), fields.getAsJsonObject(key), name + "." + key, place + "." + key, problems);
            }
        }
    }

    /**
     * @param expected
     *            one schema for all entries, or a list with one for each place
     */
    private void checkItems(JsonArray value, JsonElement expected, String name, String place, List<String> problems)
    {
        Iterator<JsonElement> places = expected.isJsonArray() ? expected.getAsJsonArray().iterator() : null;

        for (int ii = 0; ii < value.size(); ii++)
        {
            if (places != null && !places.hasNext())
                return;

            JsonElement schema = places != null ? places.next() : expected;
            check(value.get(ii), schema.getAsJsonObject(), name + "[]", place + "[" + ii + "]", problems);
        }
    }

    private static void require(boolean isFulfilled, String place, String problem, List<String> problems)
    {
        if (!isFulfilled)
            problems.add((place.isEmpty() ? "the document" : place.substring(1)) + ": " + problem);
    }

    private static boolean isOfType(JsonElement value, String type)
    {
        return switch (type)
        {
            case "object" -> value.isJsonObject();
            case "array" -> value.isJsonArray();
            case "string" -> value instanceof JsonPrimitive primitive && primitive.isString();
            case "boolean" -> value instanceof JsonPrimitive primitive && primitive.isBoolean();
            case "number" -> value instanceof JsonPrimitive primitive && primitive.isNumber();
            case "integer" -> value instanceof JsonPrimitive primitive && primitive.isNumber()
                            && primitive.getAsBigDecimal().stripTrailingZeros().scale() <= 0;
            default -> throw new IllegalStateException("unknown type of the schema: " + type);
        };
    }
}
