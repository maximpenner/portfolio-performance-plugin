package name.abuchen.portfolio.ui.plugins.page;

import java.time.Duration;
import java.util.function.BooleanSupplier;

import org.eclipse.swt.SWTError;
import org.eclipse.swt.SWTException;
import org.eclipse.swt.browser.Browser;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;
import org.junit.AssumptionViolatedException;

/**
 * For tests that need the real browser. They are skipped where there is none,
 * and no window is opened.
 */
@SuppressWarnings("nls")
public final class TestBrowser
{
    private TestBrowser()
    {
    }

    public static Display display()
    {
        try
        {
            Display display = Display.getDefault();
            Shell shell = new Shell(display);
            try
            {
                new Browser(shell, 0);
            }
            finally
            {
                shell.dispose();
            }
            return display;
        }
        catch (SWTError | SWTException | UnsatisfiedLinkError e)
        {
            throw new AssumptionViolatedException("no browser on this system", e);
        }
    }

    /**
     * Lets the browser work until the condition is met.
     *
     * @return false if it was not met in this time
     */
    public static boolean runUntil(Display display, Duration limit, BooleanSupplier isDone)
    {
        long end = System.nanoTime() + limit.toNanos();
        // wakes the display, which would otherwise wait for the browser alone
        Runnable[] tick = new Runnable[1];
        tick[0] = () -> {
            if (System.nanoTime() < end + 1_000_000_000L)
                display.timerExec(20, tick[0]);
        };
        display.timerExec(20, tick[0]);

        while (!isDone.getAsBoolean() && System.nanoTime() < end)
        {
            if (!display.readAndDispatch())
                display.sleep();
        }

        display.timerExec(-1, tick[0]);
        return isDone.getAsBoolean();
    }

    public static void runFor(Display display, Duration time)
    {
        runUntil(display, time, () -> false);
    }
}
