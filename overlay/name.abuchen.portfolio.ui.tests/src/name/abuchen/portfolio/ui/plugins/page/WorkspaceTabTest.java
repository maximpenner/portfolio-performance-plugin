package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;

import java.nio.file.Path;
import java.text.NumberFormat;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;

import org.junit.Test;

import name.abuchen.portfolio.money.Values;
import name.abuchen.portfolio.ui.plugins.check.HtmlCheck;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder.File;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder.Folder;

@SuppressWarnings("nls")
public class WorkspaceTabTest
{
    private static final Path PATH = Path.of("local").toAbsolutePath();

    private static final LocalDateTime CHANGED = LocalDateTime.of(2026, 12, 26, 10, 20, 50);

    private static final String NAMES_ONLY = "The list below shows only file names";

    private static final String EMPTY = "This folder is still empty.";

    private static File file(String name, long size)
    {
        Instant changed = CHANGED.atZone(ZoneId.systemDefault()).toInstant();
        return new File(name, size, changed);
    }

    /** a file as the tree shows it */
    private static String entry(String name, String size)
    {
        return "<div class=\"entry\"><span class=\"name\">" + name + "</span><span class=\"size\">" + size
                        + "</span><span class=\"changed\">" + Values.DateTime.format(CHANGED) + "</span></div>";
    }

    /** every tab names the folder, whatever is in it */
    private static String tab(Folder content, boolean isComplete)
    {
        String html = WorkspaceTab.of(new LocalFolder(PATH, content, isComplete));

        assertThat(html, containsString("<span class=\"path\">" + PATH + "</span>"));
        assertThat(HtmlCheck.of(PluginPages.page(html)).isValid(), is(true));
        return html;
    }

    @Test
    public void testFilesAreInTheirFolders()
    {
        Folder state = new Folder("state", List.of(), List.of(file("state.json", 1234567)), true, false);
        Folder plugin = new Folder("<b>", List.of(state), List.of(file("\"a\" & b", 0)), true, false);
        String html = tab(new Folder("local", List.of(plugin), List.of(file("sidebar.json", 41)), true, false),
                        true);

        // folders before files, and each folder ends after its content
        assertThat(html, containsString("<details open data-path=\"local\"><summary>local/</summary>"
                        + "<details open data-path=\"local/&lt;b&gt;\"><summary>&lt;b&gt;/</summary>"
                        + "<details open data-path=\"local/&lt;b&gt;/state\"><summary>state/</summary>"
                        + entry("state.json", NumberFormat.getIntegerInstance().format(1234567)) + "</details>"
                        + entry("&quot;a&quot; &amp; b", "0") + "</details>" //
                        + entry("sidebar.json", "41") + "</details>"));
        assertThat(html, not(containsString(EMPTY)));
        assertThat(html, containsString(NAMES_ONLY));
        assertThat(html, not(containsString("Only the first")));
        assertThat(html, not(containsString("class=\"problem\"")));
    }

    @Test
    public void testFolderWithoutFilesIsSaidToHaveNone()
    {
        for (Folder content : new Folder[] { null, new Folder("local", List.of(), List.of(), true, false) })
        {
            assertThat(tab(content, true), containsString(EMPTY));
            assertThat(tab(content, true), not(containsString("<details")));
            // there is no list to explain
            assertThat(tab(content, true), not(containsString(NAMES_ONLY)));
        }
    }

    @Test
    public void testMoreFilesThanAreListedAreMentioned()
    {
        String html = tab(new Folder("local", List.of(), List.of(file("a", 1)), true, false), false);

        assertThat(html, containsString("Only the first "
                        + NumberFormat.getIntegerInstance().format(LocalFolder.MAX_ENTRIES) + " folders and files"));
    }

    @Test
    public void testFolderThatCannotBeReadSaysSoInItsPlace()
    {
        String closed = "/ <span class=\"problem\">cannot be read</span></summary></details>";

        Folder inner = new Folder("closed", List.of(), List.of(), false, false);
        assertThat(tab(new Folder("local", List.of(inner), List.of(), true, false), true),
                        containsString("<summary>closed" + closed));

        // nobody knows whether it has files
        String html = tab(new Folder("local", List.of(), List.of(), false, false), true);
        assertThat(html, containsString("<summary>local" + closed));
        assertThat(html, not(containsString(EMPTY)));
    }

    /** It cannot be opened or closed: there is nothing to see in it. */
    @Test
    public void testTestFolderIsOneLineThatSaysWhatItIs()
    {
        Folder test = new Folder("check-<b>", List.of(), List.of(), true, true);
        String html = tab(new Folder("local", List.of(test), List.of(), true, false), true);

        assertThat(html, containsString("<details open data-path=\"local\"><summary>local/</summary>"
                        + "<div class=\"entry\"><span class=\"name\">check-&lt;b&gt;/ "
                        + "<span class=\"test\">test content, not listed</span></span></div></details>"));
        assertThat(html, not(containsString(EMPTY)));
    }

    @Test
    public void testUnknownFolderIsAProblem()
    {
        assertThat(WorkspaceTab.of(null), containsString(
                        "<p class=\"problem\">This build does not know where the plugins are."));
    }
}
