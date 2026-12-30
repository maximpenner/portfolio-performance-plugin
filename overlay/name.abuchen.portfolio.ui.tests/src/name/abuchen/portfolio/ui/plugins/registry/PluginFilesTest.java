package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.is;
import static org.junit.Assert.assertThrows;
import static org.junit.Assume.assumeNoException;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import name.abuchen.portfolio.ui.plugins.registry.PluginFiles.Source;

@SuppressWarnings("nls")
public class PluginFilesTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    private Path plugin;

    private static void write(Path file, String content) throws IOException
    {
        Files.createDirectories(file.getParent());
        Files.writeString(file, content, StandardCharsets.UTF_8);
    }

    private static List<String> names(List<Source> files)
    {
        return files.stream().map(Source::name).toList();
    }

    @Before
    public void setUp() throws IOException
    {
        plugin = temporary.getRoot().toPath().resolve("javascript/plugin");
        write(plugin.resolve("plugin.js"), "main('\u00e4');");
        // of another plugin
        write(plugin.resolveSibling("other/other.js"), "other");
        write(plugin.resolveSibling("other/other.css"), "other");
    }

    @Test
    public void testPluginOfOneFile() throws IOException
    {
        PluginFiles files = PluginFiles.load(plugin.resolve("plugin.js"));

        assertThat(files.styles(), is(empty()));
        assertThat(files.scripts(), contains(new Source("plugin.js", "main('\u00e4');")));
    }

    @Test
    public void testEntryScriptIsLastAndTheOthersAreInOrder() throws IOException
    {
        // a name before and one after that of the entry script
        for (String name : new String[] { "zebra.js", "rendering/page.js", "calculating/deep/er.js", "a.js" })
            write(plugin.resolve(name), "content of " + name);
        write(plugin.resolve("rendering/page.css"), "page");
        write(plugin.resolve("base.css"), "base");

        PluginFiles files = PluginFiles.load(plugin.resolve("plugin.js"));

        assertThat(names(files.scripts()),
                        contains("a.js", "calculating/deep/er.js", "rendering/page.js", "zebra.js", "plugin.js"));
        assertThat(files.scripts().get(1).content(), is("content of calculating/deep/er.js"));
        assertThat(names(files.styles()), contains("base.css", "rendering/page.css"));
    }

    @Test
    public void testWhatIsNoPartOfThePageIsLeftOut() throws IOException
    {
        for (String name : new String[] { "tests/test.js", ".hidden/tool.js", ".hidden.js", "plugin_state.json",
                        "README.md", "notes.jsx" })
            write(plugin.resolve(name), name);
        // only the folder at the top holds the tests
        write(plugin.resolve("calculating/tests/used.js"), "used");

        assertThat(names(PluginFiles.load(plugin.resolve("plugin.js")).scripts()),
                        contains("calculating/tests/used.js", "plugin.js"));
    }

    @Test
    public void testLinkOutOfTheFolderIsNotFollowed() throws IOException
    {
        try
        {
            Files.createSymbolicLink(plugin.resolve("file.js"), plugin.resolveSibling("other/other.js"));
            Files.createSymbolicLink(plugin.resolve("folder"), plugin.resolveSibling("other"));
        }
        catch (IOException | UnsupportedOperationException e)
        {
            // Windows allows links only to some users
            assumeNoException(e);
        }

        PluginFiles files = PluginFiles.load(plugin.resolve("plugin.js"));

        assertThat(names(files.scripts()), contains("plugin.js"));
        assertThat(files.styles(), is(empty()));
    }

    @Test
    public void testMissingEntryScript()
    {
        assertThrows(IOException.class, () -> PluginFiles.load(plugin.resolve("missing.js")));
    }
}
