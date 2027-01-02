package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.MessageFormat;
import java.util.HashMap;
import java.util.Map;

import org.eclipse.core.runtime.preferences.InstanceScope;
import org.osgi.service.prefs.BackingStoreException;
import org.osgi.service.prefs.Preferences;

import name.abuchen.portfolio.ui.PortfolioPlugin;
import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * Where the plugins are: the folder of the overlay, with the list and the
 * plugins in its folder "plugins". It is only read; what the user enters is in
 * the {@link WorkspaceFolder}.
 * <p>
 * "apply.sh" writes the folder it was run from into the build. The application
 * can be used elsewhere, where that folder does not exist: the user can choose
 * another one, which is kept in the settings of Portfolio Performance.
 */
@SuppressWarnings("nls")
public final class PluginFolder
{
    /* package */ static final String PLUGINS = "plugins";

    /** the list of the plugins, in "plugins" */
    /* package */ static final String LIST = "plugins.json";

    /** written by apply.sh: one line with the absolute path of the folder */
    private static final String LOCATION = "plugins-folder.txt";

    /** name of the setting; without it, the folder of the build is used */
    /* package */ static final String SETTING = "plugins.folder";

    private PluginFolder()
    {
    }

    /**
     * @return the folder, which need not exist; null if none was chosen and the
     *         build does not know one
     */
    public static Path current()
    {
        return current(settings(), ofBuild());
    }

    /* package */ static Path current(Preferences settings, Path ofBuild)
    {
        Path chosen = path(settings.get(SETTING, ""));
        return chosen != null ? chosen : ofBuild;
    }

    /**
     * From now on, the plugins are read from this folder, also after the next
     * start. The workspace folder stays what it is, if it exists.
     *
     * @param folder
     *            the folder, or its folder "plugins"
     * @throws IOException
     *             if the folder cannot be used or the choice cannot be kept;
     *             the folder used so far stays
     */
    public static void choose(Path folder) throws IOException
    {
        choose(folder, settings(), ofBuild());
    }

    /* package */ static void choose(Path folder, Preferences settings, Path ofBuild) throws IOException
    {
        Path chosen = withList(folder.toAbsolutePath().normalize());
        Path workspace = WorkspaceFolder.current(settings, current(settings, ofBuild));
        if (chosen.equals(workspace))
            throw new IOException(MessageFormat.format(PluginMessages.ChangeFolderIsWorkspace, chosen));

        Map<String, String> changes = new HashMap<>();
        // the folder of the build is no choice: the next build may have another one
        changes.put(SETTING, chosen.equals(ofBuild) ? null : chosen.toString());

        // the data of the user does not move with the plugins
        if (workspace != null && Files.isDirectory(workspace) && !workspace.equals(WorkspaceFolder.besides(chosen)))
            changes.put(WorkspaceFolder.SETTING, workspace.toString());

        keep(settings, changes);
    }

    /**
     * Keeps all of these settings or none.
     *
     * @param changes
     *            the values by the names of the settings; null removes one
     */
    /* package */ static void keep(Preferences settings, Map<String, String> changes) throws IOException
    {
        Map<String, String> before = new HashMap<>();
        changes.keySet().forEach(name -> before.put(name, settings.get(name, null)));

        try
        {
            changes.forEach((name, value) -> put(settings, name, value));
            settings.flush();
        }
        catch (BackingStoreException e)
        {
            before.forEach((name, value) -> put(settings, name, value));
            throw new IOException(e.getMessage(), e);
        }
    }

    private static void put(Preferences settings, String name, String value)
    {
        if (value != null)
            settings.put(name, value);
        else
            settings.remove(name);
    }

    /** @return the folder in this one that has the list and the plugins */
    /* package */ static Path pluginsOf(Path folder)
    {
        return folder.resolve(PLUGINS);
    }

    /** @return true if the folder has what the plugins share, which only a folder of the overlay has */
    /* package */ static boolean hasShared(Path folder)
    {
        return Files.isDirectory(pluginsOf(folder).resolve("shared"));
    }

    private static Path withList(Path folder) throws IOException
    {
        if (Files.isRegularFile(pluginsOf(folder).resolve(LIST)))
            return folder;

        // one folder too deep
        if (folder.endsWith(PLUGINS) && Files.isRegularFile(folder.resolve(LIST)))
            return folder.getParent();

        throw new IOException(MessageFormat.format(PluginMessages.ChangeFolderNoList, folder, PLUGINS + "/" + LIST));
    }

    /* package */ static Preferences settings()
    {
        return InstanceScope.INSTANCE.getNode(PortfolioPlugin.PLUGIN_ID);
    }

    private static Path ofBuild()
    {
        try (InputStream stream = PluginFolder.class.getResourceAsStream(LOCATION))
        {
            return stream != null ? path(new String(stream.readAllBytes(), StandardCharsets.UTF_8)) : null;
        }
        catch (IOException e)
        {
            PortfolioPlugin.log(e);
            return null;
        }
    }

    /** @return null if the text is empty or no path on this system */
    /* package */ static Path path(String text)
    {
        try
        {
            return text.isBlank() ? null : Path.of(text.strip()).normalize();
        }
        catch (RuntimeException e)
        {
            PortfolioPlugin.log(e);
            return null;
        }
    }
}
