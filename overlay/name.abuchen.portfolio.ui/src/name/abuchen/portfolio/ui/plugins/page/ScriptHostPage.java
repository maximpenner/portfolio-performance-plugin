package name.abuchen.portfolio.ui.plugins.page;

import java.io.IOException;
import java.nio.file.Path;
import java.util.stream.Collectors;

import com.google.gson.Gson;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.registry.PluginFiles;
import name.abuchen.portfolio.ui.plugins.registry.SharedAssets;

/**
 * The page for a script that runs inside the browser of the view: the input,
 * the shared files if the plugin uses them, and the files of the plugin in one
 * document. The browser runs the script every time it loads the page, always
 * with the input stored in the page.
 */
@SuppressWarnings("nls")
public final class ScriptHostPage
{
    /** next to this class; starts the script and shows its errors */
    private static final String HOST = "script-host.js";

    // escapes <, > and & as well, so a string can stand inside a <script>
    private static final Gson GSON = new Gson();

    private ScriptHostPage()
    {
    }

    /**
     * @param input
     *            the JSON document for the script
     * @param pluginsFolder
     *            the "plugins" folder of the overlay, for the shared files;
     *            null if the plugin does not use them or the folder is unknown
     * @throws IOException
     *             if a file of the plugin or a shared file cannot be read
     */
    public static String build(Path script, String input, Path pluginsFolder) throws IOException
    {
        String fileName = script.getFileName().toString();
        PluginFiles own = PluginFiles.load(script);
        // an element can be mentioned in any of the scripts
        SharedAssets shared = SharedAssets.load(pluginsFolder,
                        own.scripts().stream().map(PluginFiles.Source::content).collect(Collectors.joining("\n")));

        StringBuilder page = new StringBuilder(input.length() + 64 * 1024);
        page.append("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>");
        page.append(fileName.replace("&", "&amp;").replace("<", "&lt;"));
        page.append("</title>");

        for (String style : shared.styles())
            page.append(PluginPages.style(style));

        // after the shared ones, so that the plugin has the last word
        for (PluginFiles.Source style : own.styles())
            page.append(PluginPages.style(style.content()));

        page.append("</head><body>");

        // "<" occurs only inside JSON strings, where it may be written as an
        // escape; no text of the input can then end the element
        page.append("<script type=\"application/json\" id=\"pp-input\">");
        page.append(input.replace("<", "\\u003c"));
        page.append("</script>");

        for (String code : shared.scripts())
            page.append(PluginPages.script(code));

        page.append(PluginPages.script(SandboxPage.resource(ScriptHostPage.class, HOST)));

        page.append("<script>ppHost.run(");
        page.append(GSON.toJson(own.scripts())).append(", ");
        page.append(GSON.toJson(PluginMessages.PageErrorTitle));
        page.append(");</script>");

        page.append("</body></html>");
        return page.toString();
    }
}
