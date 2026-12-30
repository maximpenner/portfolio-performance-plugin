package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.ui.PortfolioPlugin;

/**
 * What the "shared" folder of the overlay offers to a script that runs inside
 * the page: the graphical elements and the code shared by JavaScript plugins.
 * A Python plugin reads the elements itself, see {@link PythonFiles}.
 *
 * @param styles
 *            content of the style sheets, in loading order
 * @param scripts
 *            content of the scripts, in loading order
 */
@SuppressWarnings("nls")
public record SharedAssets(List<String> styles, List<String> scripts)
{
    public static final SharedAssets NONE = new SharedAssets(List.of(), List.of());

    private static final String WEB = "shared/web";

    /** names the files of the graphical elements; also read by the Python library */
    private static final String MANIFEST = "assets.json";

    private static final String JAVASCRIPT = "shared/javascript";

    /**
     * @param pluginsFolder
     *            the "plugins" folder of the overlay; null if unknown, or if
     *            the plugin does not use the shared files
     * @param source
     *            the scripts of the plugin; files of an element are added
     *            only if a script mentions the element: by the name of its
     *            tag, or by another text the list of files names for it
     *            ("mentionedAs")
     */
    public static SharedAssets load(Path pluginsFolder, String source) throws IOException
    {
        List<String> styles = new ArrayList<>();
        List<String> scripts = new ArrayList<>();

        if (pluginsFolder != null)
        {
            addElements(pluginsFolder.resolve(WEB), source, styles, scripts);
            addSharedCode(pluginsFolder.resolve(JAVASCRIPT), scripts);
        }

        return new SharedAssets(List.copyOf(styles), List.copyOf(scripts));
    }

    /**
     * What every page has, for a page of the application itself. It can do
     * without: never fails, nothing is returned then.
     */
    public static SharedAssets forOwnPage()
    {
        return forOwnPage(PluginRegistry.folder());
    }

    /* package */ static SharedAssets forOwnPage(Path pluginsFolder)
    {
        if (pluginsFolder == null)
            return NONE;

        List<String> styles = new ArrayList<>();
        List<String> scripts = new ArrayList<>();

        try
        {
            addElements(pluginsFolder.resolve(WEB), "", styles, scripts);
            return new SharedAssets(List.copyOf(styles), List.copyOf(scripts));
        }
        catch (IOException | RuntimeException e)
        {
            PortfolioPlugin.log(e);
            return NONE;
        }
    }

    private static void addElements(Path web, String source, List<String> styles, List<String> scripts)
                    throws IOException
    {
        if (!Files.isRegularFile(web.resolve(MANIFEST)))
            return;

        JsonObject manifest = JsonParser.parseString(read(web.resolve(MANIFEST))).getAsJsonObject();

        addFiles(web, manifest.getAsJsonObject("always"), styles, scripts);

        for (Map.Entry<String, JsonElement> element : manifest.getAsJsonObject("elements").entrySet())
        {
            JsonObject files = element.getValue().getAsJsonObject();

            if (isMentioned(source, element.getKey(), files))
                addFiles(web, files, styles, scripts);
        }
    }

    private static boolean isMentioned(String source, String tag, JsonObject files)
    {
        if (source.contains(tag))
            return true;

        // a script can build the element with a function of the shared code
        // and never write the tag itself
        if (files.has("mentionedAs"))
        {
            for (JsonElement text : files.getAsJsonArray("mentionedAs"))
            {
                if (source.contains(text.getAsString()))
                    return true;
            }
        }

        return false;
    }

    private static void addFiles(Path web, JsonObject files, List<String> styles, List<String> scripts)
                    throws IOException
    {
        for (JsonElement name : files.getAsJsonArray("styles"))
            styles.add(read(web.resolve(name.getAsString())));

        for (JsonElement name : files.getAsJsonArray("scripts"))
            scripts.add(read(web.resolve(name.getAsString())));
    }

    private static void addSharedCode(Path folder, List<String> scripts) throws IOException
    {
        if (!Files.isDirectory(folder))
            return;

        for (Path file : PluginFiles.of(folder))
        {
            if (file.toString().endsWith(".js"))
                scripts.add(read(folder.resolve(file)));
        }
    }

    private static String read(Path file) throws IOException
    {
        return Files.readString(file, StandardCharsets.UTF_8);
    }
}
