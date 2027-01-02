package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.hamcrest.Matchers.stringContainsInOrder;

import java.io.IOException;
import java.nio.file.Path;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;
import org.junit.Test;

import name.abuchen.portfolio.ui.plugins.check.HtmlCheck;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder.File;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder.Folder;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Entry;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Group;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Listing;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Status;
import name.abuchen.portfolio.ui.plugins.registry.SharedAssets;
import name.abuchen.portfolio.ui.plugins.registry.Versions;

@SuppressWarnings("nls")
public class PluginOverviewPageTest
{
    private static final Path FOLDER = Path.of("plugins").toAbsolutePath();

    private static final Versions VERSIONS = new Versions("1.2.3", null, null, null, null);

    private static final SharedAssets ELEMENTS = new SharedAssets(List.of("a { }"), List.of("made();"));

    private static Listing listing(String... problems)
    {
        Entry plugin = new Entry("example", "Example", "", FOLDER.resolve("a.py"), Set.of(), Duration.ofSeconds(60),
                        null, FOLDER, false, true);
        return new Listing(FOLDER, FOLDER, List.of(new Group("Group", "", List.of(plugin))), Status.LOADED,
                        List.of(problems), LocalTime.NOON);
    }

    /** two folders with a file of this name in each */
    private static LocalFolder local(String name)
    {
        List<File> files = List.of(new File(name, 1, Instant.EPOCH));
        return new LocalFolder(FOLDER, new Folder("local", List.of(new Folder("one", List.of(), files, true, false),
                        new Folder("two", List.of(), files, true, false)), List.of(), true, false), true);
    }

    @Test
    public void testThreeTabsWithTheirContent()
    {
        String html = PluginOverviewPage.of(listing(), VERSIONS, local("state.json"), ELEMENTS);

        assertThat(html, stringContainsInOrder("<pp-tabs><pp-tab label=\"Build\">", "1.2.3",
                        "</pp-tab><pp-tab label=\"Add/Remove\">", "value=\"example\"",
                        "</pp-tab><pp-tab label=\"Workspace\" id=\"files\">", "state.json", "</pp-tab></pp-tabs>"));
        assertThat(HtmlCheck.of(html).isValid(), is(true));
    }

    @Test
    public void testAProblemIsShownFirst()
    {
        String selected = "<pp-tab label=\"Add/Remove\" selected>";

        assertThat(PluginOverviewPage.of(listing("a problem"), VERSIONS, null, ELEMENTS), containsString(selected));
        assertThat(PluginOverviewPage.of(listing(), VERSIONS, null, ELEMENTS), not(containsString(" selected>")));
    }

    @Test
    public void testWithoutPluginsThePageSaysOnlyThat()
    {
        Listing missing = new Listing(FOLDER, FOLDER, List.of(), Status.NO_LIST, List.of(), LocalTime.NOON);
        Listing unknown = new Listing(null, null, List.of(), Status.NO_FOLDER, List.of(), LocalTime.NOON);

        for (Listing listing : List.of(missing, unknown))
        {
            String html = PluginOverviewPage.of(listing, VERSIONS, local("state.json"), SharedAssets.NONE);

            assertThat(html, containsString("<body><p class=\"problem\">"));
            assertThat(html, not(containsString("<pp-tab")));
            assertThat(HtmlCheck.of(html).isValid(), is(true));
        }
    }

    /** The script can make a tab only of what is there, and its style has the last word. */
    @Test
    public void testTheElementsOfThePluginsAreUsed()
    {
        String html = PluginOverviewPage.of(listing(), VERSIONS, null, ELEMENTS);

        assertThat(html, stringContainsInOrder("body { margin: 2em; }", "<style>a { }</style>", "</head>",
                        "</pp-tabs>", "<script>made();</script></body>"));
        assertThat(html, not(containsString("attr(label)")));
    }

    /** The rest of the file would otherwise be shown as text. */
    @Test
    public void testAClosingTagInAFileDoesNotEndItsElement()
    {
        String html = PluginOverviewPage.of(listing(), VERSIONS, null,
                        new SharedAssets(List.of("a { content: '</style>'; }"), List.of("made('</SCRIPT>');")));

        assertThat(html, containsString("<style>a { content: '<\\/style>'; }</style>"));
        assertThat(html, containsString("<script>made('<\\/SCRIPT>');</script>"));
    }

    @Test
    public void testWithoutTheElementsEveryTabHasItsName()
    {
        String html = PluginOverviewPage.of(listing(), VERSIONS, null, SharedAssets.NONE);

        assertThat(html, containsString("pp-tab::before { content: attr(label);"));
        assertThat(HtmlCheck.of(html).isValid(), is(true));
    }

    @Test
    public void testAClickNamesThePluginAndNewFilesReplaceTheOldOnes() throws IOException
    {
        // clicks a checkbox and closes a folder, then tells what the page looks like after the message
        String script = """
                        document.querySelector('input').click();
                        document.querySelectorAll('details')[1].open = false;
                        ppFrame.listen(function (message) {
                          if (!message.files) return;
                          var tab = document.getElementById('files');
                          ppFrame.call('ppTestLook', tab.querySelector('.entry:not(.titles) .name').textContent,
                            Array.from(tab.querySelectorAll('details'), (folder) => folder.open).join());
                        });
                        """;
        Display display = TestBrowser.display();
        Shell shell = new Shell(display);
        try
        {
            List<String> clicked = new ArrayList<>();
            List<String> looks = new ArrayList<>();
            SandboxBrowser browser = new SandboxBrowser(shell);
            browser.provide(PluginOverviewPage.ENABLE_FUNCTION, arguments -> clicked.add(String.join(" ", arguments)));
            browser.provide("ppTestLook", arguments -> looks.add(String.join(" ", arguments)));

            browser.show(browser.sandboxed("", PluginOverviewPage.of(listing(), VERSIONS, local("old.json"),
                            new SharedAssets(List.of(), List.of(script)))));
            TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> !clicked.isEmpty());
            assertThat(clicked, contains("example false"));

            browser.tell(PluginOverviewPage.newFiles(local("<new>.json")));
            TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> !looks.isEmpty());
            assertThat(looks, contains("<new>.json true,false,true"));
        }
        finally
        {
            shell.dispose();
        }
    }
}
