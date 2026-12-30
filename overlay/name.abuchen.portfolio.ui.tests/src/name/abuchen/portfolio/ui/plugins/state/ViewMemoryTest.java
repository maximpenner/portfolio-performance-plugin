package name.abuchen.portfolio.ui.plugins.state;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.junit.Assert.assertThrows;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class ViewMemoryTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    /** stands for an open file */
    private Object file;

    private Path script;

    @Before
    public void setUp()
    {
        file = new Object();
        script = folder.getRoot().toPath().resolve("example.py");
    }

    @Test
    public void testNothingKeptYet()
    {
        assertThat(ViewMemory.read(file, script), is("null"));
        assertThat(ViewMemory.asScript(file, script),
                        is("<script>window.ppView=null;ppFrame.offer('ppSaveView',102400);</script>"));
    }

    @Test
    public void testKeptViewIsReadAgain()
    {
        ViewMemory.write(file, script, "{ \"tabs\": { \"0\": 2 } }");

        assertThat(ViewMemory.read(file, script), is("{\"tabs\":{\"0\":2}}"));
        assertThat(ViewMemory.asScript(file, script), is("<script>window.ppView={\"tabs\":{\"0\":2}};"
                        + "ppFrame.offer('ppSaveView',102400);</script>"));

        ViewMemory.write(file, script, "{}");
        assertThat(ViewMemory.read(file, script), is("{}"));
    }

    @Test
    public void testEveryFileAndEveryPluginHasItsOwnView()
    {
        Object otherFile = new Object();
        Path otherScript = folder.getRoot().toPath().resolve("other.py");

        ViewMemory.write(file, script, "1");
        ViewMemory.write(file, otherScript, "2");
        ViewMemory.write(otherFile, script, "3");

        assertThat(ViewMemory.read(file, script), is("1"));
        assertThat(ViewMemory.read(file, otherScript), is("2"));
        assertThat(ViewMemory.read(otherFile, script), is("3"));
        assertThat(ViewMemory.read(otherFile, otherScript), is("null"));
    }

    @Test
    public void testForgottenViewIsGone()
    {
        Path otherScript = folder.getRoot().toPath().resolve("other.py");
        ViewMemory.write(file, script, "1");
        ViewMemory.write(file, otherScript, "2");

        ViewMemory.forget(file, script);

        assertThat(ViewMemory.read(file, script), is("null"));
        assertThat(ViewMemory.read(file, otherScript), is("2"));

        // nothing kept: nothing happens
        ViewMemory.forget(file, script);
        ViewMemory.forget(new Object(), script);
    }

    @Test
    public void testTextThatIsNoJsonIsNotKept()
    {
        ViewMemory.write(file, script, "{\"a\":1}");

        assertThrows(IllegalArgumentException.class, () -> ViewMemory.write(file, script, "{ no json"));
        assertThrows(IllegalArgumentException.class, () -> ViewMemory.write(file, script, null));
        assertThrows(IllegalArgumentException.class,
                        () -> ViewMemory.write(file, script, "\"" + "x".repeat(ViewMemory.MAX_CHARS) + "\""));

        assertThat(ViewMemory.read(file, script), is("{\"a\":1}"));
    }

    @Test
    public void testViewCannotEndTheScriptElement()
    {
        ViewMemory.write(file, script, "{\"note\":\"</script><b>\"}");

        String element = ViewMemory.asScript(file, script);
        assertThat(element.substring(0, element.length() - "</script>".length()), not(containsString("</")));
        assertThat(element, containsString("\\u003c/script\\u003e"));
    }

    @Test
    public void testNothingIsWritten() throws IOException
    {
        ViewMemory.write(file, script, "{\"a\":1}");
        ViewMemory.forget(file, script);

        // unlike the state of a plugin, which is a file next to the script
        try (Stream<Path> files = Files.list(folder.getRoot().toPath()))
        {
            assertThat(files.count(), is(0L));
        }
    }
}
