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
public class WorkspaceFolderTest
{
    private static final String NODE = WorkspaceFolderTest.class.getName();

    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    /** not those of the application, which the other tests use */
    private Preferences settings;

    private Path root;

    /** the folder of the build, with a list of plugins */
    private Path build;

    @Before
    public void setUp() throws IOException
    {
        settings = InstanceScope.INSTANCE.getNode(NODE);
        root = temporary.getRoot().toPath().toAbsolutePath().normalize();
        build = overlay("build");
    }

    @After
    public void tearDown() throws BackingStoreException
    {
        settings.removeNode();
    }

    private Path overlay(String name) throws IOException
    {
        Path folder = root.resolve(name);
        Files.createDirectories(folder.resolve("plugins/shared"));
        Files.writeString(folder.resolve("plugins/plugins.json"), "{}");
        return folder;
    }

    private Path folder(String name) throws IOException
    {
        return Files.createDirectories(root.resolve(name));
    }

    private Path plugins()
    {
        return PluginFolder.current(settings, build);
    }

    private Path workspace()
    {
        return WorkspaceFolder.current(settings, plugins());
    }

    @Test
    public void testThatItIsInTheFolderOfThePluginsUntilOneIsChosen() throws IOException
    {
        assertThat(workspace(), is(build.resolve("local")));
        assertThat(WorkspaceFolder.current(settings, null), is(nullValue()));

        Path data = folder("data");
        WorkspaceFolder.choose(data, settings, build);

        assertThat(workspace(), is(data));
        assertThat(WorkspaceFolder.current(settings, null), is(data));
        assertThat(plugins(), is(build));
    }

    @Test
    public void testThatOtherPluginsLeaveTheDataWhereItIs() throws IOException
    {
        Path used = folder("build/local");
        Path other = overlay("other");
        folder("other/local");
        PluginFolder.choose(other, settings, build);

        assertThat(plugins(), is(other));
        assertThat(workspace(), is(used));

        // and so does a folder that was chosen, also if its disk is not there now
        Path data = folder("data");
        WorkspaceFolder.choose(data, settings, other);
        Files.delete(data);
        PluginFolder.choose(build, settings, build);

        assertThat(plugins(), is(build));
        assertThat(workspace(), is(data));
    }

    /** As after the application was copied to another computer. */
    @Test
    public void testThatAFolderThatNeverExistedIsNotKept() throws IOException
    {
        Path other = overlay("other");
        PluginFolder.choose(other, settings, root.resolve("gone"));

        assertThat(WorkspaceFolder.current(settings, other), is(other.resolve("local")));
    }

    @Test
    public void testThatTheUsualFolderIsNotKeptAsAChoice() throws IOException
    {
        WorkspaceFolder.choose(folder("data"), settings, build);
        WorkspaceFolder.choose(folder("build/local"), settings, build);

        assertThat(settings.get(WorkspaceFolder.SETTING, null), is(nullValue()));
    }

    @Test
    public void testThatAFolderOfPluginsIsRefused() throws IOException
    {
        Path other = overlay("other");
        for (Path wrong : new Path[] { build, build.resolve("plugins"), build.resolve("plugins/shared"), other,
                        root.resolve("missing") })
        {
            IOException error = assertThrows(IOException.class,
                            () -> WorkspaceFolder.choose(wrong, settings, build));
            assertThat(error.getMessage(), containsString(wrong.toString()));
            assertThat(workspace(), is(build.resolve("local")));
        }
    }

    /** It can have a list as well, of the plugins of the user. */
    @Test
    public void testThatTheWorkspaceFolderIsNoFolderOfPlugins() throws IOException
    {
        Path data = folder("data");
        Files.createDirectories(data.resolve("plugins"));
        Files.writeString(data.resolve("plugins/plugins.json"), "{}");
        WorkspaceFolder.choose(data, settings, build);

        assertThrows(IOException.class, () -> PluginFolder.choose(data, settings, build));
        assertThat(plugins(), is(build));
    }
}
