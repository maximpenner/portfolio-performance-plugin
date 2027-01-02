package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.MessageFormat;
import java.util.Collections;

import org.osgi.service.prefs.Preferences;

import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * Where the data of the user is: the states and the files of the plugins, the
 * choice of the sidebar, and plugins that are not part of the overlay. It is
 * "local" in the folder of the plugins until the user chooses another one, which
 * can be anywhere and is kept in the settings of Portfolio Performance.
 */
@SuppressWarnings("nls")
public final class WorkspaceFolder
{
    private static final String LOCAL = "local";

    /** name of the setting; without it, "local" is used */
    /* package */ static final String SETTING = "plugins.workspace";

    private WorkspaceFolder()
    {
    }

    /**
     * @return the folder, which is made on first use; null if none was chosen
     *         and it is not known where the plugins are
     */
    public static Path current()
    {
        return current(PluginFolder.settings(), PluginFolder.current());
    }

    /* package */ static Path current(Preferences settings, Path pluginFolder)
    {
        Path chosen = PluginFolder.path(settings.get(SETTING, ""));
        return chosen != null || pluginFolder == null ? chosen : besides(pluginFolder);
    }

    /** @return the folder that is used with these plugins if none is chosen */
    /* package */ static Path besides(Path pluginFolder)
    {
        return pluginFolder.resolve(LOCAL);
    }

    /**
     * From now on, the data of the user is in this folder, also after the next
     * start. Nothing is copied.
     *
     * @throws IOException
     *             if the folder cannot be used or the choice cannot be kept;
     *             the folder used so far stays
     */
    public static void choose(Path folder) throws IOException
    {
        choose(folder, PluginFolder.settings(), PluginFolder.current());
    }

    /* package */ static void choose(Path folder, Preferences settings, Path pluginFolder) throws IOException
    {
        Path chosen = folder.toAbsolutePath().normalize();

        if (!Files.isDirectory(chosen) || !Files.isWritable(chosen))
            throw new IOException(MessageFormat.format(PluginMessages.ChangeWorkspaceNotWritable, chosen));

        // its list of plugins would count as that of the user, and the folder of the plugins is only read
        if (PluginFolder.hasShared(chosen) || pluginFolder != null
                        && (chosen.equals(pluginFolder) || chosen.startsWith(PluginFolder.pluginsOf(pluginFolder))))
            throw new IOException(MessageFormat.format(PluginMessages.ChangeWorkspaceIsPlugins, chosen));

        boolean isUsual = pluginFolder != null && chosen.equals(besides(pluginFolder));
        PluginFolder.keep(settings, Collections.singletonMap(SETTING, isUsual ? null : chosen.toString()));
    }
}
