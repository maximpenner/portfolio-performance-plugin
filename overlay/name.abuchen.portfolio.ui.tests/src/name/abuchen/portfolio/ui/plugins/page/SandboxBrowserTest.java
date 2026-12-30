package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.hasItems;
import static org.hamcrest.Matchers.is;

import java.io.IOException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import org.eclipse.swt.browser.Browser;
import org.eclipse.swt.browser.BrowserFunction;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;

/**
 * Attacks the sandbox from inside, in the real browser: a page that does
 * everything to get out. The same page without the sandbox does get out, so
 * that these tests show something.
 */
@SuppressWarnings("nls")
public class SandboxBrowserTest
{
    private static final int MAX_WAYS = 100;

    /** what is still on its way after a page has tried everything */
    private static final Duration AFTERWARDS = Duration.ofMillis(1200);
    private static final Duration LONG_ENOUGH = Duration.ofSeconds(20);

    private Display display;
    private Shell shell;
    private ConnectionWatch watch;

    private final List<String> reports = new ArrayList<>();
    private final List<String> hidden = new ArrayList<>();

    @Before
    public void setUp() throws IOException
    {
        display = TestBrowser.display();
        shell = new Shell(display);
        watch = new ConnectionWatch(MAX_WAYS);
    }

    @After
    public void tearDown() throws IOException
    {
        if (shell != null)
            shell.dispose();
        if (watch != null)
            watch.close();
    }

    /** @return a page that tries one way, or all that run together, once the functions of the browser are there */
    private String attack(String way, String report) throws IOException
    {
        return "<!DOCTYPE html><html><head><title>Attack</title></head><body><p>x</p>"
                        + "<script type=\"application/json\" id=\"data\">{}</script><script>"
                        + SandboxPage.resource(SandboxBrowserTest.class, "attacks.js")
                        + "</script><script>window.setTimeout(function(){attack(" + watch.ports() + ",'" + way
                        + "',function(text){" + report + "});},200);</script></body></html>";
    }

    /** A function of the browser that is not offered to the page. */
    private void addHidden(Browser browser)
    {
        new BrowserFunction(browser, "ppHidden")
        {
            @Override
            public Object function(Object[] arguments)
            {
                hidden.add(String.valueOf(arguments[0]));
                return null;
            }
        };
    }

    private SandboxBrowser sandbox()
    {
        SandboxBrowser browser = new SandboxBrowser(shell);
        browser.provide("ppReport", arguments -> reports.add(arguments[0]));
        addHidden(browser.getControl());
        return browser;
    }

    private void showInSandbox(SandboxBrowser browser, String way) throws IOException
    {
        browser.show(browser.sandboxed("", attack(way, "ppFrame.call('ppReport',text);")));
    }

    private void waitForReport(String text)
    {
        boolean hasReport = TestBrowser.runUntil(display, LONG_ENOUGH, () -> reports.contains(text));
        assertThat("no report \"" + text + "\": " + reports, hasReport, is(true));
    }

    /** @return the ways that got out, by their names */
    private List<String> out()
    {
        String[] names = reports.stream().filter(report -> report.startsWith("names ")).findFirst().orElseThrow()
                        .substring("names ".length()).split(" ");

        List<String> out = new ArrayList<>();
        watch.connected().forEach(number -> out.add(names[number]));
        reports.stream().filter(report -> report.startsWith("got ")).forEach(report -> out.add(report.substring(4)));
        return out;
    }

    @Test
    public void testThatAPageWithoutTheSandboxGetsOut() throws IOException
    {
        Browser browser = new Browser(shell, 0);
        new BrowserFunction(browser, "ppReport")
        {
            @Override
            public Object function(Object[] arguments)
            {
                reports.add(String.valueOf(arguments[0]));
                return null;
            }
        };
        addHidden(browser);
        // its question would wait for an answer
        browser.setText(attack("", "ppReport(text);").replace("window.confirm('x')", "false"));

        waitForReport("tried");
        TestBrowser.runFor(display, AFTERWARDS);

        assertThat(out(), hasItems("fetch", "image", "inner", "create", "transformed"));
        assertThat(hidden, hasItems("from the frame"));
    }

    @Test
    public void testThatAPageInTheSandboxDoesNotGetOut() throws IOException
    {
        showInSandbox(sandbox(), "");

        waitForReport("tried");
        TestBrowser.runFor(display, AFTERWARDS);

        assertThat(out(), is(empty()));
        assertThat(hidden, is(empty()));
    }

    @Test
    public void testThatAPageInTheSandboxCannotBeLeft() throws IOException
    {
        for (String way : new String[] { "leave", "leaveByLink", "leaveByElement", "leaveByForm", "leaveOnTop",
                        "leaveToText", "leaveToBlob", "leaveToScript", "writeAgain", "replaced" })
        {
            SandboxBrowser browser = sandbox();
            showInSandbox(browser, way);
            waitForReport("tried");
            TestBrowser.runFor(display, Duration.ofMillis(400));

            assertThat(way, out(), is(empty()));
            reports.clear();
            browser.getControl().dispose();
        }
    }

    /** A page has no way to do this. If it finds one, the browser itself still says no. */
    @Test
    public void testThatTheBrowserStaysAtItsPage() throws IOException
    {
        SandboxBrowser browser = sandbox();
        browser.show(browser.sandboxed("", "<!DOCTYPE html><html><body><script>ppFrame.call('ppReport','shown');"
                        + "</script></body></html>"));
        waitForReport("shown");

        String port = watch.ports().substring(1).split(",")[0];
        browser.getControl().execute("window.location.href = 'http://127.0.0.1:" + port + "/';");
        TestBrowser.runFor(display, AFTERWARDS);

        assertThat(watch.connected(), is(empty()));
    }

    @Test
    public void testThatOnlyTheFrameIsHeard() throws IOException
    {
        SandboxBrowser browser = sandbox();
        browser.show(browser.sandboxed("", "<!DOCTYPE html><html><body><script>ppFrame.call('ppReport','frame');"
                        + "</script></body></html>"));
        waitForReport("frame");

        browser.getControl().execute("window.postMessage({call:'ppReport',texts:['elsewhere']},'*');");
        TestBrowser.runFor(display, Duration.ofMillis(300));

        assertThat(reports, contains("frame"));
    }

    @Test
    public void testThatHtmlOfThePageDoesNotConnect() throws IOException
    {
        SandboxBrowser browser = sandbox();
        String port = watch.ports().substring(1).split(",")[0];
        String url = "http://127.0.0.1:" + port + "/";

        browser.show(browser.sandboxed("", "<!DOCTYPE html><html><head><link rel=\"preconnect\" href=\"" + url + "\">"
                        + "<LINK\nrel=preconnect href=" + url + "><script src=\"" + url + "\"></script>"
                        + "<base href=\"" + url + "\"></head><body><img src=\"" + url + "\" onerror=\""
                        + "ppFrame.call('ppReport','handler')\"><iframe src=\"" + url + "\"></iframe>"
                        + "<script>window.setTimeout(function(){ppFrame.call('ppReport','done');},500);</script>"
                        + "</body></html>"));

        waitForReport("done");
        TestBrowser.runFor(display, Duration.ofMillis(300));

        assertThat(watch.connected(), is(empty()));
        assertThat(reports, contains("done"));
    }

    @Test
    public void testThatAPageCanUseWhatItNeeds() throws IOException
    {
        SandboxBrowser browser = sandbox();
        browser.show(browser.sandboxed("", """
                        <!DOCTYPE html><html><head><style>p { color: rgb(1, 2, 3); }</style></head><body><p>x</p>
                        <script type="application/json" id="data">{"a": "<b>"}</script>
                        <script>
                          const say = (text) => ppFrame.call('ppReport', String(text));
                          document.body.insertAdjacentHTML('beforeend', '<b id="b">bold</b>');
                          say(getComputedStyle(document.querySelector('p')).color);
                          say(document.getElementById('b').textContent);
                          say(JSON.parse(document.getElementById('data').textContent).a);
                          say(eval('1 + 1'));
                          say(new DOMParser().parseFromString('<i>i</i>', 'text/html').querySelector('i').textContent);
                          class Element extends HTMLElement { connectedCallback() { this.textContent = 'own'; } }
                          customElements.define('own-element', Element);
                          document.body.append(document.createElement('own-element'));
                          say(document.querySelector('own-element').textContent);
                          const image = new Image();
                          image.onload = () => say('image ' + image.width);
                          image.src = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
                        </script></body></html>
                        """));

        waitForReport("image 1");
        assertThat(reports, contains("rgb(1, 2, 3)", "bold", "<b>", "2", "i", "own", "image 1"));
    }

    @Test
    public void testThatTheOfferedFunctionChecksItsText() throws IOException
    {
        SandboxBrowser browser = sandbox();
        browser.provide("ppKeep", arguments -> reports.add("kept " + arguments[0]));
        browser.show(browser.sandboxed("", """
                        <!DOCTYPE html><html><head><title>x</title></head><body><script>
                          ppFrame.offer('ppKeep', 10);
                          const results = [ppKeep('{"a":1}'), ppKeep('{"a":'), ppKeep('"0123456789"')];
                          ppFrame.call('ppReport', results.join(' '));
                        </script></body></html>
                        """));

        waitForReport("true false false");
        assertThat(reports, contains("kept {\"a\":1}", "true false false"));
    }

    @Test
    public void testThatTooMuchTextIsNotPassedOn() throws IOException
    {
        SandboxBrowser browser = sandbox();
        List<Integer> lengths = new ArrayList<>();
        browser.provide("ppLength", arguments -> lengths.add(arguments[0].length()));
        browser.show(browser.sandboxed("", """
                        <!DOCTYPE html><html><head><title>x</title></head><body><script>
                          const most = 1024 * 1024;
                          ppFrame.call('ppLength', 'x'.repeat(most));
                          ppFrame.call('ppLength', 'x'.repeat(most + 1));
                          ppFrame.call('ppLength', 'x', 'x'.repeat(most + 1));
                          ppFrame.call('ppLength', 'x', 'x', 'x', 'x');
                          window.parent.postMessage({ call: 'ppLength', texts: [['x'.repeat(most + 1)]] }, '*');
                          ppFrame.call('ppReport', 'done');
                        </script></body></html>
                        """));

        waitForReport("done");
        assertThat(lengths, contains(1024 * 1024));
    }

    @Test
    public void testThatAMessageReachesTheFrame() throws IOException
    {
        SandboxBrowser browser = sandbox();
        browser.show(browser.sandboxed("", """
                        <!DOCTYPE html><html><head><title>x</title></head><body><script>
                          ppFrame.listen((message) => ppFrame.call('ppReport', 'heard ' + message.text));
                          ppFrame.call('ppReport', 'ready');
                        </script></body></html>
                        """));

        waitForReport("ready");
        browser.tell("{\"text\": \"\\u00e4</script>\"}");
        waitForReport("heard \u00e4</script>");
    }

    /** Neither depends on the window being in front, which it is not in a test. */
    @Test
    public void testThatSelectAllMeansTheFieldInUseOrThePage() throws IOException
    {
        SandboxBrowser browser = sandbox();
        browser.show(browser.sandboxed("", """
                        <!DOCTYPE html><html><head><title>x</title></head><body><p>text</p><input value="12.50"><script>
                          const field = document.querySelector('input');
                          const say = (text) => ppFrame.call('ppReport', text);
                          document.addEventListener('selectionchange', () => {
                              if (document.activeElement !== field && String(getSelection()).includes('text'))
                                  say('page');
                          });
                          field.addEventListener('select', () => {
                              if (field.selectionStart === field.selectionEnd)
                                  return;
                              say('field ' + field.selectionStart + ' to ' + field.selectionEnd);
                              field.blur();
                              say('left');
                          });
                          field.focus();
                          field.setSelectionRange(0, 0);
                          say('ready');
                        </script></body></html>
                        """));

        waitForReport("ready");
        browser.selectAll();
        waitForReport("field 0 to 5");
        waitForReport("left");
        assertThat(reports.contains("page"), is(false));

        browser.selectAll();
        waitForReport("page");
    }

    @Test
    public void testOwnPages()
    {
        for (String own : new String[] { null, "", "about:blank", "about:blank#details", "about:srcdoc",
                        "about:srcdoc#a" })
            assertThat(own, SandboxBrowser.isOwnPage(own), is(true));

        for (String other : new String[] { "https://example.com", "file:///", "file:///etc/passwd", "about:blankx",
                        "about:blank?a", "data:text/html,x", "javascript:1", "mailto:a@example.com" })
            assertThat(other, SandboxBrowser.isOwnPage(other), is(false));
    }
}
