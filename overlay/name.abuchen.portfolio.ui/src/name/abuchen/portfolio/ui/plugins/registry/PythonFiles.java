package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.MessageFormat;
import java.util.LinkedHashMap;
import java.util.Map;

import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * All a Python plugin sees of the disk: copies of its own files and, if it
 * uses them, of the shared ones. They are where they are in the overlay, below
 * a folder that stands for the overlay, so a plugin finds the shared files
 * from its own path. A plugin that is not part of the overlay finds the same.
 *
 * @param script
 *            path of the entry script
 * @param modules
 *            the folder in which the plugin finds the shared modules; empty if
 *            it does not use them
 * @param output
 *            the folder whose files are kept after the run, see
 *            {@link name.abuchen.portfolio.ui.plugins.state.PluginOutput}
 * @param own
 *            the files of the plugin by their path
 * @param shared
 *            the shared files by their path; empty if the plugin does not use
 *            them
 */
@SuppressWarnings("nls")
public record PythonFiles(String script, String modules, String output, Map<String, byte[]> own,
                Map<String, byte[]> shared)
{
    private static final String PLUGINS = "/plugins/";

    private static final String SHARED = "shared/";

    /** the modules, and the graphical elements, which the modules read as files */
    private static final String MODULES = SHARED + "python";
    private static final String WEB = SHARED + "web";

    /** where a plugin finds the shared modules */
    public static final String SHARED_MODULES = PLUGINS + MODULES;

    /**
     * @param script
     *            the entry script; its folder is the folder of the plugin
     * @param pluginsFolder
     *            the "plugins" folder of the overlay; null if the plugin does
     *            not use the shared files
     * @throws IOException
     *             if the script does not exist, or a file cannot be read
     */
    public static PythonFiles load(Path script, Path pluginsFolder) throws IOException
    {
        Path folder = script.toAbsolutePath().getParent();
        if (!Files.isDirectory(folder))
            throw new IOException(MessageFormat.format(PluginMessages.ErrorScriptNotFound, script));

        String name = folder.getFileName().toString();
        String path = PLUGINS + "python/" + name;

        Map<String, byte[]> own = new LinkedHashMap<>();
        add(own, path, folder);

        String entry = path + "/" + script.getFileName();
        if (!own.containsKey(entry))
            throw new IOException(MessageFormat.format(PluginMessages.ErrorScriptNotFound, script));

        return new PythonFiles(entry, pluginsFolder != null ? SHARED_MODULES : "", "/local/" + name + "/output", own,
                        pluginsFolder != null ? loadShared(pluginsFolder) : Map.of());
    }

    /**
     * @param pluginsFolder
     *            the "plugins" folder of the overlay
     * @return the shared files by their path
     */
    public static Map<String, byte[]> loadShared(Path pluginsFolder) throws IOException
    {
        Map<String, byte[]> shared = new LinkedHashMap<>();
        add(shared, SHARED_MODULES, pluginsFolder.resolve(MODULES));
        add(shared, PLUGINS + WEB, pluginsFolder.resolve(WEB));
        return shared;
    }

    private static void add(Map<String, byte[]> content, String path, Path folder) throws IOException
    {
        for (Path file : PluginFiles.of(folder))
            content.put(path + "/" + PluginFiles.nameOf(file), Files.readAllBytes(folder.resolve(file)));
    }
}
