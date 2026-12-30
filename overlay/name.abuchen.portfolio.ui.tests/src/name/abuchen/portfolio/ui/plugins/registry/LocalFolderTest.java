package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.Assume.assumeNoException;
import static org.junit.Assume.assumeTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.FileTime;
import java.time.Instant;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import name.abuchen.portfolio.ui.plugins.registry.LocalFolder.File;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder.Folder;

@SuppressWarnings("nls")
public class LocalFolderTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    private Path folder;

    @Before
    public void setUp()
    {
        folder = temporary.getRoot().toPath().resolve("local");
    }

    private Path write(String name, String content) throws IOException
    {
        Path file = folder.resolve(name);
        Files.createDirectories(file.getParent());
        return Files.writeString(file, content);
    }

    /** a folder in one line; "?" for one that cannot be read, "!" for one of a test */
    private static String line(Folder folder)
    {
        String marks = (folder.isReadable() ? "" : "?") + (folder.isTest() ? "!" : "");
        return folder.name() + marks + Stream
                        .concat(folder.folders().stream().map(LocalFolderTest::line),
                                        folder.files().stream().map(File::name))
                        .collect(Collectors.joining(" ", "(", ")"));
    }

    private static void link(Path link, Path target)
    {
        try
        {
            Files.createSymbolicLink(link, target);
        }
        catch (IOException | UnsupportedOperationException e)
        {
            // Windows allows it to few users
            assumeNoException(e);
        }
    }

    @Test
    public void testTreeHasEveryFolderAndFileInTheOrderOfTheAlphabet() throws IOException
    {
        write("sidebar.json", "{}");
        write("Notes.txt", "");
        write("Zero/output/b.txt", "");
        write("Zero/output/A.txt", "");
        write("example/state/state.json", "12345");
        Files.createDirectories(folder.resolve("empty"));

        LocalFolder local = LocalFolder.read(folder);

        assertThat(local.path(), is(folder));
        assertThat(line(local.content()), is("local(empty() example(state(state.json)) "
                        + "Zero(output(A.txt b.txt)) Notes.txt sidebar.json)"));
        assertThat(local.isComplete(), is(true));
    }

    @Test
    public void testFileHasItsSizeAndTime() throws IOException
    {
        Instant changed = Instant.parse("2026-12-26T10:20:50Z");
        Files.setLastModifiedTime(write("state.json", "12345"), FileTime.from(changed));

        assertThat(LocalFolder.read(folder).content().files().get(0), is(new File("state.json", 5, changed)));
    }

    /** The view shows the files again only if the two are not the same. */
    @Test
    public void testReadAgainIsTheSameUntilSomethingChanges() throws IOException
    {
        write("example/state/state.json", "{}");
        LocalFolder before = LocalFolder.read(folder);
        assertThat(LocalFolder.read(folder), is(before));

        write("example/state/state.json", "{ }");
        assertThat(LocalFolder.read(folder).equals(before), is(false));
    }

    @Test
    public void testFolderThatDoesNotExistHasNoContentAndIsNotMade()
    {
        LocalFolder local = LocalFolder.read(folder);

        assertThat(local.content(), is(nullValue()));
        assertThat(local.isComplete(), is(true));
        assertThat(Files.exists(folder), is(false));
    }

    @Test
    public void testTreeEndsAtTheLimit() throws IOException
    {
        // the folder is one of them
        for (int number = 1; number < LocalFolder.MAX_ENTRIES; number++)
            write("many/" + number, "");
        assertThat(LocalFolder.read(folder).isComplete(), is(true));

        write("many/more", "");
        LocalFolder local = LocalFolder.read(folder);

        assertThat(local.content().folders().get(0).files().size(), is(LocalFolder.MAX_ENTRIES - 1));
        assertThat(local.isComplete(), is(false));
    }

    /** The folder of "check.py" holds a copy of a plugin, not the one that is used. */
    @Test
    public void testContentOfATestFolderIsLeftOut() throws IOException
    {
        write("check-ab12_c/plugins/python/example/example.py", "");
        write("checklist/state/state.json", "{}");
        write("example/check-1/state.json", "{}");
        write("check-list.txt", "");

        assertThat(line(LocalFolder.read(folder).content()), is("local(check-ab12_c!() "
                        + "checklist(state(state.json)) example(check-1(state.json)) check-list.txt)"));
    }

    /** Hundreds of copies would otherwise leave no place for the files of the plugins. */
    @Test
    public void testTestFolderCountsOnceForTheLimit() throws IOException
    {
        for (int number = 0; number < LocalFolder.MAX_ENTRIES; number++)
            write("check-ab12/" + number, "");
        write("example/state.json", "{}");

        LocalFolder local = LocalFolder.read(folder);
        assertThat(line(local.content()), is("local(check-ab12!() example(state.json))"));
        assertThat(local.isComplete(), is(true));
    }

    /** Otherwise files from anywhere would be listed, or the search would never end. */
    @Test
    public void testLinkInTheFolderIsNotFollowed() throws IOException
    {
        Files.writeString(temporary.newFolder("elsewhere").toPath().resolve("private.txt"), "");
        write("sidebar.json", "{}");
        link(folder.resolve("link"), temporary.getRoot().toPath().resolve("elsewhere"));

        assertThat(line(LocalFolder.read(folder).content()), is("local(link sidebar.json)"));
    }

    @Test
    public void testFolderItselfCanBeALink() throws IOException
    {
        write("sidebar.json", "{}");
        Path link = temporary.getRoot().toPath().resolve("link");
        link(link, folder);

        assertThat(line(LocalFolder.read(link).content()), is("link(sidebar.json)"));
    }

    @Test
    public void testFolderThatCannotBeReadIsMarkedAndTheOthersAreListed() throws IOException
    {
        write("closed/state.json", "{}");
        write("open/state.json", "{}");
        write("half/state.json", "{}");
        java.io.File closed = folder.resolve("closed").toFile();
        java.io.File half = folder.resolve("half").toFile();

        // not on every system, and an administrator can read it nevertheless
        assumeTrue(closed.setReadable(false) && !Files.isReadable(closed.toPath()));
        // its files have names, but nothing else can be known about them
        assumeTrue(half.setExecutable(false));
        try
        {
            assertThat(line(LocalFolder.read(folder).content()), is("local(closed?() half?() open(state.json))"));
        }
        finally
        {
            closed.setReadable(true);
            half.setExecutable(true);
        }
    }
}
