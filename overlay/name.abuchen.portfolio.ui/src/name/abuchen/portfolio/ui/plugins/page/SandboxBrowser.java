package name.abuchen.portfolio.ui.plugins.page;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.function.Consumer;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.eclipse.swt.SWT;
import org.eclipse.swt.browser.Browser;
import org.eclipse.swt.browser.BrowserFunction;
import org.eclipse.swt.browser.LocationListener;
import org.eclipse.swt.widgets.Composite;
import org.eclipse.swt.widgets.Display;

import name.abuchen.portfolio.ui.PortfolioPlugin;

/**
 * A browser that shows nothing but pages in the sandbox, see
 * {@link SandboxPage}, and never leaves them.
 */
public final class SandboxBrowser
{
    /**
     * Half a sign that needs two characters, such as an emoji: a long text is
     * handed over in parts and may be cut there. Text that is not whole does
     * not get through to every browser.
     */
    private static final Pattern HALF_SIGN = Pattern.compile("[\\x{D800}-\\x{DFFF}]"); //$NON-NLS-1$

    private static final class PageFunction extends BrowserFunction
    {
        private final Consumer<String[]> function;

        private PageFunction(Browser browser, String name, Consumer<String[]> function)
        {
            super(browser, name);
            this.function = function;
        }

        @Override
        public Object function(Object[] arguments)
        {
            try
            {
                function.accept(Arrays.stream(arguments).map(String::valueOf).toArray(String[]::new));
            }
            catch (RuntimeException e)
            {
                PortfolioPlugin.log(e);
            }
            return null;
        }
    }

    private final Browser browser;
    private final PageProcess process = new PageProcess();

    private final List<String> functions = new ArrayList<>();

    /**
     * @throws org.eclipse.swt.SWTError
     *             if the system has no browser that can be embedded
     */
    public SandboxBrowser(Composite parent)
    {
        // told before the browser is, which would already wait for a page that is stuck
        parent.addDisposeListener(event -> {
            process.endIfBusy();
            leavePage();
        });

        SecondGraphicsChip.leaveAsleep();
        browser = new Browser(parent, SWT.NONE);
        browser.addLocationListener(
                        LocationListener.changingAdapter(event -> event.doit = isOwnPage(event.location)));
    }

    /**
     * SWT on Linux never releases the first browser of Portfolio Performance:
     * its page would go on running after it was closed.
     */
    private void leavePage()
    {
        if (process.isKnown() && !browser.isDisposed())
            browser.setText(""); //$NON-NLS-1$
    }

    /**
     * @return true for a page that was handed over as text, which has no
     *         address of its own, and for the frame in it; false for
     *         everything a page could lead to
     */
    /* package */ static boolean isOwnPage(String location)
    {
        if (location == null || location.isEmpty())
            return true;

        String address = location.toLowerCase(Locale.ROOT);
        int anchor = address.indexOf('#');
        String page = anchor < 0 ? address : address.substring(0, anchor);
        return page.equals("about:blank") || page.equals("about:srcdoc"); //$NON-NLS-1$ //$NON-NLS-2$
    }

    public Browser getControl()
    {
        return browser;
    }

    /**
     * From now on, the pages can have this function called. A page can call it
     * at any time and with any text, and gets no answer.
     *
     * @param function
     *            called on the UI thread while the browser waits for it: a
     *            dialog has to be opened later
     */
    public void provide(String name, Consumer<String[]> function)
    {
        functions.add(name);
        process.startedBy(() -> new PageFunction(browser, name, function));
    }

    /**
     * The system can end the process of a page, for example when the memory
     * runs out. The browser then shows nothing and answers nothing any more.
     * This is noticed on Linux only.
     *
     * @param action
     *            called on the UI thread, unless the browser is disposed. A
     *            function must have been provided before
     */
    public void whenBroken(Runnable action)
    {
        Display display = browser.getDisplay();
        process.whenEnded(() -> {
            if (!display.isDisposed())
                display.asyncExec(() -> {
                    if (!browser.isDisposed())
                        action.run();
                });
        });
    }

    /** @return true also before {@link #whenBroken} calls back, which can be late */
    public boolean isBroken()
    {
        return process.hasEnded();
    }

    /** @return the page for {@link #show}, with the functions that were provided so far */
    public String sandboxed(String style, String html) throws IOException
    {
        return SandboxPage.ofPlugin(style, html, functions);
    }

    /**
     * @param page
     *            a page made by {@link SandboxPage}
     */
    public void show(String page)
    {
        process.startedBy(() -> browser.setText(page));
    }

    /**
     * Hands a message to the frame of the page, which must have been loaded.
     * It arrives later, in the order of the calls: a function that is called by
     * the page may use this, although the page is waiting for its end.
     *
     * @param json
     *            the message as JSON
     */
    public void tell(String json)
    {
        String message = HALF_SIGN.matcher(json).replaceAll(half -> Matcher.quoteReplacement(
                        String.format("\\u%04x", (int) half.group().charAt(0)))); //$NON-NLS-1$

        browser.getDisplay().asyncExec(() -> {
            if (!browser.isDisposed())
                browser.execute("ppSandbox.tell(" + message + ");"); //$NON-NLS-1$ //$NON-NLS-2$
        });
    }

    /** Selects the content of the field that is in use, otherwise the whole page. */
    public void selectAll()
    {
        // the message "sandbox-frame.js" waits for
        tell("{\"selectAll\":true}"); //$NON-NLS-1$
    }
}
