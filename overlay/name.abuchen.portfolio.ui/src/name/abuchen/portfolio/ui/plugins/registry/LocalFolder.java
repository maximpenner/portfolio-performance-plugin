package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.attribute.BasicFileAttributes;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;

/**
 * Which files are in the "local" folder of the overlay. No file is opened for
 * it.
 *
 * @param path
 *            the folder
 * @param content
 *            null if the folder does not exist
 * @param isComplete
 *            false if there are more folders and files
 */
public record LocalFolder(Path path, Folder content, boolean isComplete)
{
    /**
     * @param folders
     *            in the order of the alphabet
     * @param files
     *            in the order of the alphabet
     * @param isReadable
     *            false if the folder cannot be read, or something in it
     * @param isTest
     *            true for a folder of "check.py", whose content is left out
     */
    public record Folder(String name, List<Folder> folders, List<File> files, boolean isReadable, boolean isTest)
    {
        public boolean isEmpty()
        {
            return folders.isEmpty() && files.isEmpty();
        }
    }

    /**
     * @param size
     *            in bytes
     */
    public record File(String name, long size, Instant changed)
    {
    }

    /** Looks into a folder and the folders in it, until it has found enough. */
    private static final class Finder
    {
        private final Path local;
        private int left = MAX_ENTRIES;
        private boolean isComplete = true;

        private Finder(Path local)
        {
            this.local = local;
        }

        private Folder look(Path path)
        {
            List<Folder> folders = new ArrayList<>();
            List<File> files = new ArrayList<>();
            boolean isReadable = true;

            for (Path entry : entries(path))
            {
                if (left == 0)
                {
                    isComplete = false;
                    break;
                }

                left--;

                try
                {
                    // a link is a file here: it could lead anywhere, also back to this folder
                    BasicFileAttributes attributes = Files.readAttributes(entry, BasicFileAttributes.class,
                                    LinkOption.NOFOLLOW_LINKS);
                    if (attributes.isDirectory())
                        folders.add(isTest(entry) ? testFolder(entry) : look(entry));
                    else
                        files.add(new File(nameOf(entry), attributes.size(),
                                        attributes.lastModifiedTime().toInstant()));
                }
                catch (IOException e)
                {
                    isReadable = false;
                }
            }

            return new Folder(nameOf(path), List.copyOf(folders), List.copyOf(files),
                            isReadable && Files.isReadable(path), false);
        }

        private boolean isTest(Path folder)
        {
            return folder.getParent().equals(local) && nameOf(folder).startsWith(TEST_FOLDER);
        }

        private static Folder testFolder(Path folder)
        {
            return new Folder(nameOf(folder), List.of(), List.of(), true, true);
        }

        /** @return nothing if the folder cannot be read */
        private static List<Path> entries(Path folder)
        {
            try (Stream<Path> entries = Files.list(folder))
            {
                return entries.sorted(Comparator.comparing(Finder::nameOf, String.CASE_INSENSITIVE_ORDER)).toList();
            }
            catch (IOException | UncheckedIOException e)
            {
                return List.of();
            }
        }

        private static String nameOf(Path path)
        {
            return path.getFileName().toString();
        }
    }

    /** folders and files: more of them cannot be overlooked, and the page has to be there at once */
    public static final int MAX_ENTRIES = 1000;

    /** how the name of a folder starts in which "check.py" of the overlay runs a copy of a plugin */
    private static final String TEST_FOLDER = "check-"; //$NON-NLS-1$

    /**
     * Looks into the folder; never fails.
     *
     * @return null if it is not known where the folder is
     */
    public static LocalFolder read()
    {
        Path plugins = PluginRegistry.folder();
        return plugins != null ? read(PluginRegistry.localFolder(plugins)) : null;
    }

    /* package */ static LocalFolder read(Path folder)
    {
        if (!Files.isDirectory(folder))
            return new LocalFolder(folder, null, true);

        Finder finder = new Finder(folder);
        Folder content = finder.look(folder);
        return new LocalFolder(folder, content, finder.isComplete);
    }
}
