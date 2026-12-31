package name.abuchen.portfolio.ui.plugins.registry;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;

/**
 * A version of three numbers. The input of a plugin has one, and so has the
 * "shared" folder. The major version goes up when something a plugin may use is
 * changed or removed, the minor version when something is added, the third
 * number when an error is corrected. A plugin names the versions it was written
 * for.
 */
@SuppressWarnings("nls")
/* package */ record VersionNumber(int major, int minor, int patch)
{
    private static final String FILE = "shared/version.json";

    private static final String VERSION = "version";

    /** few digits, so that each part is a number that fits */
    private static final String NUMBER = "(0|[1-9]\\d{0,5})";

    private static final Pattern FORM = Pattern.compile(NUMBER + "\\." + NUMBER + "\\." + NUMBER);

    private static final Comparator<VersionNumber> ORDER = Comparator.comparingInt(VersionNumber::major)
                    .thenComparingInt(VersionNumber::minor).thenComparingInt(VersionNumber::patch);

    /**
     * @param text
     *            for example "0.1.0"
     * @return null if the text is no version
     */
    static VersionNumber of(String text)
    {
        Matcher matcher = FORM.matcher(text);
        if (!matcher.matches())
            return null;

        return new VersionNumber(Integer.parseInt(matcher.group(1)), Integer.parseInt(matcher.group(2)),
                        Integer.parseInt(matcher.group(3)));
    }

    /**
     * @param object
     *            has the version in one of its fields, as a text: "0.1.0"
     */
    static VersionNumber of(JsonObject object, String key) throws InvalidEntry
    {
        VersionNumber version = of(JsonFields.text(object, key, true));
        if (version == null)
            throw new InvalidEntry(PluginMessages.ListVersionInvalid, key);

        return version;
    }

    /**
     * @return the version of the input this build hands to plugins
     */
    static VersionNumber ofInput()
    {
        return of(PluginInput.API_VERSION);
    }

    /**
     * @param pluginsFolder
     *            the "plugins" folder of the overlay
     * @return the version of its "shared" folder
     */
    static VersionNumber ofShared(Path pluginsFolder) throws InvalidEntry
    {
        Path file = pluginsFolder.resolve(FILE);
        if (!Files.isRegularFile(file))
            throw new InvalidEntry(PluginMessages.ListFileMissing, file);

        try
        {
            JsonElement root = JsonFields.read(file);
            if (!root.isJsonObject())
                throw new InvalidEntry(PluginMessages.ListEntryNoObject);

            return of(root.getAsJsonObject(), VERSION);
        }
        catch (InvalidEntry e)
        {
            throw new InvalidEntry(PluginMessages.ListInFile, FILE, e.getMessage());
        }
    }

    /**
     * @param needed
     *            the version a plugin was written for
     * @param tooNew
     *            message for a plugin that must be adapted to this version
     * @param tooOld
     *            message for a plugin that needs a later version than this one
     * @throws InvalidEntry
     *             if the plugin cannot use this version
     */
    void mustFit(VersionNumber needed, String tooNew, String tooOld) throws InvalidEntry
    {
        if (major > needed.major)
            throw new InvalidEntry(tooNew, needed.toString(), toString());

        if (ORDER.compare(this, needed) < 0)
            throw new InvalidEntry(tooOld, needed.toString(), toString());
    }

    @Override
    public String toString()
    {
        return major + "." + minor + "." + patch;
    }
}
