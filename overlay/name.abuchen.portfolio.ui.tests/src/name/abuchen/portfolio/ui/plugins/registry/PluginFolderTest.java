package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.Assert.assertThrows;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

import org.eclipse.core.runtime.preferences.InstanceScope;
import org.junit.After;
import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;
import org.osgi.service.prefs.BackingStoreException;
import org.osgi.service.prefs.Preferences;

@SuppressWarnings("nls")
public class PluginFolderTest
{
    private static final String NODE = PluginFolderTest.class.getName();

    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    /** not those of the application, which the other tests use */
    private Preferences settings;

    /** need not exist, like that of a build that was taken elsewhere */
    private Path ofBuild;

    @Before
    public void setUp()
    {
        settings = InstanceScope.INSTANCE.getNode(NODE);
        ofBuild = temporary.getRoot().toPath().resolve("gone").toAbsolutePath().normalize();
    }

    @After
    public void tearDown() throws BackingStoreException
    {
        settings.removeNode();
    }

    private Path folderWithList(String name) throws IOException
    {
        Path folder = temporary.newFolder(name).toPath().toAbsolutePath().normalize();
        Files.createDirectories(folder.resolve("plugins"));
        Files.writeString(folder.resolve("plugins/plugins.json"), "{}");
        return folder;
    }

    private Path current()
    {
        return PluginFolder.current(settings, ofBuild);
    }

    @Test
    public void testThatTheFolderOfTheBuildIsUsedUntilOneIsChosen() throws IOException
    {
        assertThat(current(), is(ofBuild));
        assertThat(PluginFolder.current(settings, null), is(nullValue()));

        Path other = folderWithList("other");
        PluginFolder.choose(other, settings, ofBuild);

        assertThat(current(), is(other));
        assertThat(PluginFolder.current(settings, null), is(other));
    }

    @Test
    public void testThatTheFolderOfThePluginsMeansTheOneAroundIt() throws IOException
    {
        Path other = folderWithList("other");
        PluginFolder.choose(other.resolve("plugins"), settings, ofBuild);

        assertThat(current(), is(other));
    }

    @Test
    public void testThatAFolderWithoutAListIsRefused() throws IOException
    {
        Path other = folderWithList("other");
        PluginFolder.choose(other, settings, ofBuild);

        Path empty = temporary.newFolder("empty").toPath();
        for (Path wrong : new Path[] { empty, empty.resolve("missing"), other.resolve("local") })
        {
            IOException error = assertThrows(IOException.class,
                            () -> PluginFolder.choose(wrong, settings, ofBuild));
            assertThat(error.getMessage(), containsString(wrong.toString()));
            assertThat(current(), is(other));
        }
    }

    /** A chosen folder would hide that the next build has another one. */
    @Test
    public void testThatTheFolderOfTheBuildIsNotKeptAsAChoice() throws IOException
    {
        Path build = folderWithList("build");
        PluginFolder.choose(folderWithList("other"), settings, build);
        PluginFolder.choose(build, settings, build);

        assertThat(settings.get(PluginFolder.SETTING, null), is(nullValue()));
        assertThat(PluginFolder.current(settings, build), is(build));
    }

    /** It can be deleted or be on a disk that is not there: the page says so, and nothing else is used instead. */
    @Test
    public void testThatAChosenFolderStaysWhenItIsGone() throws IOException
    {
        Path other = folderWithList("other");
        PluginFolder.choose(other, settings, ofBuild);
        Files.delete(other.resolve("plugins/plugins.json"));

        assertThat(current(), is(other));
    }
}
