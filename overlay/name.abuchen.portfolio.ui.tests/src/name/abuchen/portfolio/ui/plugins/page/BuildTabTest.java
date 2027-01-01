package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;

import java.time.LocalDateTime;
import java.time.ZoneId;

import org.junit.Test;

import name.abuchen.portfolio.money.Values;
import name.abuchen.portfolio.ui.plugins.check.HtmlCheck;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;
import name.abuchen.portfolio.ui.plugins.registry.Versions;
import name.abuchen.portfolio.ui.plugins.registry.Versions.Commit;

@SuppressWarnings("nls")
public class BuildTabTest
{
    private static final LocalDateTime COMMITTED = LocalDateTime.of(2026, 12, 26, 10, 20, 50);

    private static Commit commit(String hash, String link, boolean isChanged)
    {
        return new Commit(hash, COMMITTED.atZone(ZoneId.systemDefault()).toOffsetDateTime(), link, isChanged);
    }

    @Test
    public void testVersionsAreNamed()
    {
        String html = BuildTab.of(new Versions("1.2.3",
                        commit("0123abcd", "https://example.com/commit/0123abcd", false), "4.5.6",
                        commit("4567cdef", null, true), "2.7.0"));

        String time = "<td>" + Values.DateTime.format(COMMITTED) + "</td>";
        assertThat(html, containsString("<td>Portfolio Performance</td><td>1.2.3</td>"
                        + "<td><a href=\"https://example.com/commit/0123abcd\">0123abcd</a></td>" + time));
        assertThat(html, containsString("<td>Plugin system</td><td>4.5.6</td><td>4567cdef<br>"
                        + "<span class=\"note\">plus uncommitted changes in overlay/ or patches/</span></td>"
                        + time));
        assertThat(html, not(containsString("unknown")));
        assertThat(HtmlCheck.of(PluginPages.page(html)).isValid(), is(true));
    }

    @Test
    public void testInputAndSharedLibraryAreShownAsPartsOfThePluginSystem()
    {
        String html = BuildTab.of(new Versions("1.2.3", null, "4.5.6", null, "2.7.0"));

        assertThat(html, containsString("<td>Plugin system</td><td>4.5.6</td><td>unknown</td><td></td></tr>"
                        + "<tr><td class=\"part\">Input for plugins (apiVersion)</td><td>" + PluginInput.API_VERSION
                        + "</td><td></td><td></td></tr>"
                        + "<tr><td class=\"part\">Shared library (plugins/shared/)</td><td>2.7.0</td>"));
    }

    @Test
    public void testVersionThatIsNotKnownIsSaidToBeUnknown()
    {
        String html = BuildTab.of(new Versions("1.2.3", null, null, new Commit("4567cdef", null, null, false), null));

        assertThat(html, containsString("<td>1.2.3</td><td>unknown</td>"));
        assertThat(html, containsString("<td>Plugin system</td><td>unknown</td><td>4567cdef</td><td>unknown</td>"));
        assertThat(html, containsString("Shared library (plugins/shared/)</td><td>unknown</td>"));
        assertThat(HtmlCheck.of(PluginPages.page(html)).isValid(), is(true));
    }
}
