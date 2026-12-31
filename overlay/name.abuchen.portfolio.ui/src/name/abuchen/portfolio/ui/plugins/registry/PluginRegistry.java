package name.abuchen.portfolio.ui.plugins.registry;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.text.MessageFormat;
import java.time.Duration;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.stream.Stream;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.ui.PortfolioPlugin;
import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;
import name.abuchen.portfolio.ui.plugins.state.PluginOutput;
import name.abuchen.portfolio.ui.plugins.state.PluginState;

/**
 * Reads which plugins there are. A list ("plugins.json") names the folders of
 * the plugins, in which groups and in which order they are shown; each folder
 * has the settings of its plugin, see {@link PluginSettings}. There are two
 * lists of the same form: the one of the overlay, and, if it exists, one for
 * plugins that are not part of the overlay.
 * <p>
 * The "plugins" folder of the overlay is only read. Whatever belongs to this
 * one copy of the overlay is in the folder "local" beside it: the plugins that
 * are not part of the overlay, the states of all plugins and the choice of the
 * sidebar.
 * <p>
 * The plugins are not part of the application. "apply.sh" of the overlay
 * writes the location of its "plugins" folder into a file next to this class;
 * the lists and the plugins are read from that folder, so a changed script or
 * list needs no new build.
 */
@SuppressWarnings("nls")
public final class PluginRegistry
{
    /**
     * @param folderName
     *            name of the folder of the plugin; what identifies it, so no
     *            two plugins have the same
     * @param displayName
     *            what the sidebar and the pages call the plugin
     * @param description
     *            may be empty
     * @param script
     *            absolute path of the script to run
     * @param sections
     *            the sections of the input the plugin asks for, see
     *            {@link PluginInput#SECTIONS}; null for all of them
     * @param timeout
     *            how long the script may run, if it is a Python script
     * @param state
     *            the file for the state of the plugin, which need not exist;
     *            null if the plugin is stateless
     * @param output
     *            the folder for the files the plugin writes, which need not
     *            exist
     * @param usesShared
     *            true if the plugin needs the "shared" folder; false if it is
     *            self-contained
     * @param enabled
     *            true if the sidebar shows the plugin
     */
    public record Entry(String folderName, String displayName, String description, Path script,
                    Set<String> sections, Duration timeout, Path state, Path output, boolean usesShared,
                    boolean enabled)
    {
        public ScriptLanguage language()
        {
            return ScriptLanguage.of(script);
        }

        public boolean stateful()
        {
            return state != null;
        }

        private Entry withEnabled(boolean isEnabled)
        {
            return new Entry(folderName, displayName, description, script, sections, timeout, state, output,
                            usesShared, isEnabled);
        }
    }

    /**
     * @param displayName
     *            what the sidebar and the overview call the group
     * @param description
     *            as written in the list; empty if not given
     * @param plugins
     *            the plugins of the group that can be used, in the order of
     *            the list; may be empty
     */
    public record Group(String displayName, String description, List<Entry> plugins)
    {
        /** @return this group with the plugins of the other one added */
        private Group with(Group other)
        {
            return new Group(displayName, description.isBlank() ? other.description() : description,
                            Stream.concat(plugins.stream(), other.plugins().stream()).toList());
        }
    }

    public enum Status
    {
        LOADED,
        /** the build does not contain the location of the plugins */
        NO_FOLDER,
        /** the folder has no list */
        NO_LIST,
        /** the list exists, but is not what is expected */
        UNREADABLE
    }

    /**
     * @param folder
     *            the "plugins" folder of the overlay; null if unknown
     * @param groups
     *            empty unless the status is LOADED
     * @param problems
     *            one message per group, plugin or file that was left out, or
     *            why the list as a whole is unreadable
     * @param readAt
     *            when the list was read
     */
    public record Listing(Path folder, List<Group> groups, Status status, List<String> problems, LocalTime readAt)
    {
        /** @return the plugins of all groups, in the order of the list */
        public List<Entry> plugins()
        {
            return groups.stream().flatMap(group -> group.plugins().stream()).toList();
        }

        /**
         * @return the groups with their enabled plugins alone; a group without
         *         any is left out
         */
        public List<Group> groupsInSidebar()
        {
            return groups.stream()
                            .map(group -> new Group(group.displayName(), group.description(),
                                            group.plugins().stream().filter(Entry::enabled).toList()))
                            .filter(group -> !group.plugins().isEmpty()).toList();
        }

        /** @return true if the list or something in it cannot be used */
        public boolean hasProblems()
        {
            return status != Status.LOADED || !problems.isEmpty();
        }

        /** @return the same list with this plugin enabled or not */
        public Listing with(String folderName, boolean isEnabled)
        {
            List<Group> changed = groups.stream()
                            .map(group -> new Group(group.displayName(), group.description(), group.plugins().stream()
                                            .map(plugin -> plugin.folderName().equals(folderName)
                                                            ? plugin.withEnabled(isEnabled)
                                                            : plugin)
                                            .toList()))
                            .toList();
            return new Listing(folder, changed, status, problems, readAt);
        }

        /** @return the list of the overlay; null if the folder is unknown */
        public Path file()
        {
            return folder != null ? folder.resolve(LIST) : null;
        }

        /** @return the list of the plugins that are not part of the overlay; null if there is none */
        public Path fileOfLocal()
        {
            Path file = folder != null ? localFolder(folder).resolve(PLUGINS).resolve(LIST) : null;
            return file != null && Files.isRegularFile(file) ? file : null;
        }
    }

    /** Puts the plugins of one list after the other together. */
    private static final class Collector
    {
        private final Path pluginsFolder;
        private final Path local;
        private final Set<String> hidden;

        private final List<Group> groups = new ArrayList<>();
        private final List<String> problems = new ArrayList<>();

        /** without regard to case: some systems see one file where the case differs */
        private final Set<String> names = new HashSet<>();

        private Collector(Path pluginsFolder, Path local, Set<String> hidden)
        {
            this.pluginsFolder = pluginsFolder;
            this.local = local;
            this.hidden = hidden;
        }

        /**
         * A group or a plugin that cannot be used is left out and named in the
         * problems; the others are still offered.
         *
         * @param source
         *            what a message starts with; empty for nothing
         * @throws InvalidEntry
         *             if the file as a whole is no list
         */
        private void add(Path file, String source) throws InvalidEntry
        {
            JsonElement root = JsonFields.read(file);

            if (!root.isJsonObject() || !root.getAsJsonObject().has(GROUPS)
                            || !root.getAsJsonObject().get(GROUPS).isJsonArray())
                throw new InvalidEntry(PluginMessages.ListNoGroups);

            int number = 0;
            for (JsonElement element : root.getAsJsonObject().getAsJsonArray(GROUPS))
            {
                number++;

                try
                {
                    add(group(file.getParent(), element, source));
                }
                catch (InvalidEntry e)
                {
                    problems.add(source + MessageFormat.format(PluginMessages.ListGroup, number, label(element),
                                    e.getMessage()));
                }
            }
        }

        /** Two groups of one name are one group. */
        private void add(Group group)
        {
            for (int index = 0; index < groups.size(); index++)
            {
                if (groups.get(index).displayName().equals(group.displayName()))
                {
                    groups.set(index, groups.get(index).with(group));
                    return;
                }
            }

            groups.add(group);
        }

        /**
         * @param folder
         *            the folder of the list
         */
        private Group group(Path folder, JsonElement element, String source) throws InvalidEntry
        {
            if (!element.isJsonObject())
                throw new InvalidEntry(PluginMessages.ListEntryNoObject);

            JsonObject group = element.getAsJsonObject();

            String displayName = JsonFields.text(group, DISPLAY_NAME, true);
            String description = JsonFields.text(group, "description", false);
            if (!group.has(PLUGINS) || !group.get(PLUGINS).isJsonArray())
                throw new InvalidEntry(PluginMessages.ListGroupNoPlugins);

            List<Entry> entries = new ArrayList<>();
            int number = 0;

            for (JsonElement plugin : group.getAsJsonArray(PLUGINS))
            {
                number++;

                try
                {
                    entries.add(entry(folder, plugin));
                }
                catch (InvalidEntry e)
                {
                    problems.add(source + MessageFormat.format(PluginMessages.ListEntry, displayName, number,
                                    label(plugin), e.getMessage()));
                }
            }

            return new Group(displayName, description, List.copyOf(entries));
        }

        private Entry entry(Path listFolder, JsonElement element) throws InvalidEntry
        {
            Path folder = folderOf(listFolder, element);
            PluginSettings settings = PluginSettings.read(folder);
            VersionNumber.ofInput().mustFit(settings.inputVersion(), PluginMessages.ListInputTooNew,
                            PluginMessages.ListInputTooOld);
            if (settings.usesShared())
                VersionNumber.ofShared(pluginsFolder).mustFit(settings.sharedVersion(),
                                PluginMessages.ListSharedTooNew, PluginMessages.ListSharedTooOld);

            // each plugin has a folder of its name in "local", and this one is taken there
            String name = folder.getFileName().toString();
            if (name.equalsIgnoreCase(PLUGINS))
                throw new InvalidEntry(PluginMessages.ListNameReserved, name, LOCAL + "/" + PLUGINS);

            if (!names.add(name.toLowerCase(Locale.ROOT)))
                throw new InvalidEntry(PluginMessages.ListNameTwice, name);

            return new Entry(name, settings.displayName(), settings.description(), settings.script(),
                            settings.sections(), settings.timeout(),
                            settings.stateful() ? PluginState.fileOf(local, name) : null,
                            PluginOutput.folderOf(local, name), settings.usesShared(), !hidden.contains(name));
        }

        private static Path folderOf(Path listFolder, JsonElement element) throws InvalidEntry
        {
            if (!JsonFields.isText(element) || element.getAsString().isBlank())
                throw new InvalidEntry(PluginMessages.ListEntryNoFolder);

            try
            {
                Path folder = listFolder.resolve(element.getAsString()).normalize();
                if (folder.startsWith(listFolder) && !folder.equals(listFolder))
                    return folder;
            }
            catch (InvalidPathException e)
            {
                // reported below
            }

            throw new InvalidEntry(PluginMessages.ListEntryNoFolder);
        }

        /** the name of a group or the folder of a plugin for a message, as far as it can be read */
        private static String label(JsonElement element)
        {
            JsonElement name = element.isJsonObject() ? element.getAsJsonObject().get(DISPLAY_NAME) : element;
            return JsonFields.isText(name) ? " (" + name.getAsString() + ")" : "";
        }
    }

    public static final Duration DEFAULT_TIMEOUT = PluginSettings.DEFAULT_TIMEOUT;

    /** How a plugin asks for all sections of the input in its settings. */
    public static final String ALL_SECTIONS = PluginSettings.ALL_SECTIONS;

    /** written by apply.sh: one line with the absolute path of the folder */
    private static final String LOCATION = "plugins-folder.txt";

    private static final String LIST = "plugins.json";

    /** beside the "plugins" folder: what belongs to this copy of the overlay; need not exist */
    private static final String LOCAL = "local";

    private static final String GROUPS = "groups";

    /** field of a group; also the folder in "local" for plugins that are not part of the overlay */
    private static final String PLUGINS = "plugins";

    private static final String DISPLAY_NAME = "display_name";

    private PluginRegistry()
    {
    }

    /** Reads the lists from disk; never fails, see {@link Listing#status()}. */
    public static Listing load()
    {
        Path folder = folder();
        return folder != null ? load(folder) : listing(folder, List.of(), Status.NO_FOLDER, List.of());
    }

    /* package */ static Listing load(Path folder)
    {
        Path file = folder.resolve(LIST);
        if (!Files.isRegularFile(file))
            return listing(folder, List.of(), Status.NO_LIST, List.of());

        try
        {
            return collect(folder);
        }
        catch (InvalidEntry e)
        {
            return listing(folder, List.of(), Status.UNREADABLE, List.of(e.getMessage()));
        }
        catch (RuntimeException e)
        {
            // a broken list must not keep the file from opening
            PortfolioPlugin.log(e);
            return listing(folder, List.of(), Status.UNREADABLE, List.of(String.valueOf(e.getMessage())));
        }
    }

    /**
     * @throws InvalidEntry
     *             if the list of the overlay as a whole cannot be used; the
     *             other files are optional, and a mistake there is one of the
     *             problems
     */
    private static Listing collect(Path folder) throws InvalidEntry
    {
        Path local = localFolder(folder);
        Set<String> hidden = Set.of();
        String noChoice = null;

        try
        {
            hidden = HiddenPlugins.read(local);
        }
        catch (InvalidEntry e)
        {
            noChoice = MessageFormat.format(PluginMessages.ListInFile, LOCAL + "/" + HiddenPlugins.FILE,
                            e.getMessage());
        }

        Collector collector = new Collector(folder, local, hidden);
        if (noChoice != null)
            collector.problems.add(noChoice);

        collector.add(folder.resolve(LIST), "");

        Path other = local.resolve(PLUGINS).resolve(LIST);
        if (Files.isRegularFile(other))
        {
            String name = LOCAL + "/" + PLUGINS + "/" + LIST;

            try
            {
                collector.add(other, MessageFormat.format(PluginMessages.ListInFile, name, ""));
            }
            catch (InvalidEntry e)
            {
                collector.problems.add(MessageFormat.format(PluginMessages.ListInFile, name, e.getMessage()));
            }
        }

        return listing(folder, List.copyOf(collector.groups), Status.LOADED, List.copyOf(collector.problems));
    }

    /**
     * Keeps whether the sidebar shows a plugin.
     *
     * @throws IOException
     *             if the choice cannot be kept; what was kept before stays
     */
    public static void enable(String folderName, boolean isEnabled) throws IOException
    {
        Path folder = folder();
        if (folder == null)
            throw new IOException(PluginMessages.OverviewNoFolder);

        enable(folder, folderName, isEnabled);
    }

    /* package */ static void enable(Path folder, String folderName, boolean isEnabled) throws IOException
    {
        try
        {
            HiddenPlugins.write(localFolder(folder), folderName, !isEnabled);
        }
        catch (InvalidEntry e)
        {
            throw new IOException(MessageFormat.format(PluginMessages.ListInFile, LOCAL + "/" + HiddenPlugins.FILE,
                            e.getMessage()), e);
        }
    }

    /**
     * @return the "plugins" folder of the overlay; null if it was not recorded
     *         or cannot be read
     */
    public static Path folder()
    {
        try (InputStream stream = PluginRegistry.class.getResourceAsStream(LOCATION))
        {
            if (stream == null)
                return null;

            String path = new String(stream.readAllBytes(), StandardCharsets.UTF_8).strip();
            return path.isEmpty() ? null : Path.of(path).normalize();
        }
        catch (IOException | RuntimeException e)
        {
            PortfolioPlugin.log(e);
            return null;
        }
    }

    /**
     * @param folder
     *            the "plugins" folder of the overlay
     */
    /* package */ static Path localFolder(Path folder)
    {
        return folder.resolveSibling(LOCAL);
    }

    private static Listing listing(Path folder, List<Group> groups, Status status, List<String> problems)
    {
        return new Listing(folder, groups, status, problems, LocalTime.now());
    }
}
