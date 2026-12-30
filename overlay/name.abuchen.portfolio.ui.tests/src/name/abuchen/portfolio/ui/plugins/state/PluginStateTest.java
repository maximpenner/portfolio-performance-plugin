package name.abuchen.portfolio.ui.plugins.state;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.Assert.assertThrows;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class PluginStateTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private Path file;

    @Before
    public void setUp()
    {
        // its folders do not exist until something is kept
        file = PluginState.fileOf(folder.getRoot().toPath().resolve("local"), "example");
    }

    /** as the first page of the plugin does it */
    private void write(String json) throws IOException
    {
        PluginState.write(file, PluginState.read(file), json);
    }

    @Test
    public void testNothingKeptYet()
    {
        assertThat(PluginState.read(file), is("null"));
        assertThat(PluginState.asScript(PluginState.read(file)),
                        is("<script>window.ppState=null;ppFrame.offer('ppSaveState',1048576);</script>"));
        assertThat(PluginState.value(file).isJsonNull(), is(true));
    }

    @Test
    public void testKeptStateIsHandedToTheScriptAsJson() throws IOException
    {
        write("{ \"orders\": { \"2024\": 801.5 } }");

        assertThat(PluginState.value(file).getAsJsonObject().getAsJsonObject("orders").get("2024")
                        .getAsBigDecimal().toPlainString(), is("801.5"));
    }

    @Test
    public void testWrittenStateIsReadAgain() throws IOException
    {
        write("{ \"orders\": { \"2024\": 801.5 }, \"name\": \"äöü €\" }");

        assertThat(file, is(folder.getRoot().toPath().resolve("local/example/state/state.json")));
        assertThat(PluginState.read(file), is("{\"orders\":{\"2024\":801.5},\"name\":\"äöü €\"}"));

        // the file is written for people as well: one value per line
        assertThat(Files.readString(file, StandardCharsets.UTF_8),
                        containsString("{\n  \"orders\": {\n    \"2024\": 801.5\n  },"));

        write("[1,2]");
        assertThat(PluginState.read(file), is("[1,2]"));
        assertThat(file.getParent().toFile().list(), is(new String[] { "state.json" }));
    }

    @Test
    public void testFileIsShownToPeopleAsItIs() throws IOException
    {
        assertThat(PluginState.text(file), is(nullValue()));

        // the signs a page finds escaped are readable in the file, and the page finds the same as before
        write("{\"name\":\"<S&P's> = äöü\"}");
        assertThat(PluginState.text(file), is("{\n  \"name\": \"<S&P's> = äöü\"\n}\n"));
        assertThat(PluginState.read(file),
                        is("{\"name\":\"\\u003cS\\u0026P\\u0027s\\u003e \\u003d äöü\"}"));

        // a broken one as well: neither JSON nor text
        Files.write(file, new byte[] { '{', ' ', (byte) 0xFF });
        assertThat(PluginState.text(file), is("{ \uFFFD"));
    }

    @Test
    public void testTwoPagesDoNotUndoWhatTheOtherOneKept() throws IOException
    {
        // both were made before anything was kept
        String one = PluginState.write(file, "null", "{\"one\":1}");
        String two = PluginState.write(file, "null", "{\"two\":2}");
        assertThat(PluginState.read(file), is("{\"one\":1,\"two\":2}"));

        // each goes on from what it knows itself
        PluginState.write(file, one, "{\"one\":3}");
        PluginState.write(file, two, "{}");
        assertThat(PluginState.read(file), is("{\"one\":3}"));
    }

    @Test
    public void testLongStateIsReadAgain() throws IOException
    {
        // with one value per line, it would be longer than a state may be
        String figures = "[" + "1,".repeat(400_000) + "1]";
        write(figures);
        assertThat(PluginState.read(file), is(figures));

        // indents would make hundreds of megabytes of it
        String nested = "[".repeat(200) + "1,".repeat(400_000) + "1" + "]".repeat(200);
        write(nested);
        assertThat(PluginState.read(file), is(nested));
        assertThat(Files.size(file) <= PluginState.MAX_CHARS + 1L, is(true));
    }

    @Test
    public void testStateThatCouldNotBeReadAgainIsNotKept() throws IOException
    {
        write("{\"a\":1}");

        // a page finds each of these signs as six
        assertThrows(IllegalArgumentException.class,
                        () -> write("\"" + "<".repeat(PluginState.MAX_CHARS / 2) + "\""));

        assertThat(PluginState.read(file), is("{\"a\":1}"));
    }

    @Test
    public void testDeletedStateIsGone() throws IOException
    {
        write("{\"a\":1}");

        PluginState.delete(file);

        assertThat(Files.exists(file), is(false));
        assertThat(PluginState.read(file), is("null"));

        // nothing kept: nothing happens
        PluginState.delete(file);
    }

    @Test
    public void testTextThatIsNoJsonIsNotKept() throws IOException
    {
        write("{\"a\":1}");

        assertThrows(IllegalArgumentException.class, () -> write("{ no json"));
        assertThrows(IllegalArgumentException.class, () -> write(null));
        assertThrows(IllegalArgumentException.class,
                        () -> write("\"" + "x".repeat(PluginState.MAX_CHARS) + "\""));

        assertThat(PluginState.read(file), is("{\"a\":1}"));
    }

    @Test
    public void testBrokenFileCountsAsNothingKept() throws IOException
    {
        Files.createDirectories(file.getParent());
        Files.writeString(file, "{ broken", StandardCharsets.UTF_8);

        assertThat(PluginState.read(file), is("null"));
    }

    @Test
    public void testStateCannotEndTheScriptElement() throws IOException
    {
        write("{\"note\":\"</script><b>\"}");

        String element = PluginState.asScript(PluginState.read(file));
        assertThat(element.substring(0, element.length() - "</script>".length()), not(containsString("</")));
        assertThat(element, containsString("\\u003c/script\\u003e"));
    }
}
