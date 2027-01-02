package name.abuchen.portfolio.ui.plugins.page;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;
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
        body.append("<tbody>");

        row(body, PluginMessages.OverviewApplication, versions.application(), versions.applicationCommit());
        row(body, PluginMessages.OverviewOverlay, known(versions.overlay()), versions.overlayCommit());

        // the parts of the plugin system, shown as such: moved in below it. The input is made by this build
        part(body, PluginMessages.OverviewInput, PluginInput.API_VERSION);
        part(body, PluginMessages.OverviewShared, known(versions.shared()));
        body.append("</tbody></table>");

        PluginPages.note(body, PluginMessages.OverviewVersionsNote);
        PluginPages.note(body, PluginMessages.OverviewFoldersNote);

        return body.toString();
    }

    /** A line with the commit it was built from. */
    private static void row(StringBuilder body, String name, String version, Versions.Commit commit)
    {
        body.append("<tr>");
        PluginPages.cell(body, name);
        PluginPages.cell(body, version);
        commit(body, commit);
        body.append("</tr>");
    }

    /** A line without a commit: it has the one of the plugin system. */
    private static void part(StringBuilder body, String name, String version)
    {
        body.append("<tr><td class=\"part\">").append(PluginPages.escape(name)).append("</td>");
        PluginPages.cell(body, version);
        PluginPages.cell(body, "");
        PluginPages.cell(body, "");
        body.append("</tr>");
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
