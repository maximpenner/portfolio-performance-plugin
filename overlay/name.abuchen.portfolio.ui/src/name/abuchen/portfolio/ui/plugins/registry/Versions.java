package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Path;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.util.Properties;

import org.osgi.framework.Version;

import name.abuchen.portfolio.ui.PortfolioPlugin;

/**
 * Which versions work together: Portfolio Performance, the plugin system it was
 * patched with, and the files the plugins share, which are a part of that
 * system. "apply.sh" writes the version of the system and the two commits into a
 * file next to this class, so they are those of this build. The shared files are
 * not part of the build and can be newer.
 *
 * @param application
 *            the version of Portfolio Performance
 * @param applicationCommit
 *            the commit that was patched; null if unknown
 * @param overlay
 *            the version of the plugin system; null if unknown
 * @param overlayCommit
 *            the commit of the plugin system; null if unknown, for example
 *            because its folder is no checkout
 * @param shared
 *            the version of the "shared" folder; null if it cannot be read
 */
@SuppressWarnings("nls")
public record Versions(String application, Commit applicationCommit, String overlay, Commit overlayCommit,
                String shared)
{
    /**
     * @param time
     *            when it was committed; null if unknown
     * @param link
     *            the page of the commit on the internet; null if unknown
     * @param isChanged
     *            true if files were used that differ from the commit
     */
    public record Commit(String hash, OffsetDateTime time, String link, boolean isChanged)
    {
        /** @return the commit recorded under this name; null if there is none */
        private static Commit of(Properties commits, String name)
        {
            String hash = commits.getProperty(name + ".commit", "");
            if (hash.isBlank())
                return null;

            String link = commits.getProperty(name + ".link", "");
            return new Commit(hash, time(commits.getProperty(name + ".time", "")), link.isBlank() ? null : link,
                            Boolean.parseBoolean(commits.getProperty(name + ".changed")));
        }

        private static OffsetDateTime time(String text)
        {
            try
            {
                return OffsetDateTime.parse(text);
            }
            catch (DateTimeParseException e)
            {
                return null;
            }
        }
    }

    /** written by apply.sh */
    private static final String COMMITS = "commits.properties";

    /** Reads the versions; never fails, what is not known is missing. */
    public static Versions read()
    {
        Properties commits = new Properties();

        try (InputStream stream = Versions.class.getResourceAsStream(COMMITS))
        {
            if (stream != null)
                commits.load(stream);
        }
        catch (IOException | IllegalArgumentException e)
        {
            PortfolioPlugin.log(e);
        }

        // without the fourth part, which stands for a day that has nothing to do with the build
        Version version = PortfolioPlugin.getDefault().getBundle().getVersion();
        String application = version.getMajor() + "." + version.getMinor() + "." + version.getMicro();

        return of(application, commits, PluginRegistry.folder());
    }

    /**
     * @param pluginsFolder
     *            the "plugins" folder of the overlay; null if unknown
     */
    /* package */ static Versions of(String application, Properties commits, Path pluginsFolder)
    {
        String overlay = commits.getProperty("overlay.version", "");
        return new Versions(application, Commit.of(commits, "application"), overlay.isBlank() ? null : overlay,
                        Commit.of(commits, "overlay"), shared(pluginsFolder));
    }

    private static String shared(Path pluginsFolder)
    {
        try
        {
            return pluginsFolder != null ? VersionNumber.ofShared(pluginsFolder).toString() : null;
        }
        catch (InvalidEntry e)
        {
            // every plugin that needs the folder is left out, with the reason
            return null;
        }
    }
}
