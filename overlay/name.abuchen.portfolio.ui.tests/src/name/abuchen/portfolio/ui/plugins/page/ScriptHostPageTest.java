package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.hamcrest.Matchers.stringContainsInOrder;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import name.abuchen.portfolio.ui.plugins.check.HtmlCheck;

@SuppressWarnings("nls")
public class ScriptHostPageTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    private Path plugins;
    private Path script;

    private void write(String name, String content) throws IOException
    {
        Path file = plugins.resolve(name);
        Files.createDirectories(file.getParent());
        Files.writeString(file, content, StandardCharsets.UTF_8);
    }

    @Before
    public void setUp() throws IOException
    {
        plugins = temporary.getRoot().toPath();
        script = plugins.resolve("javascript/plugin/plugin.js");

        write("shared/web/assets.json", """
                        { "always": { "styles": ["shared.css"], "scripts": ["shared.js"] },
                          "elements": { "chart": { "mentionedAs": ["new Library("],
                                                   "styles": [], "scripts": ["library.js"] } } }
                        """);
        write("shared/web/shared.css", ".shared-style {}");
        write("shared/web/shared.js", "sharedElement();");
        write("shared/web/library.js", "sharedLibrary();");
        write("shared/javascript/render/elements.js", "sharedCode();");

        write("javascript/plugin/plugin.js", "entryScript();");
        write("javascript/plugin/calculating/search.js", "new Library('</script>');");
        write("javascript/plugin/page.css", ".own-style {}");
    }

    @Test
    public void testPluginThatUsesTheSharedFiles() throws IOException
    {
        String page = ScriptHostPage.build(script, "{}", plugins);

        // the plugin comes after what it uses, and its entry script comes last
        assertThat(page, stringContainsInOrder(".shared-style", ".own-style", "sharedElement();", "sharedLibrary();",
                        "sharedCode();", "calculating/search.js", "new Library(", "plugin.js", "entryScript();"));
        assertThat(HtmlCheck.of(page).isValid(), is(true));
    }

    @Test
    public void testSelfContainedPluginGetsNothingShared() throws IOException
    {
        String page = ScriptHostPage.build(script, "{ \"transactions\": [] }", null);

        for (String shared : new String[] { ".shared-style", "sharedElement", "sharedLibrary", "sharedCode" })
            assertThat(page, not(containsString(shared)));
        assertThat(page, stringContainsInOrder(".own-style", "\"transactions\"", "calculating/search.js",
                        "entryScript();"));
        assertThat(HtmlCheck.of(page).isValid(), is(true));
    }
}
