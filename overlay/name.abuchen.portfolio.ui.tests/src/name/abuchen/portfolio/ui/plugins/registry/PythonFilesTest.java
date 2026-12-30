package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsInAnyOrder;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.junit.Assert.assertThrows;
import static org.junit.Assume.assumeNoException;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class PythonFilesTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    private Path plugins;
    private Path script;

    private void write(String name) throws IOException
    {
        Path file = plugins.resolve(name);
        Files.createDirectories(file.getParent());
        Files.writeString(file, "content of " + name, StandardCharsets.UTF_8);
    }

    @Before
    public void setUp() throws IOException
    {
        plugins = temporary.getRoot().toPath().resolve("plugins");
        script = plugins.resolve("python/example/example.py");

        for (String name : new String[] { "plugins.json", "python/example/example.py",
                        "python/example/rendering/page.css", "python/example/tests/test_example.py",
                        "python/example/__pycache__/example.pyc", "python/example/parse/__pycache__/a.pyc",
                        "python/other/other.py", "shared/version.json", "shared/python/render/page.py",
                        "shared/python/tests/test_page.py", "shared/web/vendor/chart.js",
                        "shared/javascript/render/page.js", "shared/testing/run_scripts.js" })
            write(name);
        Files.createDirectories(plugins.resolveSibling("local/example/state"));
        Files.writeString(plugins.resolveSibling("local/example/state/state.json"), "{}");
    }

    @Test
    public void testSelfContainedPluginSeesItsOwnFilesOnly() throws IOException
    {
        PythonFiles files = PythonFiles.load(script, null);

        assertThat(files.own().keySet(), containsInAnyOrder("/plugins/python/example/example.py",
                        "/plugins/python/example/rendering/page.css"));
        assertThat(files.shared().isEmpty(), is(true));
        assertThat(files.script(), is("/plugins/python/example/example.py"));
        assertThat(files.modules(), is(""));
        assertThat(files.output(), is("/local/example/output"));
        assertThat(new String(files.own().get(files.script()), StandardCharsets.UTF_8),
                        is("content of python/example/example.py"));
    }

    @Test
    public void testPluginThatUsesTheSharedFiles() throws IOException
    {
        PythonFiles files = PythonFiles.load(script, plugins);

        assertThat(files.own().keySet(), containsInAnyOrder("/plugins/python/example/example.py",
                        "/plugins/python/example/rendering/page.css"));
        assertThat(files.shared().keySet(), containsInAnyOrder("/plugins/shared/python/render/page.py",
                        "/plugins/shared/web/vendor/chart.js"));
        assertThat(files.modules(), is("/plugins/shared/python"));
    }

    @Test
    public void testPluginOfAnotherFolderFindsTheSame() throws IOException
    {
        Path other = plugins.resolveSibling("local/plugins/example/example.py");
        Files.createDirectories(other.getParent());
        Files.writeString(other, "x");

        PythonFiles files = PythonFiles.load(other, plugins);

        assertThat(files.script(), is("/plugins/python/example/example.py"));
        assertThat(files.output(), is("/local/example/output"));
    }

    @Test
    public void testLinkIsNotFollowed() throws IOException
    {
        Path secret = temporary.newFile("secret.txt").toPath();

        try
        {
            Files.createSymbolicLink(script.resolveSibling("data.txt"), secret);
            Files.createSymbolicLink(script.resolveSibling("folder"), secret.getParent());
        }
        catch (IOException | UnsupportedOperationException e)
        {
            // Windows allows links only to some users
            assumeNoException(e);
        }

        assertThat(PythonFiles.load(script, null).own().size(), is(2));
    }

    @Test
    public void testMissingScript()
    {
        for (String name : new String[] { "python/example/missing.py", "python/missing/missing.py" })
        {
            IOException error = assertThrows(name, IOException.class,
                            () -> PythonFiles.load(plugins.resolve(name), null));
            assertThat(error.getMessage(), containsString("missing.py"));
        }
    }
}
