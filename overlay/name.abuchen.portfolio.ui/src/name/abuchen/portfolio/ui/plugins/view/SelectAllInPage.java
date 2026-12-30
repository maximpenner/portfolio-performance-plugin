package name.abuchen.portfolio.ui.plugins.view;

import org.eclipse.e4.core.commands.EHandlerService;
import org.eclipse.e4.core.contexts.IEclipseContext;
import org.eclipse.e4.core.di.annotations.Execute;

import name.abuchen.portfolio.ui.handlers.SelectAllHandler;

/**
 * "Select all" while the page of a plugin is shown. Portfolio Performance has
 * the key for it and asks the control that is in use, but a browser cannot do
 * it, only the page in it. Every other control is left to Portfolio
 * Performance.
 */
public final class SelectAllInPage
{
    /** as "Application.e4xmi" names it */
    /* package */ static final String COMMAND = "name.abuchen.portfolio.ui.command.selectAll"; //$NON-NLS-1$

    private final PageBrowser page;
    private final Runnable otherwise;

    /**
     * @param otherwise
     *            what "select all" does while the page is not in use
     */
    /* package */ SelectAllInPage(PageBrowser page, Runnable otherwise)
    {
        this.page = page;
        this.otherwise = otherwise;
    }

    /**
     * @param part
     *            the context of the part that shows the page: this is where the
     *            command looks for its handler
     */
    static void provide(PageBrowser page, IEclipseContext part)
    {
        EHandlerService service = part.get(EHandlerService.class);
        SelectAllInPage handler = new SelectAllInPage(page, () -> new SelectAllHandler().execute());

        service.activateHandler(COMMAND, handler);
        page.getControl().addDisposeListener(event -> service.deactivateHandler(COMMAND, handler));
    }

    @Execute
    public void execute()
    {
        if (!page.selectAll())
            otherwise.run();
    }
}
