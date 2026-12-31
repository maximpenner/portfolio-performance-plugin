package name.abuchen.portfolio.ui.plugins.registry;

import java.nio.file.Files;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.time.Duration;
import java.util.LinkedHashSet;
import java.util.Set;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;

/**
 * What a plugin says about itself: "plugin.json" in its folder. A field that
 * is not given has the value that is documented for it here; the script and the
 * versions must be given.
 *
 * @param displayName
 *            what the sidebar and the pages call the plugin; the name of its
 *            folder if not given
 * @param description
 *            for the overview and the page of the plugin; empty if not given
 * @param script
 *            absolute path of the script to run
 * @param sections
 *            the sections of the input the plugin asks for, see
 *            {@link PluginInput#SECTIONS}; null for all of them, also if not
 *            given
 * @param timeout
 *            how long the script may run, if it is a Python script
 * @param stateful
 *            true if the pages of the plugin keep a state from one run to the
 *            next; false if not given
 * @param inputVersion
 *            the version of the input the plugin was written for, see
 *            {@link PluginInput#API_VERSION}
 * @param usesShared
 *            true if the plugin needs the "shared" folder; false if it is
 *            self-contained, or if not given
 * @param sharedVersion
 *            the version of the "shared" folder the plugin was written for; null
 *            if it is self-contained
 */
@SuppressWarnings("nls")
/* package */ record PluginSettings(String displayName, String description, Path script,
                Set<String> sections, Duration timeout, boolean stateful, VersionNumber inputVersion,
                boolean usesShared, VersionNumber sharedVersion)
{
    static final String FILE = "plugin.json";

    static final Duration DEFAULT_TIMEOUT = Duration.ofSeconds(60);

    /** longer than that, and a hanging script is no longer told from a working one */
    static final int MAX_TIMEOUT_SECONDS = 3600;

    /** what every plugin has */
    private static final String COMMON = "common_settings";

    /** what only this plugin has; nothing in it is read here */
    private static final String SPECIFIC = "specific_settings";

    private static final String SCRIPT = "script";

    static final String ALL_SECTIONS = "all";

    /**
     * @param folder
     *            the folder of the plugin
     */
    static PluginSettings read(Path folder) throws InvalidEntry
    {
        Path file = folder.resolve(FILE);
        if (!Files.isRegularFile(file))
            throw new InvalidEntry(PluginMessages.ListFileMissing, file);

        try
        {
            return parse(folder, JsonFields.read(file));
        }
        catch (InvalidEntry e)
        {
            throw new InvalidEntry(PluginMessages.ListInFile, FILE, e.getMessage());
        }
    }

    private static PluginSettings parse(Path folder, JsonElement root) throws InvalidEntry
    {
        if (!root.isJsonObject())
            throw new InvalidEntry(PluginMessages.ListEntryNoObject);

        JsonObject common = JsonFields.object(root.getAsJsonObject(), COMMON);
        JsonFields.object(root.getAsJsonObject(), SPECIFIC); // must be there, even if empty

        String displayName = JsonFields.text(common, "display_name", false);
        boolean usesShared = JsonFields.yesOrNo(common, "uses_shared");

        return new PluginSettings(displayName.isBlank() ? folder.getFileName().toString() : displayName,
                        JsonFields.text(common, "description", false),
                        script(folder, common), sections(common), timeout(common),
                        JsonFields.yesOrNo(common, "stateful"), VersionNumber.of(common, "input_version"),
                        usesShared, usesShared ? VersionNumber.of(common, "shared_version") : null);
    }

    private static Path script(Path folder, JsonObject common) throws InvalidEntry
    {
        String name = JsonFields.text(common, SCRIPT, true);

        try
        {
            Path script = folder.resolve(name).normalize();
            // its folder is the folder of the plugin for everything that follows
            if (!folder.equals(script.getParent()))
                throw new InvalidEntry(PluginMessages.ListScriptOutside, SCRIPT);

            if (ScriptLanguage.of(script) == null)
                throw new InvalidEntry(PluginMessages.ListScriptLanguage, SCRIPT);

            return script;
        }
        catch (InvalidPathException e)
        {
            throw new InvalidEntry(PluginMessages.ListScriptOutside, SCRIPT);
        }
    }

    private static Set<String> sections(JsonObject common) throws InvalidEntry
    {
        JsonElement value = common.get("required_data");
        if (value == null || value.isJsonNull())
            return null; // NOSONAR not given is not the same as none

        if (JsonFields.isText(value) && value.getAsString().equals(ALL_SECTIONS))
            return null; // NOSONAR

        if (!value.isJsonArray())
            throw new InvalidEntry(PluginMessages.ListSectionsNoList);

        Set<String> sections = new LinkedHashSet<>();
        for (JsonElement section : (JsonArray) value)
        {
            if (!JsonFields.isText(section))
                throw new InvalidEntry(PluginMessages.ListSectionsNoList);

            if (!PluginInput.SECTIONS.contains(section.getAsString()))
                throw new InvalidEntry(PluginMessages.ListSectionUnknown, section.getAsString(),
                                String.join(", ", PluginInput.SECTIONS));

            sections.add(section.getAsString());
        }

        return Set.copyOf(sections);
    }

    private static Duration timeout(JsonObject common) throws InvalidEntry
    {
        JsonElement value = common.get("timeout_seconds");
        if (value == null || value.isJsonNull())
            return DEFAULT_TIMEOUT;

        try
        {
            // a number with decimals fails here like a text does
            int seconds = value.getAsJsonPrimitive().getAsBigDecimal().intValueExact();
            if (value.getAsJsonPrimitive().isNumber() && seconds >= 1 && seconds <= MAX_TIMEOUT_SECONDS)
                return Duration.ofSeconds(seconds);
        }
        catch (IllegalStateException | ArithmeticException | NumberFormatException e)
        {
            // reported below
        }

        throw new InvalidEntry(PluginMessages.ListTimeoutInvalid, String.valueOf(MAX_TIMEOUT_SECONDS));
    }
}
