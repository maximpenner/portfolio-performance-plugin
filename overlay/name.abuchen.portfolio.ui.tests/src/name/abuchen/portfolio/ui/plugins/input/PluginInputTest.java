package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;

import java.io.IOException;
import java.nio.file.Path;
import java.util.Set;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import com.google.gson.JsonObject;

import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.ui.plugins.state.PluginState;

@SuppressWarnings("nls")
public class PluginInputTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private static JsonObject input(Set<String> sections, Path state)
    {
        Client client = new Client();
        FileAtOpening.remember(client);
        return SampleFiles.inputOf(client, sections, state);
    }

    @Test
    public void testStateOfAStatefulPluginIsPartOfTheInput() throws IOException
    {
        Path state = PluginState.fileOf(folder.getRoot().toPath(), "test");

        // nothing kept yet
        assertThat(input(Set.of(), state).has("pluginState"), is(false));

        PluginState.write(state, "null", "{\"limit\":1000}");
        assertThat(input(Set.of(), state).get("pluginState").toString(), is("{\"limit\":1000}"));

        // a stateless plugin
        assertThat(input(Set.of(), null).has("pluginState"), is(false));
    }

    @Test
    public void testOnlyTheRequiredDataIsPartOfTheInput()
    {
        JsonObject input = input(Set.of("accounts"), null);

        assertThat(input.has("accounts"), is(true));
        assertThat(input.has("transactions"), is(false));
        assertThat(input.has("gui"), is(true));

        for (String section : PluginInput.SECTIONS)
            assertThat(section, input(null, null).has(section), is(true));
    }
}
