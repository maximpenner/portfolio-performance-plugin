package name.abuchen.portfolio.ui.plugins.view;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.same;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import org.eclipse.e4.core.commands.EHandlerService;
import org.eclipse.e4.core.contexts.IEclipseContext;
import org.eclipse.swt.widgets.Shell;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.mockito.ArgumentCaptor;

import name.abuchen.portfolio.ui.plugins.page.TestBrowser;

/** What the page does then is shown by the tests of the sandbox. */
public class SelectAllInPageTest
{
    private final EHandlerService service = mock(EHandlerService.class);
    private final PageBrowser page = mock(PageBrowser.class);

    private Shell shell;
    private SelectAllInPage handler;

    @Before
    public void setUp()
    {
        shell = new Shell(TestBrowser.display());
        when(page.getControl()).thenReturn(shell);

        IEclipseContext part = mock(IEclipseContext.class);
        when(part.get(EHandlerService.class)).thenReturn(service);
        SelectAllInPage.provide(page, part);

        ArgumentCaptor<Object> given = ArgumentCaptor.forClass(Object.class);
        verify(service).activateHandler(eq(SelectAllInPage.COMMAND), given.capture());
        handler = (SelectAllInPage) given.getValue();
    }

    @After
    public void tearDown()
    {
        shell.dispose();
    }

    /** Portfolio Performance is asked only if the page is not in use. */
    @Test
    public void testThatEitherThePageOrPortfolioPerformanceSelects()
    {
        Runnable portfolioPerformance = mock(Runnable.class);
        SelectAllInPage selectAll = new SelectAllInPage(page, portfolioPerformance);

        when(page.selectAll()).thenReturn(true);
        selectAll.execute();
        verify(portfolioPerformance, never()).run();

        when(page.selectAll()).thenReturn(false);
        selectAll.execute();
        verify(portfolioPerformance).run();
    }

    /** Otherwise "select all" would be lost in the other views of the file. */
    @Test
    public void testThatItEndsWithThePage()
    {
        verify(service, never()).deactivateHandler(any(), any());

        shell.dispose();

        verify(service).deactivateHandler(eq(SelectAllInPage.COMMAND), same(handler));
    }

    /** A page that is shown, but not in use, leaves the key to the rest of Portfolio Performance. */
    @Test
    public void testThatAPageThatIsNotInUseSaysSo()
    {
        PageBrowser unused = new PageBrowser(shell, shell, null);

        assertThat(unused.selectAll(), is(false));
    }
}
