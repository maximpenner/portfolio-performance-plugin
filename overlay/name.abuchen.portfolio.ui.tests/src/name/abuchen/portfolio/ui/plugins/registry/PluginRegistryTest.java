package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.nullValue;
import static org.hamcrest.Matchers.startsWith;
import static org.junit.Assert.assertThrows;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import name.abuchen.portfolio.ui.plugins.input.PluginInput;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Entry;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Group;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Listing;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Status;

@SuppressWarnings("nls")
public class PluginRegistryTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    /** the "plugins" folder */
    private Path folder;

    /** the folder beside it, which is made on first use */
    private Path local;

    @Before
    public void setUp() throws IOException
    {
        folder = temporary.newFolder("plugins").toPath().toAbsolutePath().normalize();
        local = folder.resolveSibling("local");
        write("shared/version.json", "{ 'version': '2.3.1' }");
    }

    /** Makes a file, with its folders; a single quote counts as a double one. */
    private void write(String path, String json) throws IOException
    {
        Path file = folder.resolve(path).normalize();
        Files.createDirectories(file.getParent());
        Files.writeString(file, json.replace('\'', '"'));
    }

    /** Makes a plugin with these common settings beside its script. */
    private void plugin(String path, String... settings) throws IOException
    {
        List<String> common = new ArrayList<>(List.of(settings));
        common.add("'script': 'run.py'");
        if (common.stream().noneMatch(setting -> setting.startsWith("'input_version'")))
            common.add("'input_version': '" + PluginInput.API_VERSION + "'");

        write(path + "/plugin.json",
                        "{ 'common_settings': { " + String.join(", ", common) + " }, 'specific_settings': {} }");
    }

    /** Writes a list with one group. */
    private void list(String path, String group, String... plugins) throws IOException
    {
        write(path, "{ 'groups': [ { 'display_name': '" + group + "', 'plugins': [ "
                        + String.join(", ", List.of(plugins).stream().map(name -> "'" + name + "'").toList())
                        + " ] } ] }");
    }

    private Listing load()
    {
        return PluginRegistry.load(folder, local);
    }

    private static List<String> names(List<Entry> plugins)
    {
        return plugins.stream().map(Entry::folderName).toList();
    }

    /** @return one text per group: its name and the names of its plugins */
    private static List<String> texts(List<Group> groups)
    {
        return groups.stream().map(group -> group.displayName() + ": " + String.join(" ", names(group.plugins())))
                        .toList();
    }

    @Test
    public void testPluginIsFoundInItsFolder() throws IOException
    {
        plugin("python/first", "'display_name': 'The First'", "'stateful': true",
                        "'uses_shared': true", "'shared_version': '2.3.0'");
        plugin("python/second");
        list("plugins.json", "Group", "python/first", "python/second");

        Listing listing = load();

        assertThat(listing.status(), is(Status.LOADED));
        assertThat(listing.problems(), is(empty()));
        assertThat(listing.hasProblems(), is(false));
        assertThat(names(listing.plugins()), is(List.of("first", "second")));

        Entry first = listing.plugins().get(0);
        assertThat(first.displayName(), is("The First"));
        assertThat(first.script(), is(folder.resolve("python/first/run.py")));
        assertThat(first.usesShared(), is(true));
        assertThat(first.enabled(), is(true));

        // the state is kept apart from the plugin, whose folder can be replaced
        assertThat(first.stateful(), is(true));
        assertThat(first.state(), is(local.resolve("first/state/state.json")));

        Entry second = listing.plugins().get(1);
        assertThat(second.usesShared(), is(false));
        assertThat(second.stateful(), is(false));
        assertThat(second.state(), is(nullValue()));
    }

    @Test
    public void testPluginThatCannotBeUsedIsLeftOutAndNamed() throws IOException
    {
        plugin("python/good");
        plugin("python/broken", "'timeout_seconds': 0");
        Files.createDirectories(folder.resolve("python/bare"));
        write("plugins.json", """
                        { 'groups': [ { 'display_name': 'Group', 'plugins': [
                            'python/broken', 'python/bare', 'python/missing', 5, {}, '', '../outside', '.',
                            'python/good' ] } ] }
                        """);

        Listing listing = load();

        assertThat(listing.status(), is(Status.LOADED));
        assertThat(names(listing.plugins()), is(List.of("good")));
        assertThat(listing.problems(), hasSize(8));

        // the group, the number of the plugin in it, its folder, and what is wrong
        assertThat(listing.problems().get(0), startsWith("Group \"Group\", plugin 1 (python/broken): plugin.json: "));
        assertThat(listing.problems().get(0), containsString("\"timeout_seconds\""));
        assertThat(listing.problems().get(1), containsString("2 (python/bare)"));
        assertThat(listing.problems().get(1), containsString("plugin.json does not exist"));
        assertThat(listing.problems().get(2), containsString("plugin.json does not exist"));
        assertThat(listing.problems().get(3), startsWith("Group \"Group\", plugin 4: "));
        assertThat(listing.problems().get(6), containsString("(../outside)"));
        assertThat(listing.problems().get(6), containsString("below the folder of this list"));
        assertThat(listing.problems().get(7), containsString("below the folder of this list"));
    }

    @Test
    public void testLanguageIsTheOneOfTheScript() throws IOException
    {
        Map<String, ScriptLanguage> scripts = Map.of("a.py", ScriptLanguage.PYTHON, "a.b.JS",
                        ScriptLanguage.JAVASCRIPT);
        list("plugins.json", "Group", "a");

        for (Map.Entry<String, ScriptLanguage> script : scripts.entrySet())
        {
            write("a/plugin.json", "{ 'common_settings': { 'script': '" + script.getKey() + "', 'input_version': '"
                            + PluginInput.API_VERSION + "' }, 'specific_settings': {} }");

            assertThat(script.getKey(), load().plugins().get(0).language(), is(script.getValue()));
        }
    }

    @Test
    public void testFoldersOfAPluginAreInLocal() throws IOException
    {
        plugin("python/a");
        list("plugins.json", "Group", "python/a");

        assertThat(load().plugins().get(0).output(), is(folder.resolveSibling("local").resolve("a/output")));
    }

    @Test
    public void testSecondPluginOfTheSameNameIsLeftOut() throws IOException
    {
        plugin("python/same");
        plugin("javascript/same");
        plugin("../local/plugins/SAME");
        plugin("../local/plugins/other");
        list("plugins.json", "Group", "python/same", "javascript/same");
        list("../local/plugins/plugins.json", "Local", "SAME", "other");

        Listing listing = load();

        assertThat(names(listing.plugins()), is(List.of("same", "other")));
        assertThat(listing.plugins().get(0).script(), is(folder.resolve("python/same/run.py")));
        assertThat(listing.problems(), hasSize(2));
        assertThat(listing.problems().get(0), containsString("2 (javascript/same)"));
        assertThat(listing.problems().get(0), containsString("already a plugin with the name \"same\""));
        // some systems see one file for the state of both
        assertThat(listing.problems().get(1), containsString("already a plugin with the name \"SAME\""));
    }

    @Test
    public void testNameOfAFolderInLocalIsNoNameOfAPlugin() throws IOException
    {
        plugin("python/Plugins", "'stateful': true");
        plugin("python/a");
        list("plugins.json", "Group", "python/Plugins", "python/a");

        assertThat(names(load().plugins()), is(List.of("a")));
        assertThat(load().problems().get(0),
                        containsString("cannot have the name \"Plugins\": the folder local/plugins"));
    }

    @Test
    public void testNameOfAPluginThatIsLeftOutIsFree() throws IOException
    {
        plugin("python/same", "'stateful': 5");
        plugin("javascript/same");
        list("plugins.json", "Group", "python/same", "javascript/same");

        assertThat(load().plugins().get(0).script(), is(folder.resolve("javascript/same/run.py")));
        assertThat(load().problems(), hasSize(1));
    }

    @Test
    public void testFileThatIsNoListIsUnreadable() throws IOException
    {
        for (String json : new String[] { "", "{ 'groups': [", "[]", "{}", "{ 'groups': {} }",
                        // the form without groups
                        "{ 'plugins': [ 'python/first' ] }" })
        {
            write("plugins.json", json);
            Listing listing = load();

            assertThat(json, listing.status(), is(Status.UNREADABLE));
            assertThat(json, listing.groups(), is(empty()));
            assertThat(json, listing.plugins(), is(empty()));
            assertThat(json, listing.problems(), hasSize(1));
            assertThat(json, listing.hasProblems(), is(true));
        }
    }

    @Test
    public void testMissingListIsNoError()
    {
        assertThat(load().status(), is(Status.NO_LIST));
        assertThat(load().hasProblems(), is(true));
        assertThat(load().file(), is(folder.resolve("plugins.json")));
        assertThat(load().fileOfLocal(), is(nullValue()));
    }

    @Test
    public void testGroupsKeepTheirOrderAndTheirPlugins() throws IOException
    {
        for (String name : List.of("a", "b", "c"))
            plugin(name);
        write("plugins.json", """
                        { 'groups': [
                            { 'display_name': 'Second comes first', 'plugins': [ 'b', 'a' ] },
                            { 'display_name': 'Empty', 'plugins': [] },
                            { 'display_name': 'Last', 'plugins': [ 'c' ] }
                        ] }
                        """);

        Listing listing = load();

        assertThat(listing.problems(), is(empty()));
        assertThat(texts(listing.groups()), is(List.of("Second comes first: b a", "Empty: ", "Last: c")));
        // of all groups, in the order of the list
        assertThat(names(listing.plugins()), is(List.of("b", "a", "c")));
    }

    @Test
    public void testDescriptionOfAGroupIsKept() throws IOException
    {
        plugin("a");
        plugin("b");
        plugin("c");
        write("plugins.json", """
                        { 'groups': [
                            { 'display_name': 'With', 'description': 'What it is about.', 'plugins': [ 'a', 'b' ] },
                            { 'display_name': 'Without', 'plugins': [ 'c' ] },
                            { 'display_name': 'No text', 'description': 5, 'plugins': [] }
                        ] }
                        """);

        Listing listing = load();

        assertThat(listing.groups().stream().map(Group::description).toList(), is(List.of("What it is about.", "")));
        assertThat(listing.problems(), hasSize(1));
        assertThat(listing.problems().get(0), containsString("Group 3 (No text):"));
        assertThat(listing.problems().get(0), containsString("\"description\""));

        // the page of a group gets it from the sidebar, also after a click on a checkbox
        assertThat(listing.groupsInSidebar().get(0).description(), is("What it is about."));
        assertThat(listing.with("a", false).groups().get(0).description(), is("What it is about."));
    }

    @Test
    public void testInvalidGroupIsLeftOutAndNamed() throws IOException
    {
        plugin("a");
        plugin("d");
        write("plugins.json", """
                        { 'groups': [
                            { 'display_name': 'Good', 'plugins': [ 'a' ] },
                            { 'plugins': [ 'a' ] },
                            { 'display_name': 'No plugins' },
                            { 'display_name': 'No list', 'plugins': {} },
                            'not an object',
                            { 'display_name': 5, 'plugins': [] },
                            { 'display_name': 'Half', 'plugins': [ 'missing', 'd' ] }
                        ] }
                        """);

        Listing listing = load();

        assertThat(listing.status(), is(Status.LOADED));
        assertThat(texts(listing.groups()), is(List.of("Good: a", "Half: d")));
        assertThat(listing.problems(), hasSize(6));

        // the number of the group, its name if it has one, and what is wrong
        assertThat(listing.problems().get(0), containsString("Group 2:"));
        assertThat(listing.problems().get(0), containsString("\"display_name\""));
        assertThat(listing.problems().get(1), containsString("Group 3 (No plugins):"));
        assertThat(listing.problems().get(1), containsString("\"plugins\""));
        assertThat(listing.problems().get(2), containsString("Group 4 (No list):"));
        assertThat(listing.problems().get(3), startsWith("Group 5"));
        assertThat(listing.problems().get(4), containsString("Group 6:"));

        // a plugin that is left out does not take its group with it
        assertThat(listing.problems().get(5), containsString("\"Half\""));
        assertThat(listing.problems().get(5), containsString("1 (missing)"));
    }

    @Test
    public void testLocalPluginsAreShownWithTheOthers() throws IOException
    {
        plugin("python/a");
        plugin("python/b");
        plugin("../local/plugins/mine", "'stateful': true");
        plugin("../local/plugins/more");
        write("plugins.json", """
                        { 'groups': [
                            { 'display_name': 'First', 'description': 'Of the list.', 'plugins': [ 'python/a' ] },
                            { 'display_name': 'Second', 'plugins': [ 'python/b' ] }
                        ] }
                        """);
        write("../local/plugins/plugins.json", """
                        { 'groups': [
                            { 'display_name': 'First', 'description': 'Another.', 'plugins': [ 'mine' ] },
                            { 'display_name': 'New', 'description': 'New ones.', 'plugins': [ 'more', 'missing' ] }
                        ] }
                        """);

        Listing listing = load();

        // a group of the same name is the same group, a new one comes last
        assertThat(texts(listing.groups()), is(List.of("First: a mine", "Second: b", "New: more")));
        assertThat(listing.groups().stream().map(Group::description).toList(),
                        is(List.of("Of the list.", "", "New ones.")));

        // from its own folder, but with its state where all states are
        Entry mine = listing.plugins().get(1);
        assertThat(mine.script(), is(local.resolve("plugins/mine/run.py")));
        assertThat(mine.state(), is(local.resolve("mine/state/state.json")));

        assertThat(listing.fileOfLocal(), is(local.resolve("plugins/plugins.json")));
        assertThat(listing.problems(), hasSize(1));
        assertThat(listing.problems().get(0),
                        startsWith("local/plugins/plugins.json: Group \"New\", plugin 2 (missing): "));
    }

    @Test
    public void testBrokenListOfLocalPluginsLeavesTheOthers() throws IOException
    {
        plugin("a");
        list("plugins.json", "Group", "a");
        write("../local/plugins/plugins.json", "{ broken");

        Listing listing = load();

        assertThat(listing.status(), is(Status.LOADED));
        assertThat(names(listing.plugins()), is(List.of("a")));
        assertThat(listing.problems(), hasSize(1));
        assertThat(listing.problems().get(0), startsWith("local/plugins/plugins.json: "));
        assertThat(listing.hasProblems(), is(true));
    }

    @Test
    public void testPluginForAnotherVersionOfTheSharedFilesIsLeftOut() throws IOException
    {
        plugin("same", "'uses_shared': true", "'shared_version': '2.3.1'");
        plugin("before", "'uses_shared': true", "'shared_version': '2.0.7'");
        plugin("corrected", "'uses_shared': true", "'shared_version': '2.3.2'");
        plugin("later", "'uses_shared': true", "'shared_version': '2.10.0'");
        plugin("next", "'uses_shared': true", "'shared_version': '3.0.0'");
        plugin("../local/plugins/previous", "'uses_shared': true", "'shared_version': '1.9.0'");
        plugin("own");
        list("plugins.json", "Group", "same", "before", "corrected", "later", "next", "own");
        list("../local/plugins/plugins.json", "Group", "previous");

        Listing listing = load();

        assertThat(names(listing.plugins()), is(List.of("same", "before", "own")));
        assertThat(listing.problems(), hasSize(4));
        assertThat(listing.problems().get(0), containsString("(corrected): it needs version 2.3.2"));
        assertThat(listing.problems().get(1), containsString("(later): it needs version 2.10.0"));
        assertThat(listing.problems().get(2), containsString("(next): it needs version 3.0.0"));
        assertThat(listing.problems().get(3), containsString("(previous): it was written for version 1.9.0"));
        assertThat(listing.problems().get(3), containsString("version 2.3.1"));
    }

    @Test
    public void testPluginForAnotherVersionOfTheInputIsLeftOut() throws IOException
    {
        plugin("same");
        plugin("next", "'input_version': '99999.0.0'");
        plugin("none", "'input_version': null");
        plugin("../local/plugins/own", "'input_version': '99999.0.0'");
        list("plugins.json", "Group", "next", "none", "same");
        list("../local/plugins/plugins.json", "Group", "own");

        Listing listing = load();

        assertThat(names(listing.plugins()), is(List.of("same")));
        assertThat(listing.problems(), hasSize(3));
        assertThat(listing.problems().get(0), containsString("(next): it needs version 99999.0.0 of the input"));
        assertThat(listing.problems().get(0), containsString("version " + PluginInput.API_VERSION));
        assertThat(listing.problems().get(1), containsString("(none): plugin.json: the field \"input_version\""));
        assertThat(listing.problems().get(2), containsString("(own): it needs version 99999.0.0 of the input"));
    }

    @Test
    public void testWithoutVersionOfTheSharedFilesOnlySelfContainedPluginsAreLeft() throws IOException
    {
        plugin("a", "'uses_shared': true", "'shared_version': '2.3.0'");
        plugin("own");
        list("plugins.json", "Group", "a", "own");

        for (String broken : new String[] { "{ broken", "[]", "{}", "{ 'version': 2 }", "{ 'version': '2.3' }" })
        {
            write("shared/version.json", broken);
            assertThat(broken, names(load().plugins()), is(List.of("own")));
            assertThat(broken, load().problems().get(0), containsString("(a): shared/version.json: "));
        }

        Files.delete(folder.resolve("shared/version.json"));
        assertThat(names(load().plugins()), is(List.of("own")));
        assertThat(load().problems().get(0), containsString("version.json does not exist"));
    }

    @Test
    public void testSidebarHasTheEnabledPluginsAndNoGroupWithoutAny() throws IOException
    {
        plugin("a", "'uses_shared': true", "'shared_version': '2.0.0'", "'stateful': true");
        plugin("b");
        plugin("../local/plugins/c");
        list("plugins.json", "Some <b>", "a", "b");
        list("../local/plugins/plugins.json", "Last", "c");

        Listing listing = load();
        assertThat(texts(listing.groupsInSidebar()), is(List.of("Some <b>: a b", "Last: c")));

        Listing changed = listing.with("a", false).with("c", false);
        assertThat(texts(changed.groupsInSidebar()), is(List.of("Some <b>: b")));
        // the overview still has all of them
        assertThat(changed.plugins(), hasSize(3));
        assertThat(changed.plugins().get(0).usesShared(), is(true));
        assertThat(changed.plugins().get(0).stateful(), is(true));
        assertThat(changed.groups(), hasSize(2));

        assertThat(texts(changed.with("a", true).groupsInSidebar()), is(List.of("Some <b>: a b")));
    }

    @Test
    public void testChoiceIsKeptApartFromTheLists() throws IOException
    {
        plugin("a");
        plugin("b");
        plugin("../local/plugins/c");
        list("plugins.json", "Group", "a", "b");
        list("../local/plugins/plugins.json", "Group", "c");
        String list = Files.readString(folder.resolve("plugins.json"));
        String added = Files.readString(local.resolve("plugins/plugins.json"));

        PluginRegistry.enable(local, "c", false);
        PluginRegistry.enable(local, "a", false);
        assertThat(Files.exists(local.resolve("sidebar.json")), is(true));
        assertThat(texts(load().groupsInSidebar()), is(List.of("Group: b")));

        PluginRegistry.enable(local, "c", true);
        assertThat(texts(load().groupsInSidebar()), is(List.of("Group: b c")));
        assertThat(load().problems(), is(empty()));

        assertThat(Files.readString(folder.resolve("plugins.json")), is(list));
        assertThat(Files.readString(local.resolve("plugins/plugins.json")), is(added));
    }

    @Test
    public void testBrokenChoiceHidesNothingAndIsNotOverwritten() throws IOException
    {
        plugin("a");
        list("plugins.json", "Group", "a");

        for (String json : new String[] { "{ broken", "", "[]", "{ 'hidden': 'a' }", "{ 'hidden': [ 'a', 5 ] }" })
        {
            write("../local/sidebar.json", json);
            String before = Files.readString(local.resolve("sidebar.json"));

            assertThat(json, names(load().plugins()), is(List.of("a")));
            assertThat(json, load().plugins().get(0).enabled(), is(true));
            assertThat(json, load().problems(), hasSize(1));
            assertThat(json, load().problems().get(0), startsWith("local/sidebar.json: "));

            assertThrows(json, IOException.class, () -> PluginRegistry.enable(local, "a", false));
            assertThat(json, Files.readString(local.resolve("sidebar.json")), is(before));
        }
    }
}
