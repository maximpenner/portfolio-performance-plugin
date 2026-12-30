package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.is;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Set;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.ui.plugins.state.PluginState;

/**
 * What a plugin gets is defined in "docs/api/input.schema.json" of the overlay. The
 * real input must fit it, and nothing may be named there that is never built.
 */
@SuppressWarnings("nls")
public class InputSchemaTest
{
    /** Named in the schema, but not built from a sample file. */
    private static final Set<String> NOT_IN_A_SAMPLE = Set.of(
                    // only of a security PP cannot calculate
                    "securityPerformance.error");

    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private JsonSchema schema;

    @Before
    public void setUp() throws IOException
    {
        // beside the folder of the plugins, which apply.sh has recorded
        Path file = PluginRegistry.folder().resolveSibling("docs").resolve("api/input.schema.json");
        schema = new JsonSchema(JsonParser.parseString(Files.readString(file)).getAsJsonObject());
    }

    private void assertFits(JsonObject input)
    {
        List<String> problems = schema.problemsOf(input);
        assertThat(String.join("\n", problems), is(""));
    }

    private static JsonObject inputOf(Client client)
    {
        // as when the file is opened
        FileAtOpening.remember(client);

        JsonObject input = SampleFiles.inputOf(client);
        assertThat(input.getAsJsonArray("errors").toString(), is("[]"));
        return input;
    }

    @Test
    public void testTheInputOfTheSampleFileFits() throws IOException
    {
        assertFits(inputOf(SampleFiles.kommer()));
    }

    /** What the schema requires is there, however little the file has. */
    @Test
    public void testTheInputOfABareFileFits()
    {
        assertFits(inputOf(SampleFiles.bare()));
        assertFits(inputOf(new Client()));
    }

    @Test
    public void testEveryFieldOfTheSchemaIsBuilt() throws IOException
    {
        assertFits(inputOf(SampleFiles.full()));

        // with a state, and with a section that fails: nothing was remembered of this file
        Path state = PluginState.fileOf(folder.getRoot().toPath(), "test");
        PluginState.write(state, "null", "{\"limit\":1000}");
        JsonObject input = SampleFiles.inputOf(new Client(), Set.of("atOpening"), state);
        assertThat(input.getAsJsonArray("errors").size(), is(1));
        assertFits(input);

        Set<String> unseen = schema.unseen();
        unseen.removeAll(NOT_IN_A_SAMPLE);
        // the names of the colors are compared by the tests in docs/api/
        unseen.removeIf(field -> field.startsWith(".gui.colors."));
        assertThat(unseen, is(empty()));
    }

    /** Guards the tests above: what does not fit is found. */
    @Test
    public void testWhatDoesNotFitIsNoticed()
    {
        JsonObject input = inputOf(SampleFiles.full());
        JsonObject security = input.getAsJsonArray("securities").get(0).getAsJsonObject();

        security.addProperty("added", 1);
        assertThat(schema.problemsOf(input), contains(containsString("securities[0]: \"added\" is not named")));
        security.remove("added");

        security.addProperty("retired", "no");
        assertThat(schema.problemsOf(input), contains(containsString("securities[0].retired: must be \"boolean\"")));
        security.addProperty("retired", false);

        security.add("note", JsonNull.INSTANCE);
        assertThat(schema.problemsOf(input), contains(containsString("securities[0].note: must be \"string\"")));
        security.remove("note");

        security.remove("uuid");
        assertThat(schema.problemsOf(input), contains(containsString("securities[0]: \"uuid\" is missing")));
    }
}
