package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.Assert.assertThrows;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.Set;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class PluginSettingsTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    private Path folder;

    @Before
    public void setUp() throws IOException
    {
        folder = temporary.newFolder("example").toPath();
    }

    /** @return what is read from this file; a single quote counts as a double one */
    private PluginSettings read(String json) throws IOException, InvalidEntry
    {
        Files.writeString(folder.resolve("plugin.json"), json.replace('\'', '"'));
        return PluginSettings.read(folder);
    }

    private PluginSettings readCommon(String common) throws IOException, InvalidEntry
    {
        return read("{ 'common_settings': { " + common + " }, 'specific_settings': {} }");
    }

    /** The file cannot be used, and the message says why. */
    private void assertInvalid(String json, String reason)
    {
        InvalidEntry error = assertThrows(json, InvalidEntry.class, () -> read(json));
        assertThat(json, error.getMessage(), containsString("plugin.json: "));
        assertThat(json, error.getMessage(), containsString(reason));
    }

    private void assertInvalidCommon(String common, String reason)
    {
        assertInvalid("{ 'common_settings': { " + common + " }, 'specific_settings': {} }", reason);
    }

    @Test
    public void testScriptIsEnough() throws IOException, InvalidEntry
    {
        PluginSettings settings = readCommon("'script': 'example.py'");

        assertThat(settings.script(), is(folder.resolve("example.py")));
        // not given: the name of the folder
        assertThat(settings.displayName(), is("example"));
        assertThat(settings.description(), is(""));
        // not given: all sections
        assertThat(settings.sections(), is(nullValue()));
        assertThat(settings.timeout(), is(Duration.ofSeconds(60)));
        // not given: keeps no state, is self-contained
        assertThat(settings.stateful(), is(false));
        assertThat(settings.usesShared(), is(false));
        assertThat(settings.sharedVersion(), is(nullValue()));
    }

    @Test
    public void testAllFields() throws IOException, InvalidEntry
    {
        PluginSettings settings = readCommon("""
                        'display_name': 'The Example', 'description': 'Does something.',
                        'script': 'example.py', 'timeout_seconds': 300,
                        'required_data': ['transactions', 'securities'], 'uses_shared': true,
                        'shared_version': '1.2.3', 'stateful': true
                        """);

        assertThat(settings.displayName(), is("The Example"));
        assertThat(settings.description(), is("Does something."));
        assertThat(settings.timeout(), is(Duration.ofSeconds(300)));
        assertThat(settings.sections(), is(Set.of("transactions", "securities")));
        assertThat(settings.usesShared(), is(true));
        assertThat(settings.sharedVersion(), is(new SharedVersion(1, 2, 3)));
        assertThat(settings.stateful(), is(true));
    }

    @Test
    public void testShortestAndLongestTimeout() throws IOException, InvalidEntry
    {
        assertThat(readCommon("'script': 'a.py', 'timeout_seconds': 1").timeout(), is(Duration.ofSeconds(1)));
        assertThat(readCommon("'script': 'a.py', 'timeout_seconds': 3600").timeout(), is(Duration.ofSeconds(3600)));
    }

    @Test
    public void testNoSectionsIsNotTheSameAsAllSections() throws IOException, InvalidEntry
    {
        assertThat(readCommon("'script': 'a.py', 'required_data': []").sections(), is(empty()));
        assertThat(readCommon("'script': 'a.py', 'required_data': 'all'").sections(), is(nullValue()));
    }

    @Test
    public void testBothGroupsOfSettingsAreNeeded() throws IOException, InvalidEntry
    {
        assertInvalid("{ 'common_settings': { 'script': 'a.py' } }", "\"specific_settings\"");
        assertInvalid("{ 'common_settings': { 'script': 'a.py' }, 'specific_settings': [] }", "\"specific_settings\"");
        assertInvalid("{ 'specific_settings': {} }", "\"common_settings\"");
        assertInvalid("{ 'script': 'a.py' }", "\"common_settings\"");
        assertInvalid("[]", "object");
        assertInvalid("", "object");
        assertInvalid("{ broken", "JSON");

        // whatever a plugin has of its own is accepted
        read("{ 'common_settings': { 'script': 'a.py' }, 'specific_settings': { 'stateful': 5 } }");
    }

    @Test
    public void testInvalidFieldIsNamed()
    {
        assertInvalidCommon("'display_name': 'No script'", "\"script\"");
        assertInvalidCommon("'script': 5", "\"script\"");
        assertInvalidCommon("'script': ' '", "\"script\"");
        assertInvalidCommon("'script': 'a.py', 'description': 5", "\"description\"");
        assertInvalidCommon("'script': 'a.py', 'required_data': ['transactions', 'prices']", "\"prices\"");
        assertInvalidCommon("'script': 'a.py', 'required_data': ['prices']", "statementOfAssets");
        assertInvalidCommon("'script': 'a.py', 'required_data': 'transactions'", "\"required_data\"");
        assertInvalidCommon("'script': 'a.py', 'required_data': [5]", "\"required_data\"");
        for (String timeout : new String[] { "0", "3601", "1.5", "'60'", "true" })
            assertInvalidCommon("'script': 'a.py', 'timeout_seconds': " + timeout, "\"timeout_seconds\"");
        assertInvalidCommon("'script': 'a.py', 'stateful': 'yes'", "\"stateful\"");
        assertInvalidCommon("'script': 'a.py', 'uses_shared': 1", "\"uses_shared\"");
    }

    @Test
    public void testVersionIsNeededWithTheSharedFilesOnly() throws IOException, InvalidEntry
    {
        assertInvalidCommon("'script': 'a.py', 'uses_shared': true", "\"shared_version\"");
        for (String version : new String[] { "null", "1.0", "''", "'1'", "'1.0'", "'1.0.0.0'", "'v1.0.0'", "'01.0.0'",
                        "'1.-1.0'", "'99999999999.0.0'" })
            assertInvalidCommon("'script': 'a.py', 'uses_shared': true, 'shared_version': " + version,
                            "\"shared_version\"");

        assertThat(readCommon("'script': 'a.py', 'uses_shared': false, 'shared_version': null").sharedVersion(),
                        is(nullValue()));
    }

    @Test
    public void testScriptMustBeInTheFolderOfThePlugin()
    {
        for (String script : new String[] { "../other/other.py", "code/a.py", ".", "..", "/a.py" })
            assertInvalidCommon("'script': '" + script + "'", "directly in the folder");
    }

    @Test
    public void testScriptOfAnotherLanguage()
    {
        for (String script : new String[] { "a.sh", "a.exe", "a", "a.py.bat", "py", "a.ts" })
            assertInvalidCommon("'script': '" + script + "'", "Python script (.py) or a JavaScript script (.js)");
    }
}
