package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.is;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class SharedAssetsTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private Path plugins;

    private static void write(Path file, String content) throws IOException
    {
        Files.createDirectories(file.getParent());
        Files.writeString(file, content, StandardCharsets.UTF_8);
    }

    @Before
    public void setUp() throws IOException
    {
        plugins = folder.getRoot().toPath();

        Path web = plugins.resolve("shared/web");
        write(web.resolve("assets.json"), """
                        {
                          "always": { "styles": ["base.css"], "scripts": ["base.js"] },
                          "elements": {
                            "pp-chart": {
                              "mentionedAs": ["ppRender.chart"],
                              "styles": ["chart.css"],
                              "scripts": ["library.js", "chart.js"]
                            },
                            "pp-plain": { "styles": [], "scripts": ["plain.js"] }
                          }
                        }
                        """);

        for (String name : new String[] { "base.css", "base.js", "chart.css", "library.js", "chart.js", "plain.js" })
            write(web.resolve(name), name);

        write(plugins.resolve("shared/javascript/render/a.js"), "render/a.js");
        write(plugins.resolve("shared/javascript/parse/b.js"), "parse/b.js");
        write(plugins.resolve("shared/javascript/parse/notes.txt"), "notes.txt");
        write(plugins.resolve("shared/javascript/tests/test.js"), "tests/test.js");
    }

    @Test
    public void testScriptWithoutElementsGetsWhatEveryPageNeeds() throws IOException
    {
        SharedAssets assets = SharedAssets.load(plugins, "document.body.append('nothing special');");

        assertThat(assets.styles(), contains("base.css"));
        // the shared code follows the elements, by its path
        assertThat(assets.scripts(), contains("base.js", "parse/b.js", "render/a.js"));
    }

    @Test
    public void testElementIsAddedIfItsTagIsMentioned() throws IOException
    {
        SharedAssets assets = SharedAssets.load(plugins, "document.createElement('pp-chart');");

        assertThat(assets.styles(), contains("base.css", "chart.css"));
        assertThat(assets.scripts(), contains("base.js", "library.js", "chart.js", "parse/b.js", "render/a.js"));
    }

    @Test
    public void testElementIsAddedIfAFunctionThatBuildsItIsMentioned() throws IOException
    {
        SharedAssets assets = SharedAssets.load(plugins, "document.body.append(ppRender.chart(data));");

        assertThat(assets.styles(), contains("base.css", "chart.css"));
        assertThat(assets.scripts(), contains("base.js", "library.js", "chart.js", "parse/b.js", "render/a.js"));
    }

    @Test
    public void testElementWithoutOtherNamesIsFoundByItsTagOnly() throws IOException
    {
        assertThat(SharedAssets.load(plugins, "ppRender.plain()").scripts(),
                        contains("base.js", "parse/b.js", "render/a.js"));
        assertThat(SharedAssets.load(plugins, "'<pp-plain>'").scripts(),
                        contains("base.js", "plain.js", "parse/b.js", "render/a.js"));
    }

    @Test
    public void testPageOfTheApplicationGetsTheElementsWithoutTheCodeOfThePlugins()
    {
        SharedAssets assets = SharedAssets.forOwnPage(plugins);

        assertThat(assets.styles(), contains("base.css"));
        assertThat(assets.scripts(), contains("base.js"));
    }

    @Test
    public void testPageOfTheApplicationIsMadeWithoutElementsThatCannotBeRead() throws IOException
    {
        assertThat(SharedAssets.forOwnPage(null), is(SharedAssets.NONE));

        // not one half of them: a style without its script would hide what is in the tabs
        Files.delete(plugins.resolve("shared/web/base.js"));
        assertThat(SharedAssets.forOwnPage(plugins), is(SharedAssets.NONE));

        write(plugins.resolve("shared/web/assets.json"), "{ broken");
        assertThat(SharedAssets.forOwnPage(plugins), is(SharedAssets.NONE));
    }

    @Test
    public void testUnknownFolderOffersNothing() throws IOException
    {
        SharedAssets assets = SharedAssets.load(null, "pp-chart");

        assertThat(assets.styles(), is(empty()));
        assertThat(assets.scripts(), is(empty()));
    }
}
