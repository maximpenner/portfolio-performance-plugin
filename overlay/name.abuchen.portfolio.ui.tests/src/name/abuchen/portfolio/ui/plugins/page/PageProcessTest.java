package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.lessThan;
import static org.junit.Assume.assumeThat;

import java.io.IOException;
import java.lang.reflect.Field;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import org.eclipse.swt.SWT;
import org.eclipse.swt.browser.Browser;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;

@SuppressWarnings("nls")
public class PageProcessTest
{
    private Display display;
    private Shell shell;
    private List<ProcessHandle> before;

    @Before
    public void setUp()
    {
        // only there does the browser run a page in a child of this process
        assumeThat(SWT.getPlatform(), is("gtk"));

        display = TestBrowser.display();
        shell = new Shell(display);
        before = ProcessHandle.current().children().toList();
    }

    @After
    public void tearDown()
    {
        if (shell != null)
            shell.dispose();
    }

    private List<ProcessHandle> added()
    {
        return ProcessHandle.current().children()
                        .filter(child -> child.info().command().orElse("").endsWith("WebKitWebProcess"))
                        .filter(child -> !before.contains(child)).toList();
    }

    @Test
    public void testThatAPageWithoutAnEndIsStopped() throws IOException
    {
        SandboxBrowser browser = new SandboxBrowser(shell);
        // as in Portfolio Performance: the browser starts the process for the functions, not for the page
        browser.provide("ppAnything", arguments -> {
        });
        TestBrowser.runFor(display, Duration.ofMillis(500));
        browser.show(browser.sandboxed("", "<!DOCTYPE html><html><body><script>while(true){}</script></body></html>"));
        assertThat(added(), hasSize(1));
        TestBrowser.runFor(display, Duration.ofMillis(500));

        long start = System.nanoTime();
        shell.dispose();

        // without help, SWT waits ten seconds for the page
        assertThat(Duration.ofNanos(System.nanoTime() - start), lessThan(Duration.ofSeconds(8)));
        TestBrowser.runUntil(display, Duration.ofSeconds(5), () -> added().isEmpty());
        assertThat(added(), is(empty()));
    }

    @Test
    public void testThatAPageDoesNotGoOnAfterItWasLeft() throws IOException, ReflectiveOperationException
    {
        SandboxBrowser browser = new SandboxBrowser(shell);
        browser.provide("ppAnything", arguments -> {
        });
        // little enough not to be stopped as a page without an end
        browser.show(browser.sandboxed("", "<!DOCTYPE html><html><body><script>setInterval(function () {"
                        + "for (var end = Date.now() + 200; Date.now() < end;);}, 1000);</script></body></html>"));
        assertThat(added(), hasSize(1));
        ProcessHandle page = added().get(0);
        neverRelease(browser.getControl());
        TestBrowser.runFor(display, Duration.ofSeconds(2));

        shell.dispose();
        TestBrowser.runFor(display, Duration.ofSeconds(1));
        Duration used = usedBy(page);
        TestBrowser.runFor(display, Duration.ofSeconds(3));

        assertThat(added(), hasSize(1));
        assertThat(usedBy(page).minus(used), lessThan(Duration.ofMillis(200)));
    }

    /** What SWT does with the first browser of an application, which another test may have made. */
    private static void neverRelease(Browser browser) throws ReflectiveOperationException
    {
        Field implementation = Browser.class.getDeclaredField("webBrowser");
        implementation.setAccessible(true);
        Object webKit = implementation.get(browser);
        Field view = webKit.getClass().getDeclaredField("webView");
        view.setAccessible(true);
        Class.forName("org.eclipse.swt.internal.gtk.OS").getMethod("g_object_ref", long.class).invoke(null,
                        view.getLong(webKit));
    }

    private static Duration usedBy(ProcessHandle page)
    {
        return page.info().totalCpuDuration().orElse(Duration.ZERO);
    }

    @Test
    public void testThatTheEndOfAPageIsNoticed() throws IOException
    {
        List<String> heard = new ArrayList<>();
        SandboxBrowser browser = new SandboxBrowser(shell);
        browser.provide("ppSay", arguments -> heard.add(arguments[0]));
        browser.whenBroken(() -> heard.add("broken"));
        browser.show(browser.sandboxed("", say("first")));
        TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> !heard.isEmpty());

        // another page is no end
        browser.show(browser.sandboxed("", say("second")));
        TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> heard.size() > 1);
        TestBrowser.runFor(display, Duration.ofSeconds(1));
        assertThat(heard, contains("first", "second"));

        added().forEach(ProcessHandle::destroyForcibly);
        TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> heard.size() > 2);
        browser.show(browser.sandboxed("", say("third")));
        TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> heard.size() > 3);
        assertThat(heard, contains("first", "second", "broken", "third"));
    }

    private static String say(String text)
    {
        return "<!DOCTYPE html><html><body><script>ppFrame.call('ppSay','" + text + "');</script></body></html>";
    }

    @Test
    public void testThatAPageWithNothingToDoIsLeftAlone()
    {
        PageProcess process = new PageProcess();
        Browser browser = new Browser(shell, SWT.NONE);
        process.startedBy(() -> browser.setText("<p>x</p>"));
        assertThat(added(), hasSize(1));
        TestBrowser.runFor(display, Duration.ofMillis(500));

        process.endIfBusy();
        TestBrowser.runFor(display, Duration.ofSeconds(3));

        assertThat(added(), hasSize(1));
    }
}
