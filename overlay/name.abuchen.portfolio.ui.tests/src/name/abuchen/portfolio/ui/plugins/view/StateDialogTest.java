package name.abuchen.portfolio.ui.plugins.view;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;

import java.time.Duration;

import org.eclipse.swt.custom.StyledText;
import org.eclipse.swt.widgets.Composite;
import org.eclipse.swt.widgets.Control;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Label;
import org.eclipse.swt.widgets.Shell;
import org.junit.Test;

import name.abuchen.portfolio.ui.plugins.page.TestBrowser;
import name.abuchen.portfolio.ui.plugins.state.PluginState;

@SuppressWarnings("nls")
public class StateDialogTest
{
    /** what is far too slow takes minutes; the rest is for a slow computer */
    private static final long LIMIT_MILLIS = 20_000;

    private static final String SOURCE = "Kept in R&&D:\n" + "/a/long/path".repeat(15);

    private static <T extends Control> T find(Composite parent, Class<T> type)
    {
        for (Control child : parent.getChildren())
        {
            if (type.isInstance(child))
                return type.cast(child);

            T found = child instanceof Composite composite ? find(composite, type) : null;
            if (found != null)
                return found;
        }
        return null;
    }

    private static void show(String state)
    {
        Display display = TestBrowser.display();
        Shell parent = new Shell(display);
        StateDialog dialog = new StateDialog(parent, SOURCE, state);
        dialog.setBlockOnOpen(false);
        try
        {
            dialog.open();
            TestBrowser.runFor(display, Duration.ofMillis(200));

            StyledText text = find(dialog.getShell(), StyledText.class);
            assertThat(text.getText().equals(state), is(true));
            assertThat(text.getEditable(), is(false));
            assertThat(find(dialog.getShell(), Label.class).getText(), is(SOURCE));

            // the lines above the state take the place they need, and no more
            assertThat(dialog.getShell().getSize().y < 700, is(true));
        }
        finally
        {
            dialog.close();
            parent.dispose();
        }
    }

    @Test
    public void testStateIsShownAsItIs()
    {
        show("{\n  \"limit\": 1000,\n  \"name\": \"<S&P> äöü\"\n}\n");
    }

    @Test
    public void testLongestStateIsShownWithoutAPause()
    {
        long start = System.nanoTime();

        // one value per line, and all in one line
        show("[\n" + "  1,\n".repeat(PluginState.MAX_CHARS / 5) + "  1\n]\n");
        show("[" + "1,".repeat(PluginState.MAX_CHARS / 2 - 2) + "1]\n");

        assertThat(Duration.ofNanos(System.nanoTime() - start).toMillis() < LIMIT_MILLIS, is(true));
    }
}
