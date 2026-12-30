package name.abuchen.portfolio.ui.plugins.page;

import java.nio.file.Files;
import java.text.MessageFormat;
import java.util.ArrayList;
import java.util.List;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.ui.plugins.registry.ScriptLanguage;

/**
 * The tab "Add/Remove" of the "Plugins" entry: where the list of plugins is,
 * and what it says about each group and each plugin, with a checkbox that adds
 * the plugin to the sidebar or removes it from there.
 */
@SuppressWarnings("nls")
/* package */ final class AddRemoveTab
{
    private AddRemoveTab()
    {
    }

    static String of(PluginRegistry.Listing listing)
    {
        StringBuilder body = new StringBuilder();

        switch (listing.status())
        {
            case NO_FOLDER -> PluginPages.problem(body, PluginMessages.OverviewNoFolder);
            case NO_LIST -> PluginPages.problem(body,
                            MessageFormat.format(PluginMessages.OverviewNoList, listing.file()));
            case UNREADABLE -> {
                PluginPages.problem(body, MessageFormat.format(PluginMessages.OverviewBrokenList, listing.file()));
                listing.problems().forEach(
                                detail -> body.append("<pre>").append(PluginPages.escape(detail)).append("</pre>"));
            }
            default -> {
                body.append("<p>").append(PluginPages.escape(PluginMessages.OverviewSource)).append("<br>");
                PluginPages.path(body, listing.file());
                if (listing.fileOfLocal() != null)
                {
                    body.append("<br>");
                    PluginPages.path(body, listing.fileOfLocal());
                }
                body.append("</p>");
                PluginPages.problems(body, PluginMessages.OverviewLeftOut, listing.problems());
                table(body, listing);
            }
        }

        return body.toString();
    }

    /** One table for all groups, so that the columns line up; each group starts with a row of its own. */
    private static void table(StringBuilder body, PluginRegistry.Listing listing)
    {
        String[] titles = new String[] { PluginMessages.OverviewColumnPlugin, PluginMessages.OverviewColumnLanguage,
                        PluginMessages.OverviewColumnDescription, PluginMessages.OverviewColumnInput,
                        PluginMessages.OverviewColumnState, PluginMessages.OverviewColumnEnabled };

        body.append("<table class=\"pp-table\">");
        PluginPages.header(body, titles);
        body.append("<tbody>");

        for (PluginRegistry.Group group : listing.groups())
        {
            body.append("<tr><td class=\"group\" colspan=\"").append(titles.length).append("\">")
                            .append(PluginPages.escape(group.displayName())).append("</td></tr>");

            if (group.plugins().isEmpty())
                body.append("<tr><td class=\"note\" colspan=\"").append(titles.length).append("\">")
                                .append(PluginPages.escape(PluginMessages.OverviewGroupEmpty)).append("</td></tr>");

            for (PluginRegistry.Entry plugin : group.plugins())
                row(body, plugin);
        }

        body.append("</tbody></table>");
    }

    private static void row(StringBuilder body, PluginRegistry.Entry plugin)
    {
        body.append("<tr><td>").append(PluginPages.escape(plugin.displayName()));
        if (!Files.isRegularFile(plugin.script()))
            body.append("<br><span class=\"problem\">")
                            .append(PluginPages.escape(PluginMessages.OverviewScriptMissing)).append("</span>");
        body.append("</td>");

        PluginPages.cell(body, plugin.language().toString());
        PluginPages.cell(body, plugin.description());
        PluginPages.cell(body, input(plugin));
        PluginPages.cell(body, plugin.stateful() ? PluginMessages.OverviewStateful : PluginMessages.OverviewStateless);

        body.append("<td class=\"check\"><input type=\"checkbox\" value=\"")
                        .append(PluginPages.escape(plugin.folderName())).append("\" aria-label=\"")
                        .append(PluginPages.escape(plugin.displayName())).append("\"")
                        .append(plugin.enabled() ? " checked" : "").append("></td></tr>");
    }

    /**
     * What the plugin asks for in its settings: which sections, written as
     * there and in the order of the input, and a time limit of its own. Empty
     * if it asks for nothing. A JavaScript plugin has no time limit, whatever
     * its settings say.
     */
    private static String input(PluginRegistry.Entry plugin)
    {
        List<String> parts = new ArrayList<>();

        if (plugin.sections() == null)
            parts.add(PluginRegistry.ALL_SECTIONS);
        else if (!plugin.sections().isEmpty())
            parts.add(String.join(", ", PluginInput.SECTIONS.stream().filter(plugin.sections()::contains).toList()));

        if (plugin.language() == ScriptLanguage.PYTHON && !plugin.timeout().equals(PluginRegistry.DEFAULT_TIMEOUT))
            parts.add(MessageFormat.format(PluginMessages.OverviewTimeout,
                            String.valueOf(plugin.timeout().toSeconds())));

        return String.join("; ", parts);
    }
}
