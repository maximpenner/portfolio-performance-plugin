package name.abuchen.portfolio.ui.plugins.state;

import java.io.IOException;
import java.nio.BufferOverflowException;
import java.nio.CharBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.ui.PortfolioPlugin;

/**
 * What the user entered in the page of a plugin, kept from one run to the
 * next. The page decides what that is: it hands over a JSON text
 * ("ppSaveState"), and every later page of the plugin finds it as
 * "window.ppState". The script of the plugin gets it as well, as part of
 * its input. Only a plugin whose settings call it stateful keeps a state.
 * <p>
 * The text is stored in the folder the plugin has in the "local" folder of the
 * overlay, "local/example/state/state.json": apart from the plugin, whose
 * folder can be replaced, and apart from the application.
 */
@SuppressWarnings("nls")
public final class PluginState
{
    /** the function a page calls with the JSON text to keep */
    public static final String SAVE_FUNCTION = "ppSaveState";

    /** more than that is no state of a page any more */
    public static final int MAX_CHARS = 1024 * 1024;

    /** the page finds its state here; null if nothing was kept yet */
    private static final String VARIABLE = "window.ppState";

    private static final String FILE = "state/state.json";

    private static final String NOTHING = "null";

    /** escapes what could end a script element */
    private static final Gson GSON = new Gson();

    /** for the file, which is also read by people; what a page gets is escaped when it is read */
    private static final Gson PRETTY = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();

    private PluginState()
    {
    }

    /**
     * @param localFolder
     *            the "local" folder of the overlay
     * @param pluginName
     *            what identifies the plugin
     * @return the file for the state of the plugin; need not exist
     */
    public static Path fileOf(Path localFolder, String pluginName)
    {
        return localFolder.resolve(pluginName).resolve(FILE);
    }

    /**
     * @return the kept JSON text; "null" if nothing was kept, or if the file
     *         cannot be read or is no JSON
     */
    public static String read(Path file)
    {
        if (!Files.isRegularFile(file))
            return NOTHING;

        try
        {
            return normalize(Files.readString(file, StandardCharsets.UTF_8).strip());
        }
        catch (IOException | IllegalArgumentException e)
        {
            PortfolioPlugin.log(e);
            return NOTHING;
        }
    }

    /**
     * @return the file as it is, for people, also if it is no JSON; null if
     *         nothing was kept
     */
    public static String text(Path file) throws IOException
    {
        // unlike readString, this does not fail on a byte that is no text
        return Files.isRegularFile(file) ? new String(Files.readAllBytes(file), StandardCharsets.UTF_8) : null;
    }

    /**
     * @return what was kept, for the input of the script; JSON null if
     *         nothing was kept
     */
    public static JsonElement value(Path file)
    {
        return JsonParser.parseString(read(file));
    }

    /**
     * The plugin can be open for several files at once, each page with the
     * state as it was when the page was made. Only what this page has changed
     * is therefore written, or it would undo what another one has kept since.
     *
     * @param known
     *            the state this page was made with or, later, what this method
     *            returned the last time
     * @param json
     *            the state as this page wants it
     * @return the state as this page knows it from now on
     * @throws IllegalArgumentException
     *             if the text is no JSON or too long; the file is then left
     *             as it is
     */
    public static String write(Path file, String known, String json) throws IOException
    {
        String wanted = normalize(json);
        String text = normalize(GSON.toJson(JsonChange.apply(JsonParser.parseString(known),
                        JsonParser.parseString(wanted), value(file))));

        Files.createDirectories(file.getParent());

        // never a half-written file: write next to it, then replace it
        Path draft = file.resolveSibling(file.getFileName() + ".tmp");
        Files.writeString(draft, forFile(text) + "\n", StandardCharsets.UTF_8);
        Files.move(draft, file, StandardCopyOption.REPLACE_EXISTING);

        return wanted;
    }

    /**
     * One value per line, or the text as it is if it would get too long that
     * way: line breaks and indents can be many times the text itself.
     */
    private static String forFile(String text)
    {
        CharBuffer pretty = CharBuffer.allocate(MAX_CHARS);
        try
        {
            PRETTY.toJson(JsonParser.parseString(text), pretty);
            return pretty.flip().toString();
        }
        catch (BufferOverflowException e)
        {
            return text;
        }
    }

    /** Forgets what was kept; nothing happens if nothing was kept. */
    public static void delete(Path file) throws IOException
    {
        Files.deleteIfExists(file);
    }

    /**
     * @param kept
     *            the state as {@link #read} returns it
     * @return a script element that gives the page the kept state, and the
     *         function to keep another one
     */
    public static String asScript(String kept)
    {
        return script(VARIABLE, kept, SAVE_FUNCTION, MAX_CHARS);
    }

    /**
     * @param json
     *            as {@link #normalize} returns it
     */
    static String script(String variable, String json, String saveFunction, int maxChars)
    {
        return "<script>" + variable + "=" + json + ";ppFrame.offer('" + saveFunction + "'," + maxChars
                        + ");</script>";
    }

    static String normalize(String json)
    {
        return normalize(json, MAX_CHARS);
    }

    /**
     * @return the same JSON in one line, without anything that could end the
     *         script element it is put into
     * @throws IllegalArgumentException
     *             if the text is missing, longer than maxChars or no JSON
     */
    static String normalize(String json, int maxChars)
    {
        checkLength(json, maxChars);

        try
        {
            String text = GSON.toJson(JsonParser.parseString(json));
            // a sign that could end the element takes six; what is kept has to pass here again
            checkLength(text, maxChars);
            return text;
        }
        catch (JsonParseException e)
        {
            throw new IllegalArgumentException("text is no JSON: " + e.getMessage(), e);
        }
    }

    private static void checkLength(String text, int maxChars)
    {
        if (text == null || text.length() > maxChars)
            throw new IllegalArgumentException("text missing or longer than " + maxChars + " characters");
    }
}
