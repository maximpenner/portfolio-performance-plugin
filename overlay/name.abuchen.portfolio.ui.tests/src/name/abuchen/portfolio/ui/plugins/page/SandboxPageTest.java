package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.greaterThan;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.lessThan;
import static org.hamcrest.Matchers.not;

import java.io.IOException;
import java.util.List;

import org.junit.Test;

/** What the page is made of; whether it holds is shown by {@link SandboxBrowserTest}. */
@SuppressWarnings("nls")
public class SandboxPageTest
{
    /** @return the document in the frame, as the browser reads it */
    private static String frameOf(String page)
    {
        String start = " srcdoc=\"";
        int position = page.indexOf(start) + start.length();
        return page.substring(position, page.indexOf('"', position)).replace("&quot;", "\"").replace("&amp;", "&");
    }

    /** @return the page around the frame, without the document in it */
    private static String outerOf(String page)
    {
        int position = page.indexOf(" srcdoc=\"") + " srcdoc=\"".length();
        return page.substring(0, position) + page.substring(page.indexOf('"', position));
    }

    @Test
    public void testThatTheFrameMayOnlyRunScripts() throws IOException
    {
        String page = SandboxPage.ofPlugin("", "<!DOCTYPE html><html></html>", List.of());

        assertThat(outerOf(page), containsString("<iframe id=\"pp-frame\" sandbox=\"allow-scripts\" srcdoc=\"\">"));
    }

    @Test
    public void testThatThePolicyIsInFrontOfThePlugin() throws IOException
    {
        // a page that looks as if it had a head of its own, and one that tries to end the frame
        for (String html : new String[] { "<!-- <head> --><!DOCTYPE html><html><head></head></html>",
                        "\"></iframe><script>parent.stolen()</script>", "&quot;></iframe>" })
        {
            String page = SandboxPage.ofPlugin("", html, List.of());
            String frame = frameOf(page);

            assertThat(frame.indexOf("<!DOCTYPE html><meta http-equiv=\"Content-Security-Policy\""), is(0));
            assertThat(frame.indexOf("default-src 'none'"), is(lessThan(100)));
            assertThat(frame.indexOf(SandboxPage.harmless(html)),
                            is(greaterThan(frame.indexOf("window.ppFrame"))));
            // the page around it does not depend on the plugin
            assertThat(outerOf(page), is(outerOf(SandboxPage.ofPlugin("", "", List.of()))));
        }
    }

    @Test
    public void testThatOnlyTheNamedFunctionsAreAllowed() throws IOException
    {
        assertThat(SandboxPage.ofPlugin("", "", List.of("ppOne", "ppTwo")),
                        containsString("ppSandbox.allow([\"ppOne\",\"ppTwo\"]);"));
    }

    @Test
    public void testThatForbiddenElementsBecomeText()
    {
        for (String tag : new String[] { "<link rel=x>", "<LINK/rel=x>", "<link\nrel=x>", "<link>", "<iframe src=x>",
                        "<frame >", "<frameset>", "<object data=x>", "<embed/>" })
            assertThat(tag, SandboxPage.harmless("a" + tag), is("a&lt;" + tag.substring(1)));

        // no tags of these elements
        for (String text : new String[] { "<linker>", "<p>link</p>", "a < link", "</link>", "<pp-link>" })
            assertThat(text, SandboxPage.harmless(text), is(text));
    }

    @Test
    public void testThatScriptsOfThePageAreMarked()
    {
        assertThat(SandboxPage.harmless("<script>a</script>"), is("<script nonce=pp>a</script>"));
        assertThat(SandboxPage.harmless("<SCRIPT >a</SCRIPT>"), is("<script nonce=pp >a</SCRIPT>"));
        assertThat(SandboxPage.harmless("<script type=\"application/json\" id=\"a\" data-b=\"$1\\\">"),
                        is("<script nonce=pp type=\"application/json\" id=\"a\" data-b=\"$1\\\">"));
    }

    @Test
    public void testThatOtherScriptsBecomeText()
    {
        for (String tag : new String[] { "<script src=\"a.js\">", "<script type=module>", "<script/>",
                        "<script type=\"specul&#97;tionrules\">", "<script type=\"speculationrules\">",
                        "<script id=\"a\"src=\"b\">", "<script id='a>'>" })
        {
            String text = SandboxPage.harmless(tag);
            assertThat(tag, text, is("&lt;" + tag.substring(1)));
            assertThat(tag, text, not(containsString("nonce")));
        }
    }
}
