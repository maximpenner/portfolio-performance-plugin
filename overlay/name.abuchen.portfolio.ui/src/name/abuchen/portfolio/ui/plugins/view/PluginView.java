package name.abuchen.portfolio.ui.plugins.view;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.MessageFormat;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.concurrent.TimeUnit;

import jakarta.inject.Inject;
import jakarta.inject.Named;

import org.eclipse.core.runtime.IProgressMonitor;
import org.eclipse.core.runtime.IStatus;
import org.eclipse.core.runtime.Status;
import org.eclipse.core.runtime.jobs.Job;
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
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Label;

import name.abuchen.portfolio.ui.PortfolioPlugin;
import name.abuchen.portfolio.ui.UIConstants;
import name.abuchen.portfolio.ui.editor.AbstractFinanceView;
import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.check.HtmlCheck;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;
import name.abuchen.portfolio.ui.plugins.page.PluginPages;
import name.abuchen.portfolio.ui.plugins.page.ScriptHostPage;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.ui.plugins.registry.PythonFiles;
import name.abuchen.portfolio.ui.plugins.registry.ScriptLanguage;
import name.abuchen.portfolio.ui.plugins.runner.ScriptRunner;
import name.abuchen.portfolio.ui.plugins.state.PluginOutput;
import name.abuchen.portfolio.ui.plugins.state.PluginState;
import name.abuchen.portfolio.ui.plugins.state.ViewMemory;
import name.abuchen.portfolio.util.TextUtil;

/**
 * The page of one plugin: its description and the status of the run, and
 * below a line what the plugin has rendered. The plugin runs every time the
 * view is opened, with the data as it is then; while the file stays open,
 * the page is shown the way it was left. A stateful plugin has a button that
 * shows its state and one that deletes it.
 */
@SuppressWarnings("restriction")
public class PluginView extends AbstractFinanceView
{
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm:ss"); //$NON-NLS-1$

    private record Outcome(String html, String status)
    {
    }

    private PluginRegistry.Entry plugin;

    private Label statusLabel;
    private PageBrowser page;
    private Job job;

    @Inject
    public void setup(@Named(UIConstants.Parameter.VIEW_PARAMETER) PluginRegistry.Entry plugin)
    {
        this.plugin = plugin;
    }

    @Override
    protected String getDefaultTitle()
    {
        return plugin.displayName();
    }

    @Override
    protected Control createBody(Composite parent)
    {
        Composite container = new Composite(parent, SWT.NONE);
        GridLayoutFactory.fillDefaults().margins(5, 5).applyTo(container);

        if (!plugin.description().isBlank())
        {
            Label description = new Label(container, SWT.WRAP);
            // a label would take a single "&" for the mark of a shortcut
            description.setText(TextUtil.tooltip(plugin.description()));
            // a small hint, or the label asks for the width of its whole text
            // instead of wrapping
            GridDataFactory.fillDefaults().grab(true, false).hint(10, SWT.DEFAULT).applyTo(description);
        }

        statusLabel = new Label(container, SWT.NONE);
        GridDataFactory.fillDefaults().grab(true, false).applyTo(statusLabel);

        // in a row of its own, so that everything above it is the same for every plugin
        if (plugin.stateful())
        {
            Composite buttons = new Composite(container, SWT.NONE);
            GridLayoutFactory.fillDefaults().numColumns(2).applyTo(buttons);

            addButton(buttons, PluginMessages.BtnShowState, PluginMessages.ShowStateTooltip, this::showState);
            addButton(buttons, PluginMessages.BtnResetState, PluginMessages.ResetStateTooltip, this::resetState);
        }

        // everything below this line comes from the plugin
        Label line = new Label(container, SWT.SEPARATOR | SWT.HORIZONTAL);
        GridDataFactory.fillDefaults().grab(true, false).applyTo(line);

        page = new PageBrowser(container, statusLabel, getFromContext(IThemeEngine.class));
        SelectAllInPage.provide(page, getFromContext(MPart.class).getContext());
        if (plugin.stateful())
            page.keepStateIn(plugin.state(),
                            reason -> showStatus(MessageFormat.format(PluginMessages.StatusStateNotKept, reason)));
        // every plugin: coming back to the page finds its tabs, sections and tables as they were left
        page.keepViewOf(getPart().getClientInput(), plugin.script());
        GridDataFactory.fillDefaults().grab(true, true).applyTo(page.getControl());

        // leaving the view ends a script that is still running
        container.addDisposeListener(e -> stop());

        // not right away: the page takes its font from the controls of the
        // view, and the theme styles them only after this method returns
        container.getDisplay().asyncExec(this::run);

        return container;
    }

    private static void addButton(Composite parent, String text, String tooltip, Runnable action)
    {
        Button button = new Button(parent, SWT.PUSH);
        button.setText(text);
        button.setToolTipText(tooltip);
        button.addSelectionListener(SelectionListener.widgetSelectedAdapter(e -> action.run()));
    }

    private void run()
    {
        if (page.isDisposed())
            return;

        // only what needs the UI thread is read here; the document for the
        // script is built in the job, together with running the script
        Path script = plugin.script();
        PluginInput.Context context = PluginInput.capture(getPart(), plugin.folderName(), script, plugin.sections(),
                        plugin.state(), page.theme());
        Display display = Display.getCurrent();

        showStatus(PluginMessages.LabelRunning);

        job = new Job(MessageFormat.format(PluginMessages.JobRunScript, script.getFileName()))
        {
            @Override
            protected IStatus run(IProgressMonitor monitor)
            {
                try
                {
                    Outcome outcome = buildInputAndRun(context, display);
                    if (monitor.isCanceled())
                        return Status.CANCEL_STATUS;

                    if (!display.isDisposed())
                        display.asyncExec(() -> show(outcome));

                    return Status.OK_STATUS;
                }
                catch (InterruptedException e)
                {
                    return Status.CANCEL_STATUS;
                }
            }
        };
        job.setSystem(true);
        job.schedule();
    }

    /** Shows the file with the state as it is now, also one that is broken. */
    private void showState()
    {
        String kept;

        try
        {
            kept = PluginState.text(plugin.state());
        }
        catch (IOException e)
        {
            PortfolioPlugin.log(e);
            MessageDialog.openError(getActiveShell(), PluginMessages.BtnShowState,
                            MessageFormat.format(PluginMessages.ShowStateFailed, e.getMessage()));
            return;
        }

        if (kept == null)
        {
            MessageDialog.openInformation(getActiveShell(), PluginMessages.BtnShowState,
                            aboutState(PluginMessages.ShowStateNothingKept, plugin.displayName(), plugin.state()));
            return;
        }

        new StateDialog(getActiveShell(),
                        aboutState(PluginMessages.ShowStateSource, plugin.displayName(), plugin.state()), kept).open();
    }

    /**
     * Deletes what the plugin has kept and runs it again. A state that no
     * longer fits the file can keep a plugin from working.
     */
    private void resetState()
    {
        if (!MessageDialog.openConfirm(getActiveShell(), PluginMessages.BtnResetState,
                        resetQuestion(plugin.displayName(), plugin.state())))
            return;

        try
        {
            PluginState.delete(plugin.state());
            // the page starts over in every respect
            ViewMemory.forget(getPart().getClientInput(), plugin.script());
        }
        catch (IOException e)
        {
            PortfolioPlugin.log(e);
            MessageDialog.openError(getActiveShell(), PluginMessages.BtnResetState,
                            MessageFormat.format(PluginMessages.ResetStateFailed, e.getMessage()));
            return;
        }

        stop();
        // a state first kept by the page that is shown: without it the new page is the same text
        page.startOver();
        run();
    }

    /**
     * @return the question before the state is deleted; it names the file, so
     *         that the user knows what happens on the disk
     */
    /* package */ static String resetQuestion(String displayName, Path state)
    {
        return aboutState(Files.exists(state) ? PluginMessages.ResetStateQuestion
                        : PluginMessages.ResetStateNothingKept, displayName, state);
    }

    /**
     * @param message
     *            has a place for the name of the plugin and one for the file
     */
    /* package */ static String aboutState(String message, String displayName, Path state)
    {
        // a dialog would take a single "&" for the mark of a shortcut
        return MessageFormat.format(message, TextUtil.tooltip(displayName),
                        TextUtil.tooltip(state.toAbsolutePath().normalize().toString()));
    }

    /** Builds the input and runs the script with it; not on the UI thread. */
    private Outcome buildInputAndRun(PluginInput.Context context, Display display) throws InterruptedException
    {
        Path script = context.script();
        String input;
        long built;

        try
        {
            long start = System.nanoTime();
            input = PluginInput.toJson(context);
            built = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - start);
        }
        catch (RuntimeException e)
        {
            // not the fault of the script, which has not been touched yet
            PortfolioPlugin.log(e);
            return new Outcome(PluginPages.inputFailed(script, e),
                            MessageFormat.format(PluginMessages.StatusInputFailed, timeNow()));
        }

        try
        {
            return plugin.language() == ScriptLanguage.JAVASCRIPT ? hostInPage(script, input, built)
                            : runPython(display, script, input, built);
        }
        catch (IOException e)
        {
            // a missing script or browser: the page says so, the error log is
            // for faults of Portfolio Performance
            return notStarted(script, e);
        }
        catch (RuntimeException e)
        {
            PortfolioPlugin.log(e);
            return notStarted(script, e);
        }
    }

    private static Outcome notStarted(Path script, Exception error)
    {
        return new Outcome(PluginPages.notStarted(script, error),
                        MessageFormat.format(PluginMessages.StatusNotStarted, timeNow()));
    }

    private void show(Outcome outcome)
    {
        // the user may have left the view while the script was running
        if (page.isDisposed())
            return;

        showStatus(outcome.status());
        page.show(outcome.html());
    }

    private void showStatus(String status)
    {
        // it can name a folder; a label would take a single "&" for the mark of a shortcut
        statusLabel.setText(TextUtil.tooltip(status));
    }

    private void stop()
    {
        if (job == null)
            return;

        job.cancel();

        // the job waits for the script; the interrupt ends the wait, and the
        // runner then stops the script
        Thread thread = job.getThread();
        if (thread != null)
            thread.interrupt();
    }

    /**
     * @param built
     *            milliseconds it took to build the input
     */
    private Outcome runPython(Display display, Path script, String input, long built)
                    throws IOException, InterruptedException
    {
        PythonFiles files = PythonFiles.load(script, sharedFolder());
        ScriptRunner.Result result = ScriptRunner.run(display, files, input, plugin.timeout());
        String time = timeNow();

        String failed = MessageFormat.format(PluginMessages.StatusFailed, time, built, result.millis());

        if (!result.isSuccess())
            return new Outcome(PluginPages.failed(script, result, plugin.timeout().toSeconds()), failed);

        if (result.stdout().isBlank())
            return new Outcome(PluginPages.emptyOutput(script, result), failed);

        // a script can end without an error and still return something that
        // is no page
        HtmlCheck.Result check = HtmlCheck.of(result.stdout());
        if (!check.isValid())
            return new Outcome(PluginPages.invalidHtml(script, result, check), failed);

        String status = MessageFormat.format(PluginMessages.StatusSuccess, time, built, result.millis());

        if (!result.files().isEmpty())
        {
            try
            {
                PluginOutput.save(plugin.output(), result.files());
            }
            catch (IOException e)
            {
                return new Outcome(PluginPages.outputNotSaved(script, result, e), failed);
            }

            status = MessageFormat.format(PluginMessages.StatusSaved, status, result.files().size(),
                            plugin.output().toAbsolutePath().normalize());
        }

        return new Outcome(result.stdout(), status);
    }

    /**
     * Nothing runs here: the browser runs the script when it shows the page,
     * and reports errors inside the page.
     */
    private Outcome hostInPage(Path script, String input, long built) throws IOException
    {
        String html = ScriptHostPage.build(script, input, sharedFolder());
        return new Outcome(html, MessageFormat.format(PluginMessages.StatusShown, timeNow(), built));
    }

    /** @return the "plugins" folder if the plugin uses what is shared there; null otherwise */
    private Path sharedFolder()
    {
        return plugin.usesShared() ? PluginRegistry.folder() : null;
    }

    private static String timeNow()
    {
        return LocalTime.now().format(TIME);
    }
}
