package name.abuchen.portfolio.ui.plugins.view;

import java.io.IOException;
import java.net.URI;
import java.net.URISyntaxException;
import java.nio.file.Path;
import java.text.MessageFormat;
import java.util.Locale;
import java.util.Objects;
import java.util.function.Consumer;

import org.eclipse.e4.ui.css.swt.theme.IThemeEngine;
import org.eclipse.jface.dialogs.IDialogConstants;
import org.eclipse.jface.dialogs.MessageDialog;
import org.eclipse.swt.SWT;
import org.eclipse.swt.SWTError;
import org.eclipse.swt.browser.ProgressListener;
import org.eclipse.swt.graphics.Point;
import org.eclipse.swt.graphics.Rectangle;
import org.eclipse.swt.widgets.Composite;
import org.eclipse.swt.widgets.Control;
import org.eclipse.swt.widgets.Layout;
import org.eclipse.swt.widgets.Text;

import name.abuchen.portfolio.ui.PortfolioPlugin;
import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.page.PluginPages;
import name.abuchen.portfolio.ui.plugins.page.SandboxBrowser;
import name.abuchen.portfolio.ui.plugins.state.PluginState;
import name.abuchen.portfolio.ui.plugins.state.ViewMemory;
import name.abuchen.portfolio.ui.plugins.theme.PluginTheme;
import name.abuchen.portfolio.ui.util.Colors;
import name.abuchen.portfolio.ui.util.DesktopAPI;
import name.abuchen.portfolio.util.TextUtil;

/**
 * The embedded browser of a plugin view. Every page it shows is in the
 * sandbox, see {@link SandboxBrowser}, and gets the colors and the font of the
 * application.
 * A link to the internet is opened in the browser of the system, after the
 * user has agreed: its address can carry data of the file.
 * <p>
 * A browser paints white before it paints a page, whatever the colors of the
 * page are; in the dark theme that is a white flash. The browser is therefore
 * kept out of sight until the page reports that it has been drawn. Until then
 * the background of the application is seen in its place.
 */
@SuppressWarnings("restriction")
final class PageBrowser
{
    /**
     * Gives the browser all of the space. While the page is not drawn yet, the
     * browser is shifted until a single pixel of it is left in the corner:
     * hidden or without any visible part, it would not draw the page at all.
     */
    private final class Stage extends Layout
    {
        @Override
        protected Point computeSize(Composite composite, int wHint, int hHint, boolean flushCache)
        {
            return new Point(Math.max(wHint, 0), Math.max(hHint, 0));
        }

        @Override
        protected void layout(Composite composite, boolean flushCache)
        {
            Rectangle area = composite.getClientArea();
            boolean isWaiting = browser != null && !isRevealed;

            int x = isWaiting ? area.x + area.width - 1 : area.x;
            int y = isWaiting ? area.y + area.height - 1 : area.y;

            for (Control child : composite.getChildren())
                child.setBounds(x, y, area.width, area.height);
        }
    }

    /** called by the page, see {@link #DRAWN_SIGNAL} */
    private static final String DRAWN_FUNCTION = "ppPageShown"; //$NON-NLS-1$

    /** called by the page with the address of a link that was clicked, see "sandbox-frame.js" */
    private static final String LINK_FUNCTION = "ppOpenLink"; //$NON-NLS-1$

    /** the user has to be able to read all of it */
    private static final int MAX_LINK = 1000;

    /**
     * Added to every page: calls back once the loaded page has been through
     * two frames, of which the first one has drawn it.
     */
    @SuppressWarnings("nls")
    private static final String DRAWN_SIGNAL = "<script>(function(){"
                    + "function done(){ppFrame.call('" + DRAWN_FUNCTION + "');}"
                    + "function wait(){requestAnimationFrame(function(){requestAnimationFrame(done);});}"
                    + "if(document.readyState==='complete')wait();else window.addEventListener('load',wait);"
                    + "})();</script>";

    /** for a browser in which the page cannot call back */
    private static final int REVEAL_AFTER_LOAD_MILLIS = 250;

    /** for a browser that does not even report the end of loading */
    private static final int REVEAL_AT_LAST_MILLIS = 3000;

    private final Control fontSource;
    private final IThemeEngine themeEngine;

    private final Composite stage;
    private SandboxBrowser browser;
    private Text fallback;
    private String shownHtml;
    private boolean isRevealed;
    private boolean mayAskForLinks = true;

    /** the file with the state of the plugin; null if its pages keep none */
    private Path state;

    /** the state as the page that is shown knows it */
    private String knownState;

    /** the open file and the script whose pages keep their view; null if the pages keep none */
    private Object viewOfFile;
    private Path viewOf;

    /**
     * @param fontSource
     *            a control of the view that has the font of the application
     * @param themeEngine
     *            may be null
     */
    PageBrowser(Composite parent, Control fontSource, IThemeEngine themeEngine)
    {
        this.fontSource = fontSource;
        this.themeEngine = themeEngine;

        stage = new Composite(parent, SWT.NONE);
        stage.setBackground(Colors.theme().defaultBackground());
        stage.setLayout(new Stage());

        try
        {
            browser = new SandboxBrowser(stage);
            browser.getControl().setBackground(Colors.theme().defaultBackground());
            browser.provide(DRAWN_FUNCTION, arguments -> reveal());
            browser.provide(LINK_FUNCTION, arguments -> askToOpen(first(arguments)));
            // what was drawn last would stay there like a page that works
            browser.whenBroken(() -> show(PluginPages.ended()));

            browser.getControl().addProgressListener(ProgressListener.completedAdapter(event -> {
                // the first page is loaded only after show(); a browser can
                // report an empty page before that
                if (shownHtml != null)
                    revealAfter(REVEAL_AFTER_LOAD_MILLIS);
            }));
        }
        catch (SWTError e)
        {
            // no embedded browser on this system: show the raw output instead
            PortfolioPlugin.log(e);

            fallback = new Text(stage, SWT.MULTI | SWT.WRAP | SWT.READ_ONLY | SWT.V_SCROLL);
        }
    }

    /**
     * @return true for the address of a web page or a mail address that is
     *         complete and written without tricks
     */
    /* package */ static boolean canBeOpened(String address)
    {
        if (address == null || address.length() > MAX_LINK)
            return false;

        try
        {
            // neither spaces nor line breaks, which could hide a part of it
            URI uri = new URI(address);
            String scheme = String.valueOf(uri.getScheme()).toLowerCase(Locale.ROOT);

            return switch (scheme)
            {
                case "http", "https" -> uri.getHost() != null; //$NON-NLS-1$ //$NON-NLS-2$
                case "mailto" -> true; //$NON-NLS-1$
                default -> false;
            } && address.chars().allMatch(sign -> sign > ' ' && sign < 127);
        }
        catch (URISyntaxException e)
        {
            return false;
        }
    }

    /**
     * A page can ask without a click. After a "No" it is not heard any more,
     * so that it cannot ask again and again until the user gives in.
     */
    private void askToOpen(String address)
    {
        if (!mayAskForLinks || !canBeOpened(address))
            return;

        mayAskForLinks = false;

        // later, because the browser is still handling the click
        stage.getDisplay().asyncExec(() -> {
            if (stage.isDisposed())
                return;

            // the dialog would take a single "&" for the mark of a shortcut
            String question = MessageFormat.format(PluginMessages.LinkQuestion, TextUtil.tooltip(address));
            // "No" is selected: a page can ask while something is typed, and a key would then be the answer
            MessageDialog dialog = new MessageDialog(stage.getShell(), PluginMessages.LinkTitle, null, question,
                            MessageDialog.QUESTION, 1, IDialogConstants.YES_LABEL, IDialogConstants.NO_LABEL);
            mayAskForLinks = dialog.open() == 0;
            if (mayAskForLinks)
                DesktopAPI.browse(address);
        });
    }

    /** @return false if the page is not in use: something else is to be selected */
    boolean selectAll()
    {
        if (browser == null || !browser.getControl().isFocusControl())
            return false;

        browser.selectAll();
        return true;
    }

    Control getControl()
    {
        return stage;
    }

    boolean isDisposed()
    {
        return stage.isDisposed();
    }

    /**
     * The theme styles new controls only after the view has been created;
     * before that, the font is not the final one.
     */
    PluginTheme theme()
    {
        boolean dark = themeEngine != null && themeEngine.getActiveTheme() != null
                        && themeEngine.getActiveTheme().getId().contains("dark"); //$NON-NLS-1$

        return PluginTheme.capture(fontSource, dark);
    }

    /**
     * From now on, the pages find what an earlier page of the plugin kept,
     * and can keep something themselves, see {@link PluginState}.
     *
     * @param file
     *            the file for the state of the plugin
     * @param onFailure
     *            called with the reason if a state cannot be kept
     */
    void keepStateIn(Path file, Consumer<String> onFailure)
    {
        if (browser == null || state != null)
            return;

        state = file;

        browser.provide(PluginState.SAVE_FUNCTION, arguments -> {
            try
            {
                knownState = PluginState.write(file, knownState, first(arguments));
            }
            catch (IOException | IllegalArgumentException e)
            {
                PortfolioPlugin.log(e);
                onFailure.accept(e.getMessage());
            }
        });
    }

    /**
     * From now on, a page finds how the page before it looked when it was
     * left, and can report how it looks itself, see {@link ViewMemory}.
     *
     * @param file
     *            what stands for the open file
     * @param script
     *            the script of the plugin
     */
    void keepViewOf(Object file, Path script)
    {
        if (browser == null || viewOf != null)
            return;

        viewOfFile = file;
        viewOf = script;

        browser.provide(ViewMemory.SAVE_FUNCTION, arguments -> ViewMemory.write(file, script, first(arguments)));
    }

    /**
     * From now on, the pages find a function with this name.
     *
     * @param function
     *            gets the texts the page hands over; the page gets no answer
     */
    void provide(String name, Consumer<String[]> function)
    {
        if (browser != null)
            browser.provide(name, function);
    }

    /**
     * The next page is loaded even if it is the page that is shown: what
     * was entered in it and how it was scrolled is dropped.
     */
    void startOver()
    {
        shownHtml = null;
    }

    /**
     * Hands a message to the page that is shown, which can listen for it.
     *
     * @param json
     *            the message as JSON
     */
    void tell(String json)
    {
        if (browser != null)
            browser.tell(json);
    }

    /**
     * The page that is shown has changed itself and now looks like this one:
     * showing this one next does not load it.
     */
    void changedTo(String page)
    {
        shownHtml = complete(page);
    }

    void show(String page)
    {
        String html = complete(page);
        if (html == null)
            return;

        // setting the same text again would reload the page and lose its
        // scroll position
        if (Objects.equals(html, shownHtml))
            return;

        shownHtml = html;
        mayAskForLinks = true;

        if (browser != null)
        {
            browser.show(html);
            revealAfter(REVEAL_AT_LAST_MILLIS);
        }
        else
        {
            fallback.setText(html);
        }
    }

    /** @return the first text a page handed over; null if it handed over none */
    private static String first(String[] arguments)
    {
        return arguments.length > 0 ? arguments[0] : null;
    }

    /** @return the page as the browser gets it; null if it cannot be shown */
    private String complete(String page)
    {
        if (browser == null)
            return page;

        try
        {
            String style = theme().asStyle();
            return browser.sandboxed(style, inFront(style) + page);
        }
        catch (IOException e)
        {
            // without the sandbox there is no page
            PortfolioPlugin.log(e);
            return null;
        }
    }

    /**
     * What every page finds before its own first line.
     *
     * @param style
     *            the colors and fonts, the same as for the page around it
     */
    private String inFront(String style)
    {
        StringBuilder html = new StringBuilder(style);
        if (state != null)
        {
            knownState = PluginState.read(state);
            html.append(PluginState.asScript(knownState));
        }
        if (viewOf != null)
            html.append(ViewMemory.asScript(viewOfFile, viewOf));
        return html.append(DRAWN_SIGNAL).toString();
    }

    private void revealAfter(int millis)
    {
        if (!isRevealed)
            stage.getDisplay().timerExec(millis, this::reveal);
    }

    private void reveal()
    {
        if (isRevealed || stage.isDisposed())
            return;

        isRevealed = true;
        stage.layout(true);
    }
}
