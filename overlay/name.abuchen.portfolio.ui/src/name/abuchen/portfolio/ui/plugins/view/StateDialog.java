package name.abuchen.portfolio.ui.plugins.view;

import org.eclipse.jface.dialogs.Dialog;
import org.eclipse.jface.dialogs.IDialogConstants;
import org.eclipse.jface.layout.GridDataFactory;
import org.eclipse.swt.SWT;
import org.eclipse.swt.custom.StyledText;
import org.eclipse.swt.widgets.Composite;
import org.eclipse.swt.widgets.Control;
import org.eclipse.swt.widgets.Label;
import org.eclipse.swt.widgets.Shell;

import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * Shows what a plugin has kept. The text can be as long as a state may be: it
 * is drawn line by line and not wrapped, because every other way to show it
 * takes minutes for a long one, and nothing else works meanwhile.
 */
final class StateDialog extends Dialog
{
    private static final int WIDTH = 800;
    private static final int HEIGHT = 450;
    private static final int MARGIN = 5;

    private final String source;
    private final String state;

    /**
     * @param source
     *            what is said above the state, for a label
     */
    StateDialog(Shell parentShell, String source, String state)
    {
        super(parentShell);
        this.source = source;
        this.state = state;
    }

    @Override
    protected void configureShell(Shell shell)
    {
        super.configureShell(shell);
        shell.setText(PluginMessages.BtnShowState);
    }

    @Override
    protected boolean isResizable()
    {
        return true;
    }

    @Override
    protected Control createDialogArea(Composite parent)
    {
        Composite area = (Composite) super.createDialogArea(parent);

        Label label = new Label(area, SWT.WRAP);
        label.setText(source);
        // with a width, or the label asks for that of its whole text instead of wrapping
        GridDataFactory.fillDefaults().grab(true, false).hint(WIDTH, SWT.DEFAULT).applyTo(label);

        StyledText text = new StyledText(area,
                        SWT.MULTI | SWT.READ_ONLY | SWT.BORDER | SWT.H_SCROLL | SWT.V_SCROLL);
        text.setMargins(MARGIN, MARGIN, MARGIN, MARGIN);
        text.setText(state);
        GridDataFactory.fillDefaults().grab(true, true).hint(WIDTH, HEIGHT).applyTo(text);

        return area;
    }

    @Override
    protected void createButtonsForButtonBar(Composite parent)
    {
        createButton(parent, IDialogConstants.OK_ID, IDialogConstants.CLOSE_LABEL, true);
    }
}
