package name.abuchen.portfolio.ui.plugins.view;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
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
import org.eclipse.swt.events.SelectionListener;
import org.eclipse.swt.widgets.Button;
import org.eclipse.swt.widgets.Composite;
import org.eclipse.swt.widgets.Control;
import org.eclipse.swt.widgets.DirectoryDialog;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Label;
import org.eclipse.swt.widgets.Listener;
import org.eclipse.swt.widgets.Shell;

import name.abuchen.portfolio.ui.PortfolioPlugin;
import name.abuchen.portfolio.ui.UIConstants;
import name.abuchen.portfolio.ui.editor.AbstractFinanceView;
import name.abuchen.portfolio.ui.editor.ClientInput;
import name.abuchen.portfolio.ui.editor.ClientInputFactory;
import name.abuchen.portfolio.ui.editor.Navigation;
import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.page.PluginOverviewPage;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder;
import name.abuchen.portfolio.ui.plugins.registry.PluginFolder;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.ui.plugins.registry.SharedAssets;
import name.abuchen.portfolio.ui.plugins.registry.Versions;
import name.abuchen.portfolio.ui.plugins.registry.WorkspaceFolder;
import name.abuchen.portfolio.ui.plugins.runner.ScriptRunner;
import name.abuchen.portfolio.util.TextUtil;

/**
 * The page of the "Plugins" entry itself: names the versions that work
 * together, lists the plugins, lets one choose which of them the sidebar
 * shows, and lists the files in the workspace folder. The choice is kept there,
 * apart from the list of plugins; both are then read again. Above the page are
 * the folder of the plugins and the workspace folder, each with a button to
 * choose another one: they work also when nothing can be read, and no page can
 * press them.
 */
@SuppressWarnings("restriction")
public class PluginOverviewView extends AbstractFinanceView
{
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm:ss"); //$NON-NLS-1$

    @Inject
    private ClientInputFactory openFiles;

    private PluginRegistry.Listing listing;
    private Versions versions;
    private LocalFolder local;
    private SharedAssets elements;

    private Label statusLabel;
    private Label pluginsLabel;
    private Label workspaceLabel;
    private PageBrowser page;

    @Inject
    public void setup(@Named(UIConstants.Parameter.VIEW_PARAMETER) PluginRegistry.Listing listing)
    {
        this.listing = listing;
        readFolders();
    }

    /** What the page shows of the folders besides the list. */
    private void readFolders()
    {
        versions = Versions.read();
        local = LocalFolder.read();
        elements = SharedAssets.forOwnPage();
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

        createFolders(container);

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
        Navigation navigation = getPart().getClientInput().getNavigation();
        Navigation.Listener follow = this::followFolders;
        navigation.addListener(follow);
        container.addDisposeListener(event -> {
            navigation.removeListener(follow);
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

    /** Both folders, each with what it is for and a button to choose another one. */
    private void createFolders(Composite parent)
    {
        Composite folders = new Composite(parent, SWT.NONE);
        GridLayoutFactory.fillDefaults().numColumns(2).applyTo(folders);
        GridDataFactory.fillDefaults().grab(true, false).applyTo(folders);

        pluginsLabel = createFolder(folders, PluginMessages.BtnChangePluginFolder, PluginMessages.FolderPluginsNote,
                        this::changePluginFolder);
        workspaceLabel = createFolder(folders, PluginMessages.BtnChangeWorkspaceFolder,
                        PluginMessages.FolderWorkspaceNote, this::changeWorkspaceFolder);
        showFolders();
    }

    /** @return the label for the path */
    private static Label createFolder(Composite parent, String button, String note, Runnable action)
    {
        // first, so that a long path cannot push it out of the window
        Button change = new Button(parent, SWT.PUSH);
        change.setText(button);
        change.addSelectionListener(SelectionListener.widgetSelectedAdapter(event -> action.run()));
        GridDataFactory.fillDefaults().align(SWT.FILL, SWT.BEGINNING).applyTo(change);

        Composite texts = new Composite(parent, SWT.NONE);
        GridLayoutFactory.fillDefaults().spacing(0, 2).applyTo(texts);
        GridDataFactory.fillDefaults().grab(true, false).applyTo(texts);

        // a small hint, or a label asks for the width of its whole text instead of wrapping
        GridDataFactory wrapped = GridDataFactory.fillDefaults().grab(true, false).hint(10, SWT.DEFAULT);
        Label path = new Label(texts, SWT.WRAP);
        wrapped.applyTo(path);
        Label description = new Label(texts, SWT.WRAP);
        description.setText(note);
        wrapped.applyTo(description);
        return path;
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

    private void showFolders()
    {
        pluginsLabel.setText(MessageFormat.format(PluginMessages.FolderPlugins, text(PluginFolder.current())));
        workspaceLabel.setText(MessageFormat.format(PluginMessages.FolderWorkspace, text(WorkspaceFolder.current())));
        // a path can need more lines than the one before
        pluginsLabel.getShell().layout(new Control[] { pluginsLabel, workspaceLabel });
    }

    private static String text(Path folder)
    {
        if (folder == null)
            return PluginMessages.OverviewUnknown;

        // a label would take a single "&" for the mark of a shortcut
        String path = TextUtil.tooltip(folder.toString());
        return Files.isDirectory(folder) ? path : MessageFormat.format(PluginMessages.FolderMissing, path);
    }

    private void changePluginFolder()
    {
        changeFolder(PluginMessages.ChangeFolderHint, PluginFolder.current(), PluginFolder::choose,
                        PluginMessages.ChangeFolderFailed);
    }

    private void changeWorkspaceFolder()
    {
        changeFolder(PluginMessages.ChangeWorkspaceHint, WorkspaceFolder.current(), WorkspaceFolder::choose,
                        PluginMessages.ChangeWorkspaceFailed);
    }

    private interface Choice
    {
        void keep(Path folder) throws IOException;
    }

    /**
     * @param current
     *            null if unknown
     * @param failed
     *            message with a place for the reason
     */
    private void changeFolder(String hint, Path current, Choice choice, String failed)
    {
        DirectoryDialog dialog = new DirectoryDialog(getActiveShell());
        dialog.setText(PluginMessages.LabelPlugins);
        dialog.setMessage(hint);
        if (current != null)
            dialog.setFilterPath(current.toString());

        String chosen = dialog.open();
        if (chosen == null || page.isDisposed())
            return;

        try
        {
            choice.keep(Path.of(chosen));
        }
        catch (IOException e)
        {
            MessageDialog.openError(getActiveShell(), PluginMessages.LabelPlugins,
                            MessageFormat.format(failed, e.getMessage()));
            return;
        }

        // every open file has a sidebar of its own
        ClientInput file = getPart().getClientInput();
        openFiles.listOpenClients().stream().filter(other -> other != file)
                        .forEach(other -> other.getNavigation().reloadPlugins());
        show(file.getNavigation().reloadPlugins());

        // at the start there may have been no plugin to start Python for
        ScriptRunner.prepare(listing);
    }

    /** A folder can have been changed on this page of another open file. */
    private void followFolders(Navigation.Item changed)
    {
        if (changed.getParameter() instanceof PluginRegistry.Listing now
                        && !(Objects.equals(now.folder(), listing.folder())
                                        && Objects.equals(now.local(), listing.local())))
            show(now);
    }

    /** Shows this list and everything else in the folders; the same page is not loaded again. */
    private void show(PluginRegistry.Listing now)
    {
        listing = now;
        readFolders();
        showStatus();
        showFolders();
        page.show(html(listing));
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
