package name.abuchen.portfolio.ui.plugins.view;

import java.io.IOException;
import java.text.MessageFormat;
import java.time.format.DateTimeFormatter;
import java.util.Objects;

import jakarta.inject.Inject;
import jakarta.inject.Named;

import org.eclipse.e4.ui.css.swt.theme.IThemeEngine;
import org.eclipse.e4.ui.model.application.ui.basic.MPart;
import org.eclipse.jface.dialogs.MessageDialog;
import org.eclipse.jface.layout.GridDataFactory;
import org.eclipse.jface.layout.GridLayoutFactory;
import org.eclipse.swt.SWT;
import org.eclipse.swt.widgets.Composite;
import org.eclipse.swt.widgets.Control;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Label;
import org.eclipse.swt.widgets.Listener;
import org.eclipse.swt.widgets.Shell;

import name.abuchen.portfolio.ui.PortfolioPlugin;
import name.abuchen.portfolio.ui.UIConstants;
import name.abuchen.portfolio.ui.editor.AbstractFinanceView;
import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.page.PluginOverviewPage;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.ui.plugins.registry.SharedAssets;
import name.abuchen.portfolio.ui.plugins.registry.Versions;

/**
 * The page of the "Plugins" entry itself: names the versions that work
 * together, lists the plugins, lets one choose which of them the sidebar
 * shows, and lists the files in the "local" folder. The choice is kept there,
 * apart from the list of plugins; both are then read again.
 */
@SuppressWarnings("restriction")
public class PluginOverviewView extends AbstractFinanceView
{
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm:ss"); //$NON-NLS-1$

    private PluginRegistry.Listing listing;
    private Versions versions;
    private LocalFolder local;
    private SharedAssets elements;

    private Label statusLabel;
    private PageBrowser page;

    @Inject
    public void setup(@Named(UIConstants.Parameter.VIEW_PARAMETER) PluginRegistry.Listing listing)
    {
        this.listing = listing;
        this.versions = Versions.read();
        this.local = LocalFolder.read();
        this.elements = SharedAssets.forOwnPage();
    }

    @Override
    protected String getDefaultTitle()
    {
        return PluginMessages.LabelPlugins;
    }

    @Override
    protected Control createBody(Composite parent)
    {
        Composite container = new Composite(parent, SWT.NONE);
        GridLayoutFactory.fillDefaults().margins(5, 5).applyTo(container);

        statusLabel = new Label(container, SWT.NONE);
        GridDataFactory.fillDefaults().grab(true, false).applyTo(statusLabel);
        showStatus();

        // as above the page of a plugin
        Label line = new Label(container, SWT.SEPARATOR | SWT.HORIZONTAL);
        GridDataFactory.fillDefaults().grab(true, false).applyTo(line);

        page = new PageBrowser(container, statusLabel, getFromContext(IThemeEngine.class));
        SelectAllInPage.provide(page, getFromContext(MPart.class).getContext());
        page.provide(PluginOverviewPage.ENABLE_FUNCTION, this::enable);
        // like the page of a plugin: coming back finds the same tab. A problem comes first
        if (!listing.hasProblems())
            page.keepViewOf(getPart().getClientInput(), listing.file());
        GridDataFactory.fillDefaults().grab(true, true).applyTo(page.getControl());

        // whoever changes a file has left the window for it
        Shell shell = parent.getShell();
        Listener refresh = event -> showNewFiles();
        shell.addListener(SWT.Activate, refresh);
        container.addDisposeListener(event -> {
            if (!shell.isDisposed())
                shell.removeListener(SWT.Activate, refresh);
        });

        // not right away: the page takes its font from the controls of the
        // view, and the theme styles them only after this method returns
        container.getDisplay().asyncExec(() -> {
            if (!page.isDisposed())
                page.show(html(listing));
        });

        return container;
    }

    private String html(PluginRegistry.Listing plugins)
    {
        return PluginOverviewPage.of(plugins, versions, local, elements);
    }

    /** The rest of the page stays as it is. */
    private void showNewFiles()
    {
        LocalFolder now = LocalFolder.read();
        if (Objects.equals(now, local))
            return;

        local = now;
        page.tell(PluginOverviewPage.newFiles(local));
    }

    private void showStatus()
    {
        long enabled = listing.plugins().stream().filter(PluginRegistry.Entry::enabled).count();
        statusLabel.setText(MessageFormat.format(PluginMessages.OverviewStatus, listing.groups().size(),
                        listing.plugins().size(), enabled, listing.readAt().format(TIME)));
    }

    private void enable(String[] arguments)
    {
        String folderName = arguments[0];
        boolean isEnabled = Boolean.parseBoolean(arguments[1]);

        // later, because the browser is still handling the click
        Display display = Display.getCurrent();

        try
        {
            PluginRegistry.enable(folderName, isEnabled);
        }
        catch (IOException e)
        {
            PortfolioPlugin.log(e);
            display.asyncExec(() -> {
                MessageDialog.openError(getActiveShell(), PluginMessages.LabelPlugins,
                                MessageFormat.format(PluginMessages.OverviewNotWritten, e.getMessage()));
                showAgain();
            });
            return;
        }

        display.asyncExec(() -> reload(listing.with(folderName, isEnabled)));
    }

    /**
     * @param expected
     *            the list as the page shows it now
     */
    private void reload(PluginRegistry.Listing expected)
    {
        if (page.isDisposed())
            return;

        // the choice is kept in one of them
        showNewFiles();
        page.changedTo(html(expected));

        listing = getPart().getClientInput().getNavigation().reloadPlugins();
        versions = Versions.read();
        showStatus();

        // loaded only if the lists were changed otherwise too: a new page starts at its top
        page.show(html(listing));
    }

    /** Puts the page back to what the list says; a click has changed a checkbox before. */
    private void showAgain()
    {
        if (page.isDisposed())
            return;

        page.startOver();
        page.show(html(listing));
    }
}
