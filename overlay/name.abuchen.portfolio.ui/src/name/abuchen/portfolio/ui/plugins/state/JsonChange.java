package name.abuchen.portfolio.ui.plugins.state;

import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;

/**
 * What changed from one JSON value to another, made in a third one. Objects
 * are compared key by key, so that changes of different keys do not get into
 * each other's way; anything else, a list for example, is changed as a whole.
 * A key without a value and a missing key are the same.
 */
/* package */ final class JsonChange
{
    private JsonChange()
    {
    }

    /**
     * @return the target with what is different between before and after; none
     *         of the three is changed
     */
    static JsonElement apply(JsonElement before, JsonElement after, JsonElement target)
    {
        if (after.equals(before))
            return target;

        // deleted since: only what is different comes back, not all of it
        boolean isDeleted = target.isJsonNull() && before.isJsonObject();

        if (target.equals(before) || !after.isJsonObject() || !(target.isJsonObject() || isDeleted))
            return after;

        JsonObject known = before.isJsonObject() ? before.getAsJsonObject() : new JsonObject();
        JsonObject wanted = after.getAsJsonObject();
        JsonObject result = isDeleted ? new JsonObject() : target.getAsJsonObject().deepCopy();

        for (String key : wanted.keySet())
        {
            JsonElement value = apply(valueOf(known, key), wanted.get(key), valueOf(result, key));
            if (!value.isJsonNull())
                result.add(key, value);
        }

        known.keySet().stream().filter(key -> !wanted.has(key)).forEach(result::remove);

        return result;
    }

    private static JsonElement valueOf(JsonObject object, String key)
    {
        return object.has(key) ? object.get(key) : JsonNull.INSTANCE;
    }
}
