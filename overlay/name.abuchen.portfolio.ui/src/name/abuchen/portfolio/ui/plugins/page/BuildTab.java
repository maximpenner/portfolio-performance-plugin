package name.abuchen.portfolio.ui.plugins.page;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.registry.Versions;

/** The tab "Build" of the "Plugins" entry: which versions work together. */
@SuppressWarnings("nls")
/* package */ final class BuildTab
{
    private BuildTab()
    {
    }

    static String of(Versions versions)
    {
        StringBuilder body = new StringBuilder();

        body.append("<table class=\"pp-table\">");
        PluginPages.header(body, "", PluginMessages.OverviewColumnVersion, PluginMessages.OverviewColumnCommit,
                        PluginMessages.OverviewColumnCommitted);
        body.append("<tbody><tr>");

        PluginPages.cell(body, PluginMessages.OverviewApplication);
        PluginPages.cell(body, versions.application());
        commit(body, versions.applicationCommit());
        body.append("</tr><tr>");

        PluginPages.cell(body, PluginMessages.OverviewOverlay);
        PluginPages.cell(body, known(versions.overlay()));
        commit(body, versions.overlayCommit());
        body.append("</tr><tr>");

        // a part of the plugin system, shown as such: moved in below it
        body.append("<td class=\"part\">").append(PluginPages.escape(PluginMessages.OverviewShared)).append("</td>");
        PluginPages.cell(body, known(versions.shared()));
        PluginPages.cell(body, "");
        PluginPages.cell(body, "");
        body.append("</tr></tbody></table>");

        PluginPages.note(body, PluginMessages.OverviewVersionsNote);
        PluginPages.note(body, PluginMessages.OverviewFoldersNote);

        return body.toString();
    }

    private static String known(String version)
    {
        return version != null ? version : PluginMessages.OverviewUnknown;
    }

    /** Two cells: the commit, as a link to its page, and its time. */
    private static void commit(StringBuilder body, Versions.Commit commit)
    {
        if (commit == null)
        {
            PluginPages.cell(body, PluginMessages.OverviewUnknown);
            PluginPages.cell(body, "");
            return;
        }

        String hash = PluginPages.escape(commit.hash());
        body.append("<td>");
        if (commit.link() != null)
            body.append("<a href=\"").append(PluginPages.escape(commit.link())).append("\">").append(hash)
                            .append("</a>");
        else
            body.append(hash);
        if (commit.isChanged())
            body.append("<br><span class=\"note\">").append(PluginPages.escape(PluginMessages.OverviewCommitChanged))
                            .append("</span>");
        body.append("</td>");

        PluginPages.cell(body, commit.time() != null ? PluginPages.format(commit.time().toInstant())
                        : PluginMessages.OverviewUnknown);
    }
}
