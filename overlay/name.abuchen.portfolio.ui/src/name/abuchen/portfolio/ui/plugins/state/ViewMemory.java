package name.abuchen.portfolio.ui.plugins.state;

import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * How the page of a plugin looked when it was left: which tab was shown,
 * which sections were open, how a table was sorted. The page decides what
 * that is: it hands over a JSON text ("ppSaveView"), and the next page of
 * the plugin in the same file finds it as "window.ppView".
 * <p>
 * Unlike the {@link PluginState state} of a plugin, this is no data: it is
 * kept in memory only, for each open file on its own, and it is gone when
 * the file is closed. Nothing is written anywhere, and the script of the
 * plugin does not get it.
 */
@SuppressWarnings("nls")
public final class ViewMemory
{
    /** the function a page calls with the JSON text to keep */
    public static final String SAVE_FUNCTION = "ppSaveView";

    /** a page has a few hundred elements at most; more than that is no view */
    public static final int MAX_CHARS = 100 * 1024;

    /** the page finds its view here; null if nothing was kept yet */
    private static final String VARIABLE = "window.ppView";

    private static final String NOTHING = "null";

    /**
     * By open file, then by the script of the plugin. The keys are held
     * weakly: with the file, its views go as well.
     */
    private static final Map<Object, Map<Path, String>> KEPT = new WeakHashMap<>();

    private ViewMemory()
    {
    }

    /**
     * @param file
     *            what stands for the open file, and lives as long as it is
     *            open
     * @return the kept JSON text; "null" if nothing was kept
     */
    public static synchronized String read(Object file, Path script)
    {
        Map<Path, String> views = KEPT.get(file);
        return views == null ? NOTHING : views.getOrDefault(script, NOTHING);
    }

    /**
     * @throws IllegalArgumentException
     *             if the text is no JSON or too long; what was kept before
     *             stays
     */
    public static synchronized void write(Object file, Path script, String json)
    {
        String text = PluginState.normalize(json, MAX_CHARS);
        KEPT.computeIfAbsent(file, key -> new HashMap<>()).put(script, text);
    }

    /** Forgets what was kept; nothing happens if nothing was kept. */
    public static synchronized void forget(Object file, Path script)
    {
        Map<Path, String> views = KEPT.get(file);
        if (views != null)
            views.remove(script);
    }

    /**
     * @return a script element that gives the page the kept view, and the
     *         function to keep another one
     */
    public static String asScript(Object file, Path script)
    {
        return PluginState.script(VARIABLE, read(file, script), SAVE_FUNCTION, MAX_CHARS);
    }
}
