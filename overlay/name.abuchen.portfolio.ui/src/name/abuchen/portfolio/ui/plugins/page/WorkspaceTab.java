package name.abuchen.portfolio.ui.plugins.page;

import java.text.MessageFormat;
import java.text.NumberFormat;
import java.util.List;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder;

/**
 * The tab "Workspace" of the "Plugins" entry: where the "local" folder of the
 * overlay is and which files are in it, as a tree, never what they contain.
 */
@SuppressWarnings("nls")
/* package */ final class WorkspaceTab
{
    private WorkspaceTab()
    {
    }

    /**
     * @param folder
     *            null if it is not known where the folder is
     */
    static String of(LocalFolder folder)
    {
        StringBuilder body = new StringBuilder();

        if (folder == null)
        {
            PluginPages.problem(body, PluginMessages.OverviewNoFolder);
            return body.toString();
        }

        body.append("<p>").append(PluginPages.escape(PluginMessages.WorkspaceSource)).append("<br>");
        PluginPages.path(body, folder.path());
        body.append("</p>");
        explain(body);

        if (folder.content() == null || folder.content().isEmpty() && folder.content().isReadable())
            body.append("<p>").append(PluginPages.escape(PluginMessages.WorkspaceEmpty)).append("</p>");
        else
        {
            PluginPages.note(body, PluginMessages.WorkspaceNamesOnly);
            tree(body, folder.content());
        }

        if (!folder.isComplete())
            PluginPages.note(body, MessageFormat.format(PluginMessages.WorkspaceMore, LocalFolder.MAX_ENTRIES));

        return body.toString();
    }

    /** What can be in the folder. */
    private static void explain(StringBuilder body)
    {
        PluginPages.note(body, PluginMessages.WorkspaceNote);

        body.append("<ul class=\"note\">");
        for (String part : List.of(PluginMessages.WorkspaceHoldsStates, PluginMessages.WorkspaceHoldsFiles,
                        PluginMessages.WorkspaceHoldsChoice, PluginMessages.WorkspaceHoldsPlugins))
            body.append("<li>").append(PluginPages.escape(part)).append("</li>");
        body.append("</ul>");
    }

    private static void tree(StringBuilder body, LocalFolder.Folder content)
    {
        body.append("<div class=\"tree\"><div class=\"entry titles\">");
        part(body, "name", PluginMessages.WorkspaceColumnFile);
        part(body, "size", PluginMessages.WorkspaceColumnSize);
        part(body, "changed", PluginMessages.WorkspaceColumnChanged);
        body.append("</div>");
        folder(body, content, content.name());
        body.append("</div>");
    }

    /**
     * A folder that can be closed, with its folders before its files.
     *
     * @param path
     *            what identifies the folder in the page
     */
    private static void folder(StringBuilder body, LocalFolder.Folder folder, String path)
    {
        if (folder.isTest())
        {
            testFolder(body, folder);
            return;
        }

        body.append("<details open data-path=\"").append(PluginPages.escape(path)).append("\"><summary>")
                        .append(PluginPages.escape(folder.name())).append('/');
        if (!folder.isReadable())
            body.append(" <span class=\"problem\">").append(PluginPages.escape(PluginMessages.WorkspaceUnreadable))
                            .append("</span>");
        body.append("</summary>");

        for (LocalFolder.Folder inner : folder.folders())
            folder(body, inner, path + "/" + inner.name());

        for (LocalFolder.File file : folder.files())
        {
            body.append("<div class=\"entry\">");
            part(body, "name", file.name());
            part(body, "size", NumberFormat.getIntegerInstance().format(file.size()));
            part(body, "changed", PluginPages.format(file.changed()));
            body.append("</div>");
        }

        body.append("</details>");
    }

    /** In one line: nothing of it belongs to a plugin that is used. */
    private static void testFolder(StringBuilder body, LocalFolder.Folder folder)
    {
        body.append("<div class=\"entry\"><span class=\"name\">").append(PluginPages.escape(folder.name()))
                        .append("/ <span class=\"test\">").append(PluginPages.escape(PluginMessages.WorkspaceTest))
                        .append("</span></span></div>");
    }

    private static void part(StringBuilder body, String kind, String text)
    {
        body.append("<span class=\"").append(kind).append("\">").append(PluginPages.escape(text)).append("</span>");
    }
}
