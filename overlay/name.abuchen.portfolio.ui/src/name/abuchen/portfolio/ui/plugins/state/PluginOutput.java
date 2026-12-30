package name.abuchen.portfolio.ui.plugins.state;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.text.MessageFormat;
import java.util.Map;
import java.util.regex.Pattern;

import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * The files a Python plugin leaves behind. A plugin cannot write to the disk:
 * what it writes into its output folder is a copy in memory, and Portfolio
 * Performance saves it here, in the folder the plugin has in the "local"
 * folder of the overlay, "local/example/output/".
 * <p>
 * The plugin chooses the names, so they are checked: a name can lead nowhere
 * else, and it is one of a file that only holds data. A page or a program
 * would do outside of Portfolio Performance what the plugin cannot do inside.
 */
@SuppressWarnings("nls")
public final class PluginOutput
{
    private static final String FOLDER = "output";

    /** letters, digits and a few signs: nothing that has a meaning in a path on any system */
    private static final Pattern FILE_NAME = Pattern
                    .compile("[\\p{L}\\p{N}_][\\p{L}\\p{N}_ .-]{0,99}\\.(csv|json|md|png|txt)");

    /** names that are devices on Windows, whatever their ending */
    private static final Pattern DEVICE = Pattern.compile("(con|prn|aux|nul|com\\d|lpt\\d) *(\\..*)?",
                    Pattern.CASE_INSENSITIVE);

    public static final int MAX_FILES = 100;

    private PluginOutput()
    {
    }

    /**
     * @param localFolder
     *            the "local" folder of the overlay
     * @param pluginName
     *            what identifies the plugin
     * @return the folder for the files of the plugin; need not exist
     */
    public static Path folderOf(Path localFolder, String pluginName)
    {
        return localFolder.resolve(pluginName).resolve(FOLDER);
    }

    /**
     * Files of the same name are replaced, others stay.
     *
     * @param files
     *            content by file name
     * @throws IOException
     *             if one of the names is not allowed; then none is saved. Or
     *             if a file cannot be written
     */
    public static void save(Path folder, Map<String, byte[]> files) throws IOException
    {
        if (files.size() > MAX_FILES)
            throw new IOException(MessageFormat.format(PluginMessages.ErrorOutputTooMany, MAX_FILES));

        for (String name : files.keySet())
        {
            if (!isAllowed(name))
                throw new IOException(MessageFormat.format(PluginMessages.ErrorOutputName, name));
        }

        if (files.isEmpty())
            return;

        Files.createDirectories(folder);

        for (Map.Entry<String, byte[]> file : files.entrySet())
        {
            Path target = folder.resolve(file.getKey());
            if (Files.isDirectory(target, LinkOption.NOFOLLOW_LINKS))
                throw new IOException(MessageFormat.format(PluginMessages.ErrorOutputName, file.getKey()));

            // never a half-written file: write next to it, then replace it
            Path draft = Files.createTempFile(folder, "output", ".tmp");
            try
            {
                Files.write(draft, file.getValue());
                Files.move(draft, target, StandardCopyOption.REPLACE_EXISTING);
            }
            finally
            {
                Files.deleteIfExists(draft);
            }
        }
    }

    /* package */ static boolean isAllowed(String name)
    {
        return FILE_NAME.matcher(name).matches() && !DEVICE.matcher(name).matches();
    }
}
