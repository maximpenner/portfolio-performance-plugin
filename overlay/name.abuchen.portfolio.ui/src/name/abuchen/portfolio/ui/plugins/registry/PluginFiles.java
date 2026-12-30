package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;
import java.util.stream.StreamSupport;

/**
 * The files of a plugin that runs inside the page: every style sheet and
 * every script of its folder, however deep. Nothing outside the folder is
 * read, so a plugin cannot come to depend on the files of another one.
 *
 * @param styles
 *            the style sheets, by their path
 * @param scripts
 *            the scripts, by their path; the entry script is the last one, so
 *            that it finds what the others define
 */
@SuppressWarnings("nls")
public record PluginFiles(List<Source> styles, List<Source> scripts)
{
    /**
     * @param name
     *            path below the folder of the plugin, with "/" on every system
     */
    public record Source(String name, String content)
    {
    }

    /** tests are not needed to run a plugin */
    private static final String TESTS = "tests";

    /** what Python leaves in a folder when it is run there */
    private static final String PYTHON_CACHE = "__pycache__";

    /**
     * @param script
     *            the entry script; its folder is the folder of the plugin
     */
    public static PluginFiles load(Path script) throws IOException
    {
        Path folder = script.toAbsolutePath().getParent();
        Path entry = folder.relativize(script.toAbsolutePath());

        List<Source> styles = new ArrayList<>();
        List<Source> scripts = new ArrayList<>();

        for (Path file : of(folder))
        {
            if (file.equals(entry))
                continue;

            String name = nameOf(file);
            if (name.endsWith(".css"))
                styles.add(read(folder, file));
            else if (name.endsWith(".js"))
                scripts.add(read(folder, file));
        }

        scripts.add(read(folder, entry));

        return new PluginFiles(List.copyOf(styles), List.copyOf(scripts));
    }

    /**
     * @return the files of a folder with scripts, however deep, relative to
     *         it and by their path, so that the order does not depend on the
     *         system; without tests, hidden files and links
     */
    /* package */ static List<Path> of(Path folder) throws IOException
    {
        // a link could lead out of the folder
        try (Stream<Path> content = Files.walk(folder))
        {
            return content.filter(file -> Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS)) //
                            .map(folder::relativize) //
                            .filter(PluginFiles::isPartOfPlugin) //
                            .sorted(Comparator.comparing(PluginFiles::nameOf)).toList();
        }
    }

    private static boolean isPartOfPlugin(Path file)
    {
        return !file.startsWith(TESTS) && StreamSupport.stream(file.spliterator(), false).map(PluginFiles::nameOf)
                        .noneMatch(part -> part.startsWith(".") || part.equals(PYTHON_CACHE));
    }

    /** @return the path with "/" on every system */
    /* package */ static String nameOf(Path file)
    {
        return file.toString().replace(file.getFileSystem().getSeparator(), "/");
    }

    private static Source read(Path folder, Path file) throws IOException
    {
        return new Source(nameOf(file), Files.readString(folder.resolve(file), StandardCharsets.UTF_8));
    }
}
