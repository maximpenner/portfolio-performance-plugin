package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;

import java.nio.file.Path;
import java.time.Duration;
import java.time.LocalTime;
import java.util.List;
import java.util.Set;

import org.junit.Test;

import name.abuchen.portfolio.ui.plugins.check.HtmlCheck;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Entry;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Group;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Listing;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Status;

@SuppressWarnings("nls")
public class AddRemoveTabTest
{
    private static final Path FOLDER = Path.of("plugins").toAbsolutePath();

    private static Entry entry(String name, boolean isEnabled)
    {
        return entry(name, ".py", 60, isEnabled);
    }

    private static Entry entry(String name, String ending, int seconds, boolean isEnabled)
    {
        return entry(name + ending, Set.of(), seconds, isEnabled);
    }

    private static Entry entry(String script, Set<String> sections, int seconds, boolean isEnabled)
    {
        String name = script.substring(0, script.lastIndexOf('.'));
        return new Entry(name, "Name of " + name, "Does something.", FOLDER.resolve(script), sections,
                        Duration.ofSeconds(seconds), null, FOLDER, false, isEnabled);
    }

    /** the page of one plugin has these cells for its input and its state */
    private static void assertInput(Set<String> sections, int seconds, String expected)
    {
        assertThat(page(entry("a.py", sections, seconds, true)),
                        containsString("<td>" + expected + "</td><td>stateless</td>"));
    }

    private static String page(Entry... entries)
    {
        return AddRemoveTab.of(new Listing(FOLDER, FOLDER, List.of(new Group("Group", "", List.of(entries))),
                        Status.LOADED, List.of(), LocalTime.NOON));
    }

    @Test
    public void testEveryPluginHasACheckbox()
    {
        String html = page(entry("first", true), entry("second", false));

        assertThat(html, containsString(
                        "<input type=\"checkbox\" value=\"first\" aria-label=\"Name of first\" checked>"));
        assertThat(html, containsString(
                        "<input type=\"checkbox\" value=\"second\" aria-label=\"Name of second\">"));
        assertThat(HtmlCheck.of(PluginPages.page(html)).isValid(), is(true));
    }

    @Test
    public void testInputIsWrittenAsInTheSettings()
    {
        assertInput(null, 60, "all");
        assertInput(Set.of("exchangeRates", "accounts", "securities"), 60, "securities, accounts, exchangeRates");
        assertInput(PluginInput.SECTIONS, 60, String.join(", ", PluginInput.SECTIONS));
        assertInput(Set.of("transactions"), 120, "transactions; stopped after 120 seconds");
    }

    @Test
    public void testWithoutInputTheCellIsEmpty()
    {
        assertInput(Set.of(), 60, "");
        assertInput(Set.of(), 120, "stopped after 120 seconds");
    }

    @Test
    public void testOnlyAPythonPluginWithALimitOfItsOwnNamesIt()
    {
        assertThat(page(entry("python", ".py", 120, true)), containsString("stopped after 120 seconds"));
        assertThat(page(entry("usual", ".py", 60, true)), not(containsString("stopped after")));
        assertThat(page(entry("javascript", ".js", 120, true)), not(containsString("stopped after")));
    }

    @Test
    public void testNameCannotLeaveItsAttribute()
    {
        assertThat(page(entry("a\" onclick=\"b", true)), not(containsString("a\" onclick")));
    }

    @Test
    public void testMissingScriptIsNamedAndTheOthersHaveNoPath()
    {
        String html = page(entry("missing", true));

        assertThat(html, containsString("file not found"));
        assertThat(html, not(containsString("missing.py")));
    }

    @Test
    public void testWhatIsLeftOutIsNamedAboveTheTable()
    {
        String html = AddRemoveTab.of(new Listing(FOLDER, FOLDER, List.of(), Status.LOADED, List.of("one <b>", "two"),
                        LocalTime.NOON));

        assertThat(html, containsString("<ul><li class=\"problem\">one &lt;b&gt;</li>"
                        + "<li class=\"problem\">two</li></ul><table class=\"pp-table\">"));
        assertThat(page(entry("a", true)), not(containsString("<ul>")));
    }

    @Test
    public void testListThatCannotBeUsedHasNoCheckboxes()
    {
        for (Status status : List.of(Status.NO_FOLDER, Status.NO_LIST, Status.UNREADABLE))
        {
            String html = AddRemoveTab.of(new Listing(status == Status.NO_FOLDER ? null : FOLDER, null, List.of(),
                            status, status == Status.UNREADABLE ? List.of("reason") : List.of(), LocalTime.NOON));

            assertThat(html, containsString("<p class=\"problem\">"));
            assertThat(html.contains("<pre>reason</pre>"), is(status == Status.UNREADABLE));
            assertThat(html, not(containsString("checkbox")));
            assertThat(HtmlCheck.of(PluginPages.page(html)).isValid(), is(true));
        }
    }
}
