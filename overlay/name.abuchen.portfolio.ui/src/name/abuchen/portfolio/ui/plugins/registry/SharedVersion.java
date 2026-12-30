package name.abuchen.portfolio.ui.plugins.registry;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * The version of the "shared" folder. The major version goes up when something a
 * plugin may use is changed or removed, the minor version when something is
 * added, the third number when an error is corrected. A plugin names the version
 * it was written for.
 */
@SuppressWarnings("nls")
/* package */ record SharedVersion(int major, int minor, int patch)
{
    private static final String FILE = "shared/version.json";

    private static final String VERSION = "version";

    /** few digits, so that each part is a number that fits */
    private static final String NUMBER = "(0|[1-9]\\d{0,5})";

    private static final Pattern FORM = Pattern.compile(NUMBER + "\\." + NUMBER + "\\." + NUMBER);

    private static final Comparator<SharedVersion> ORDER = Comparator.comparingInt(SharedVersion::major)
                    .thenComparingInt(SharedVersion::minor).thenComparingInt(SharedVersion::patch);

    /**
     * @param object
     *            has the version in one of its fields, as a text: "0.1.0"
     */
    static SharedVersion of(JsonObject object, String key) throws InvalidEntry
    {
        Matcher matcher = FORM.matcher(JsonFields.text(object, key, true));
        if (!matcher.matches())
            throw new InvalidEntry(PluginMessages.ListVersionInvalid, key);

        return new SharedVersion(Integer.parseInt(matcher.group(1)), Integer.parseInt(matcher.group(2)),
                        Integer.parseInt(matcher.group(3)));
    }

    /**
     * @param pluginsFolder
     *            the "plugins" folder of the overlay
     * @return the version of its "shared" folder
     */
    static SharedVersion read(Path pluginsFolder) throws InvalidEntry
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
     * @throws InvalidEntry
     *             if a plugin written for the other version cannot use this one
     */
    void mustFit(SharedVersion needed) throws InvalidEntry
    {
        if (major > needed.major)
            throw new InvalidEntry(PluginMessages.ListSharedTooNew, needed.toString(), toString());

        if (ORDER.compare(this, needed) < 0)
            throw new InvalidEntry(PluginMessages.ListSharedTooOld, needed.toString(), toString());
    }

    @Override
    public String toString()
    {
        return major + "." + minor + "." + patch;
    }
}
