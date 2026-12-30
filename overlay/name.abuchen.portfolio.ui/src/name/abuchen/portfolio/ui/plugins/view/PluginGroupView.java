package name.abuchen.portfolio.ui.plugins.view;

import jakarta.inject.Inject;
import jakarta.inject.Named;

import org.eclipse.jface.layout.GridDataFactory;
import org.eclipse.jface.layout.GridLayoutFactory;
import org.eclipse.swt.SWT;
import org.eclipse.swt.widgets.Composite;
import org.eclipse.swt.widgets.Control;
import org.eclipse.swt.widgets.Label;

import name.abuchen.portfolio.ui.UIConstants;
import name.abuchen.portfolio.ui.editor.AbstractFinanceView;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.util.TextUtil;

/**
 * The page of a group of plugins: the name of the group, and below it what its
 * plugins are about, as written in the list of plugins.
 */
public class PluginGroupView extends AbstractFinanceView
{
    private PluginRegistry.Group group;

    @Inject
    public void setup(@Named(UIConstants.Parameter.VIEW_PARAMETER) PluginRegistry.Group group)
    {
        this.group = group;
    }

    @Override
    protected String getDefaultTitle()
    {
        return group.displayName();
    }

    @Override
    protected Control createBody(Composite parent)
    {
        Composite container = new Composite(parent, SWT.NONE);
        GridLayoutFactory.fillDefaults().margins(5, 5).applyTo(container);

        Label description = new Label(container, SWT.WRAP);
        // a label would take a single "&" for the mark of a shortcut
        description.setText(TextUtil.tooltip(group.description()));
        // a small hint, or the label asks for the width of its whole text
        // instead of wrapping
        GridDataFactory.fillDefaults().grab(true, false).hint(10, SWT.DEFAULT).applyTo(description);

        return container;
    }
}
