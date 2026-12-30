package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import com.google.gson.JsonObject;

import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.ClientFactory;

/**
 * Building the input of a plugin must leave the file of the user as it is.
 * The sample file of PP is written to disk before and after the input was
 * built, and both copies must be the same.
 */
@SuppressWarnings("nls")
public class InputIsReadOnlyTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private Client client;
    private List<String> events;

    @Before
    public void setup() throws IOException
    {
        open(SampleFiles.kommer());
    }

    private void open(Client file)
    {
        client = file;

        // PP marks a file as changed when one of these arrives
        events = new ArrayList<>();
        client.addPropertyChangeListener(event -> events.add(event.getPropertyName()));
    }

    /** The file as PP writes it, line by line. */
    private List<String> saved(String name) throws IOException
    {
        File file = folder.newFile(name);
        ClientFactory.save(client, file);
        return Files.readAllLines(file.toPath());
    }

    /** The first line that is not the same, with its number; empty if there is none. */
    private static String difference(List<String> before, List<String> after)
    {
        for (int ii = 0; ii < Math.max(before.size(), after.size()); ii++)
        {
            String old = ii < before.size() ? before.get(ii) : "(no line)";
            String now = ii < after.size() ? after.get(ii) : "(no line)";
            if (!old.equals(now))
                return "line " + (ii + 1) + ": " + old.strip() + " -> " + now.strip();
        }
        return "";
    }

    private JsonObject input()
    {
        // as when the file is opened
        FileAtOpening.remember(client);

        return SampleFiles.inputOf(client);
    }

    @Test
    public void testBuildingTheInputLeavesTheFileAsItIs() throws IOException
    {
        List<String> before = saved("before.xml");

        JsonObject input = input();

        // every section was built, so that every builder has run
        assertThat(input.getAsJsonArray("errors").toString(), is("[]"));
        for (String section : PluginInput.SECTIONS)
            assertThat(section, input.has(section), is(true));
        assertThat(input.getAsJsonArray("transactions").isEmpty(), is(false));
        assertThat(input.getAsJsonObject("performance").isEmpty(), is(false));

        assertThat(difference(before, saved("after.xml")), is(""));
        assertThat(events, is(empty()));
    }

    /**
     * Some getters of PP create an empty object where the file has none, and
     * PP writes it with the next save. The sample has most of these objects
     * already; a file whose entries have nothing but a name has none of
     * them.
     */
    @Test
    public void testBuildingTheInputCreatesNothingInABareFile() throws IOException
    {
        open(SampleFiles.bare());

        List<String> before = saved("before.xml");

        JsonObject input = input();

        assertThat(input.getAsJsonArray("errors").toString(), is("[]"));
        for (String name : List.of("securities", "accounts", "portfolios", "investmentPlans", "dashboards"))
            assertThat(name, input.getAsJsonArray(name).size(), is(1));

        assertThat(difference(before, saved("after.xml")), is(""));
        assertThat(events, is(empty()));
    }

    /** Whatever is read for the input is read here, because every field has a value. */
    @Test
    public void testBuildingTheInputLeavesAFullFileAsItIs() throws IOException
    {
        open(SampleFiles.full());
        List<String> before = saved("before.xml");

        assertThat(input().getAsJsonArray("errors").toString(), is("[]"));

        assertThat(difference(before, saved("after.xml")), is(""));
        assertThat(events, is(empty()));
    }

    @Test
    public void testBuildingTheInputTwiceGivesTheSameData()
    {
        JsonObject first = input();
        JsonObject second = input();

        for (String section : PluginInput.SECTIONS)
            assertThat(section, second.get(section), is(first.get(section)));
    }

    /** Guards the test above: a change of the file must show in what is compared. */
    @Test
    public void testAChangeOfTheFileIsNoticed() throws IOException
    {
        List<String> before = saved("before.xml");

        client.getSecurities().get(0).setNote("changed");
        client.markDirty();

        assertThat(difference(before, saved("after.xml")), is(not("")));
        assertThat(events, is(not(empty())));
    }
}
