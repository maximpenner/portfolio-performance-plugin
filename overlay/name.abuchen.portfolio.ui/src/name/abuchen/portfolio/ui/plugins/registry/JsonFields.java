package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * Reads the fields of the files about the plugins. They are written by
 * people, so every mistake gets a message that says what is wrong.
 */
/* package */ final class JsonFields
{
    private JsonFields()
    {
    }

    /** @return the content of the file; an empty file gives a JSON null */
    static JsonElement read(Path file) throws InvalidEntry
    {
        try
        {
            return JsonParser.parseString(Files.readString(file, StandardCharsets.UTF_8));
        }
        catch (JsonParseException e)
        {
            throw new InvalidEntry(PluginMessages.ListNotJson, e.getMessage());
        }
        catch (IOException e)
        {
            throw new InvalidEntry(PluginMessages.ListNotReadable, String.valueOf(e));
        }
    }

    static boolean isText(JsonElement value)
    {
        return value != null && value.isJsonPrimitive() && value.getAsJsonPrimitive().isString();
    }

    static JsonObject asObject(JsonElement value) throws InvalidEntry
    {
        if (!value.isJsonObject())
            throw new InvalidEntry(PluginMessages.ListEntryNoObject);

        return value.getAsJsonObject();
    }

    /**
     * @param missing
     *            the message if the value is no object or has no list of this
     *            name; it can name the list as {0}
     */
    static JsonArray list(JsonElement value, String key, String missing) throws InvalidEntry
    {
        JsonElement list = value.isJsonObject() ? value.getAsJsonObject().get(key) : null;
        if (list == null || !list.isJsonArray())
            throw new InvalidEntry(missing, key);

        return list.getAsJsonArray();
    }

    static JsonObject object(JsonObject object, String key) throws InvalidEntry
    {
        JsonElement value = object.get(key);
        if (value == null || !value.isJsonObject())
            throw new InvalidEntry(PluginMessages.ListEntryNoSettings, key);

        return value.getAsJsonObject();
    }

    /** @return the text of the field; empty if it is missing and not required */
    static String text(JsonObject object, String key, boolean isRequired) throws InvalidEntry
    {
        JsonElement value = object.get(key);

        if (value == null || value.isJsonNull())
        {
            if (isRequired)
                throw new InvalidEntry(PluginMessages.ListFieldMissing, key);
            return ""; //$NON-NLS-1$
        }

        if (!isText(value))
            throw new InvalidEntry(PluginMessages.ListFieldNoText, key);

        if (isRequired && value.getAsString().isBlank())
            throw new InvalidEntry(PluginMessages.ListFieldMissing, key);

        return value.getAsString();
    }

    /** @return false if the field is missing */
    static boolean yesOrNo(JsonObject object, String key) throws InvalidEntry
    {
        JsonElement value = object.get(key);
        if (value == null || value.isJsonNull())
            return false;

        if (!value.isJsonPrimitive() || !value.getAsJsonPrimitive().isBoolean())
            throw new InvalidEntry(PluginMessages.ListFieldNoBoolean, key);

        return value.getAsBoolean();
    }
}
