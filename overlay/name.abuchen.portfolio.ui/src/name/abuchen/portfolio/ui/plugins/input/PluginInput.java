package name.abuchen.portfolio.ui.plugins.input;

import java.io.File;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.TimeUnit;
import java.util.function.Function;
import java.util.function.Supplier;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.money.ExchangeRateProviderFactory;
import name.abuchen.portfolio.snapshot.ReportingPeriod;
import name.abuchen.portfolio.ui.PortfolioPlugin;
import name.abuchen.portfolio.ui.editor.PortfolioPart;
import name.abuchen.portfolio.ui.plugins.state.PluginState;
import name.abuchen.portfolio.ui.plugins.theme.PluginTheme;
import name.abuchen.portfolio.util.Interval;

/**
 * Builds the JSON document that is handed to a plugin script.
 */
@SuppressWarnings("nls")
public final class PluginInput
{
    /**
     * The version of the document. The first number goes up when something is
     * changed or removed, the second when something is added, the third when an
     * error is corrected. A plugin names the version it was written for.
     */
    public static final String API_VERSION = "0.1.0";

    /**
     * What has to be read from the user interface. Captured on the UI thread;
     * the document itself is built in the background.
     *
     * @param pluginName
     *            name of the plugin the document is for
     * @param sections
     *            the sections of {@link #SECTIONS} the plugin has asked for;
     *            null for all of them
     * @param state
     *            the file with the state of the plugin, which is then part of
     *            the document; null if the plugin is stateless
     */
    public record Context(Client client, ExchangeRateProviderFactory factory, String fileLabel, File file,
                    ReportingPeriod reportingPeriod, List<ReportingPeriod> reportingPeriods, PluginTheme theme,
                    String pluginName, Path script, Set<String> sections, Path state)
    {
    }

    /** What the builder of a section works on. */
    private record Source(Client client, ExchangeRateProviderFactory factory, LocalDate today, Interval interval)
    {
    }

    private static final Map<String, Function<Source, JsonElement>> BUILDERS = builders();

    /**
     * The sections a plugin can ask for one by one, in the order of the
     * document. Some of them take time to build or are large. The other
     * sections are small and part of every document.
     */
    public static final Set<String> SECTIONS = Collections.unmodifiableSet(BUILDERS.keySet());

    private static final Gson GSON = new GsonBuilder().disableHtmlEscaping().create();

    private PluginInput()
    {
    }

    private static Map<String, Function<Source, JsonElement>> builders()
    {
        Map<String, Function<Source, JsonElement>> builders = new LinkedHashMap<>();

        // stored in the file
        builders.put("securities", source -> ModelSections.securities(source.client()));
        builders.put("accounts", source -> ModelSections.accounts(source.client()));
        builders.put("portfolios", source -> ModelSections.portfolios(source.client()));
        builders.put("transactions", source -> TransactionList.of(source.client()));
        builders.put("watchlists", source -> ModelSections.watchlists(source.client()));
        builders.put("investmentPlans", source -> ModelSections.investmentPlans(source.client()));
        builders.put("taxonomies", source -> ModelSections.taxonomies(source.client()));
        builders.put("dashboards", source -> ModelSections.dashboards(source.client()));
        builders.put("settings", source -> ModelSections.settings(source.client()));

        // kept in memory since the file was opened
        builders.put("atOpening", source -> FileAtOpening.of(source.client()));

        // calculated by the application
        builders.put("exchangeRates", source -> CalculatedSections.exchangeRates(source.client(), source.factory()));
        builders.put("statementOfAssets", source -> CalculatedSections.statementOfAssets(source.client(),
                        source.factory(), source.today()));
        builders.put("performance", source -> CalculatedSections.performance(source.client(), source.factory(),
                        source.interval()));

        return builders;
    }

    /**
     * @param sections
     *            see {@link Context}
     * @param state
     *            see {@link Context}
     */
    public static Context capture(PortfolioPart part, String pluginName, Path script, Set<String> sections,
                    Path state, PluginTheme theme)
    {
        return new Context(part.getClient(), part.getClientInput().getExchangeRateProviderFacory(),
                        part.getClientInput().getLabel(), part.getClientInput().getFile(), part.getSelectedPeriod(),
                        part.getReportingPeriods().stream().toList(), theme, pluginName, script, sections,
                        state);
    }

    /**
     * Not called on the UI thread, so that a large file cannot freeze the
     * window. Like PP's REST API this reads the model without a lock: an edit
     * made at the same moment can make a section fail, which is then listed
     * under "errors" instead of aborting the run.
     */
    public static String toJson(Context context)
    {
        LocalDate today = LocalDate.now();
        Source source = new Source(context.client(), context.factory(), today,
                        context.reportingPeriod().toInterval(today));

        JsonObject root = new JsonObject();
        JsonArray errors = new JsonArray();
        JsonObject timings = new JsonObject();

        root.addProperty("apiVersion", API_VERSION);
        root.addProperty("generatedAt", JsonValues.dateTime(LocalDateTime.now()));

        section(root, errors, timings, "app", () -> app(context));
        section(root, errors, timings, "gui", () -> gui(context, today));
        section(root, errors, timings, "file", () -> file(context));

        // what the page of the plugin kept the last time; left out like
        // every value that does not exist
        JsonElement kept = context.state() != null ? PluginState.value(context.state()) : null;
        if (kept != null && !kept.isJsonNull())
            root.add("pluginState", kept);

        BUILDERS.forEach((name, builder) -> {
            if (context.sections() == null || context.sections().contains(name))
                section(root, errors, timings, name, () -> builder.apply(source));
        });

        root.add("errors", errors);
        root.add("timingsMillis", timings);

        return GSON.toJson(root);
    }

    private static void section(JsonObject root, JsonArray errors, JsonObject timings, String name,
                    Supplier<JsonElement> builder)
    {
        long start = System.nanoTime();

        try
        {
            root.add(name, builder.get());
        }
        catch (RuntimeException e)
        {
            PortfolioPlugin.log(e);

            JsonObject error = new JsonObject();
            error.addProperty("section", name);
            error.addProperty("message", String.valueOf(e));
            errors.add(error);
        }

        timings.addProperty(name, TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - start));
    }

    private static JsonObject app(Context context)
    {
        JsonObject json = new JsonObject();
        json.addProperty("name", "Portfolio Performance");
        json.addProperty("version", PortfolioPlugin.getDefault().getBundle().getVersion().toString());
        json.addProperty("plugin", context.pluginName());
        if (context.script() != null)
            json.addProperty("script", context.script().toString());
        return json;
    }

    private static JsonObject file(Context context)
    {
        JsonObject json = new JsonObject();
        json.addProperty("label", context.fileLabel());
        if (context.file() != null)
            json.addProperty("path", context.file().getAbsolutePath());
        json.addProperty("baseCurrency", context.client().getBaseCurrency());
        json.addProperty("version", context.client().getFileVersionAfterRead());
        return json;
    }

    private static JsonObject gui(Context context, LocalDate today)
    {
        JsonObject json = new JsonObject();
        json.addProperty("locale", Locale.getDefault().toLanguageTag());
        json.add("format", LocaleFormat.of(Locale.getDefault(Locale.Category.FORMAT)));
        json.addProperty("theme", context.theme().name());

        JsonObject colors = new JsonObject();
        context.theme().colors().forEach(colors::addProperty);
        json.add("colors", colors);

        JsonObject font = new JsonObject();
        font.addProperty("family", context.theme().fontFamily());
        font.addProperty("sizePt", context.theme().fontSize());
        json.add("font", font);

        json.addProperty("today", today.toString());
        json.add("reportingPeriod", reportingPeriod(context.reportingPeriod(), today));

        JsonArray periods = new JsonArray();
        context.reportingPeriods().forEach(p -> periods.add(reportingPeriod(p, today)));
        json.add("reportingPeriods", periods);

        return json;
    }

    private static JsonObject reportingPeriod(ReportingPeriod period, LocalDate today)
    {
        Interval interval = period.toInterval(today);

        JsonObject json = new JsonObject();
        json.addProperty("code", period.getCode());
        json.addProperty("label", period.toString());
        json.addProperty("start", interval.getStart().toString());
        json.addProperty("end", interval.getEnd().toString());
        return json;
    }
}
