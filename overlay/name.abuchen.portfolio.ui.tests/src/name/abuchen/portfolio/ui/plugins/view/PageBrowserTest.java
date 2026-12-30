package name.abuchen.portfolio.ui.plugins.view;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.is;

import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import org.eclipse.jface.dialogs.IDialogConstants;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import name.abuchen.portfolio.ui.plugins.page.TestBrowser;
import name.abuchen.portfolio.ui.plugins.state.PluginState;

@SuppressWarnings("nls")
public class PageBrowserTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    @Test
    public void testThatThePluginCanBeOpenForTwoFiles()
    {
        Display display = TestBrowser.display();
        Shell shell = new Shell(display);
        try
        {
            Path state = PluginState.fileOf(folder.getRoot().toPath(), "example");
            List<String> failures = new ArrayList<>();
            PageBrowser one = new PageBrowser(shell, shell, null);
            one.keepStateIn(state, failures::add);
            PageBrowser two = new PageBrowser(shell, shell, null);
            two.keepStateIn(state, failures::add);

            // both are made before one of them keeps something
            one.show(keepingLater("one", 500));
            two.show(keepingLater("two", 1500));
            TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> PluginState.read(state).contains("two"));

            assertThat(PluginState.read(state), is("{\"one\":1,\"two\":1}"));
            assertThat(failures.isEmpty(), is(true));
        }
        finally
        {
            shell.dispose();
        }
    }

    /** a page like those of the plugins: it writes all it knows, with its own entry changed */
    private static String keepingLater(String key, int millis)
    {
        return "<!DOCTYPE html><html><body><script>setTimeout(function () { var state = window.ppState || {}; state."
                        + key + " = 1; ppSaveState(JSON.stringify(state)); }, " + millis + ");</script></body></html>";
    }

    /** A page that is loaded again starts at its top, and what was clicked in it is gone. */
    @Test
    public void testThatAPageIsLoadedOnlyIfItLooksDifferent()
    {
        Display display = TestBrowser.display();
        Shell shell = new Shell(display);
        try
        {
            List<String> loaded = new ArrayList<>();
            PageBrowser page = new PageBrowser(shell, shell, null);
            page.provide("ppTestLoaded", arguments -> loaded.add(arguments[0]));

            page.show(named("one"));
            TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> loaded.size() == 1);
            page.show(named("one"));
            page.changedTo(named("two"));
            page.show(named("two"));
            TestBrowser.runFor(display, Duration.ofMillis(500));
            assertThat(loaded, contains("one"));

            page.show(named("one"));
            TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> loaded.size() == 2);
            page.startOver();
            page.show(named("one"));
            TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> loaded.size() == 3);
            assertThat(loaded, contains("one", "one", "one"));
        }
        finally
        {
            shell.dispose();
        }
    }

    /** a page that says when it is loaded */
    private static String named(String name)
    {
        return "<!DOCTYPE html><html><body><script>ppFrame.call('ppTestLoaded', '" + name
                        + "');</script></body></html>";
    }

    @Test
    public void testThatNoKeyOpensALinkByAccident()
    {
        Display display = TestBrowser.display();
        Shell shell = new Shell(display);
        try
        {
            List<String> selected = new ArrayList<>();
            // put off again and again below, until the open dialog keeps that loop waiting
            Runnable answer = () -> {
                for (Shell dialog : shell.getShells())
                {
                    selected.add(dialog.getDefaultButton().getText());
                    dialog.close();
                }
            };

            new PageBrowser(shell, shell, null).show("<!DOCTYPE html><html><body><script>"
                            + "ppFrame.call('ppOpenLink', 'https://example.com/');</script></body></html>");
            TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> {
                display.timerExec(200, answer);
                return !selected.isEmpty();
            });
            display.timerExec(-1, answer);

            assertThat(selected, contains(IDialogConstants.NO_LABEL));
        }
        finally
        {
            shell.dispose();
        }
    }

    @Test
    public void testAddressesThatCanBeOpened()
    {
        for (String address : new String[] { "https://example.com/page?a=b#c", "http://example.com",
                        "HTTPS://EXAMPLE.COM", "mailto:someone@example.com" })
            assertThat(address, PageBrowser.canBeOpened(address), is(true));
    }

    @Test
    public void testAddressesThatAreNotOpened()
    {
        for (String address : new String[] { null, "", "about:blank", "file:///etc/passwd", "javascript:alert(1)",
                        "data:text/html,x", "smb://example.com/a", "example.com", "https:example.com", "https://",
                        // turns the text after it around, and a letter that looks like another one
                        "https://example.com/\u202egpj.exe", "https://example.com/p\u0430ge",
                        // a part of the address would not be seen, or looks like another one
                        "https://example.com/\n\n\nhidden", "https://example.com/ hidden", "https://ex\u0430mple.com",
                        "https://example.com/" + "a".repeat(1000) })
            assertThat(address, PageBrowser.canBeOpened(address), is(false));
    }
}
