package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Set;
import java.util.TreeSet;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.ui.plugins.PluginMessages;

/**
 * Which plugins the user has taken out of the sidebar, by name. It is kept in
 * "sidebar.json" in the "local" folder of the overlay, apart from the
 * plugins and their list. A plugin that is not named there is in the sidebar;
 * the name of one that does not exist does no harm.
 */
@SuppressWarnings("nls")
/* package */ final class HiddenPlugins
{
    static final String FILE = "sidebar.json";

    private static final String HIDDEN = "hidden";

    /** for the file, which is also read by people */
    private static final Gson PRETTY = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();

    private HiddenPlugins()
    {
    }

    /**
     * @param folder
     *            the "local" folder; need not exist
     */
    static Set<String> read(Path folder) throws InvalidEntry
    {
        Set<String> names = new TreeSet<>();

        Path file = folder.resolve(FILE);
        if (!Files.exists(file))
            return names;

        JsonElement root = JsonFields.read(file);
        if (!root.isJsonObject() || !root.getAsJsonObject().has(HIDDEN)
                        || !root.getAsJsonObject().get(HIDDEN).isJsonArray())
            throw new InvalidEntry(PluginMessages.ListHiddenNoList, HIDDEN);

        for (JsonElement name : root.getAsJsonObject().getAsJsonArray(HIDDEN))
        {
            if (!JsonFields.isText(name))
                throw new InvalidEntry(PluginMessages.ListHiddenNoList, HIDDEN);
            names.add(name.getAsString());
        }

        return names;
    }

    /**
     * The file is read again for it, so nothing that was changed there gets
     * lost.
     *
     * @throws InvalidEntry
     *             if the file is not what is expected; it is then left as it is
     */
    static void write(Path folder, String name, boolean isHidden) throws IOException, InvalidEntry
    {
        Set<String> names = read(folder);
        if (isHidden)
            names.add(name);
        else
            names.remove(name);

        JsonArray list = new JsonArray();
        names.forEach(list::add);
        JsonObject root = new JsonObject();
        root.add(HIDDEN, list);

        Files.createDirectories(folder);

        // never a half-written file: write next to it, then replace it
        Path draft = folder.resolve(FILE + ".tmp");
        Files.writeString(draft, PRETTY.toJson(root) + "\n", StandardCharsets.UTF_8);
        Files.move(draft, folder.resolve(FILE), StandardCopyOption.REPLACE_EXISTING);
    }
}
