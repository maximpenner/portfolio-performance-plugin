package name.abuchen.portfolio.ui.plugins.page;

import java.util.Map;

import com.google.gson.Gson;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.registry.LocalFolder;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry.Status;
import name.abuchen.portfolio.ui.plugins.registry.SharedAssets;
import name.abuchen.portfolio.ui.plugins.registry.Versions;

/**
 * The page behind the "Plugins" entry, in three tabs; without a folder of
 * plugins it says only that. It uses the graphical
 * elements of the plugins, so that it looks like their pages.
 */
@SuppressWarnings("nls")
public final class PluginOverviewPage
{
    /**
     * Called by the page with the folder name of a plugin and "true" or
     * "false" for whether its checkbox is checked now. No other page has this
     * function.
     */
    public static final String ENABLE_FUNCTION = "ppEnablePlugin";

    private static final String STYLE = """
                    <style>
                      table td.check { text-align: center; }
                      table td.group { font-weight: bold; padding-top: 1.4em; }
                      table.pp-table td { white-space: normal; }
                      /* a part of what the row above names: moved in, behind the corner of a line */
                      table td.part { padding-left: 3em; }
                      table td.part::before { content: '\\2514'; display: inline-block; width: 1.3em;
                          margin-left: -1.3em; color: var(--pp-gray-foreground); }
                      .tree { max-width: 60em; }
                      .tree .entry { display: flex; gap: 1.5em; padding-block: 0.15em; }
                      .tree .name { flex: 1; overflow-wrap: anywhere; }
                      .tree .size { width: 8em; text-align: right; }
                      .tree .changed { width: 13em; }
                      .tree .size, .tree .changed, .tree .titles, .tree .test { color: var(--pp-gray-foreground); }
                      .tree .titles { font-weight: bold; }
                      .tree summary { padding: 0.15em 0; cursor: pointer; }
                      .tree summary .problem, .tree .test { margin-left: 1em; }
                      /* the content of a folder: moved in, along a line below its arrow */
                      .tree details > :not(summary) { margin-left: 0.35em; padding-left: 1.2em;
                          border-left: 1px solid color-mix(in srgb, var(--pp-foreground) 20%, transparent); }
                      /* below the names of the folders, which stand behind an arrow */
                      .tree details > .entry { padding-left: 2.1em; }
                    </style>
                    """;

    /** Without the element that makes the tabs, each has its name above its content. */
    private static final String STYLE_WITHOUT_TABS = """
                    <style>
                      pp-tab { display: block; margin-bottom: 3em; }
                      pp-tab::before { content: attr(label); font-size: 1.3em; font-weight: bold; }
                    </style>
                    """;

    /** The second part takes the message of {@link #newFiles}; a folder that was closed stays closed. */
    private static final String SCRIPT = """
                    <script>
                      document.addEventListener('change', function (event) {
                        ppFrame.call('ppEnablePlugin', event.target.value, String(event.target.checked));
                      });
                      ppFrame.listen(function (message) {
                        if (typeof message.files !== 'string') return;
                        var tab = document.getElementById('files');
                        var closed = Array.from(tab.querySelectorAll('details:not([open])'), function (folder) {
                          return folder.dataset.path;
                        });
                        tab.innerHTML = message.files;
                        tab.querySelectorAll('details').forEach(function (folder) {
                          folder.open = !closed.includes(folder.dataset.path);
                        });
                      });
                    </script>
                    """;

    private static final Gson GSON = new Gson();

    private PluginOverviewPage()
    {
    }

    /**
     * @param local
     *            null if it is not known where the folder is
     * @param elements
     *            the graphical elements; without any, the tabs are shown one
     *            below the other
     */
    public static String of(PluginRegistry.Listing listing, Versions versions, LocalFolder local,
                    SharedAssets elements)
    {
        // nothing else on the page would help to find the folder
        if (listing.status() == Status.NO_FOLDER || listing.status() == Status.NO_LIST)
            return PluginPages.page(AddRemoveTab.of(listing));

        StringBuilder body = new StringBuilder("<pp-tabs>");
        tab(body, PluginMessages.OverviewTabBuild, "", BuildTab.of(versions));
        // a problem is named there and must not be overlooked
        tab(body, PluginMessages.OverviewTabAddRemove, listing.hasProblems() ? " selected" : "",
                        AddRemoveTab.of(listing));
        tab(body, PluginMessages.OverviewTabWorkspace, " id=\"files\"", WorkspaceTab.of(local));
        body.append("</pp-tabs>").append(SCRIPT);

        return PluginPages.page(elements.scripts().isEmpty() ? STYLE + STYLE_WITHOUT_TABS : STYLE, body.toString(),
                        elements);
    }

    /** @return the message that brings the files in the page up to date */
    public static String newFiles(LocalFolder local)
    {
        return GSON.toJson(Map.of("files", WorkspaceTab.of(local)));
    }

    private static void tab(StringBuilder body, String label, String attributes, String content)
    {
        body.append("<pp-tab label=\"").append(PluginPages.escape(label)).append("\"").append(attributes).append(">")
                        .append(content).append("</pp-tab>");
    }
}
