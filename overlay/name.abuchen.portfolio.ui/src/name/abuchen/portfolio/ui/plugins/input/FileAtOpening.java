package name.abuchen.portfolio.ui.plugins.input;

import java.time.LocalDateTime;
import java.util.Map;
import java.util.WeakHashMap;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.model.Account;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.Portfolio;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.ui.PortfolioPlugin;

/**
 * The transactions as they were when the file was opened, for a plugin that
 * shows what has changed since then. They are kept in memory as long as the
 * file is open; saving it does not change them.
 * <p>
 * What a transaction refers to can be renamed or deleted later, so the names
 * are kept as well.
 */
@SuppressWarnings("nls")
public final class FileAtOpening
{
    private static final Gson GSON = new Gson();

    /**
     * By open file. The keys are held weakly: with the file, its entry goes as
     * well. As text, which takes a fraction of the memory of the objects.
     */
    private static final Map<Client, String> KEPT = new WeakHashMap<>();

    private FileAtOpening()
    {
    }

    /**
     * To be called when a file is opened. A second call for the same file, for
     * example for another window, changes nothing.
     */
    public static synchronized void remember(Client client)
    {
        if (KEPT.containsKey(client))
            return;

        try
        {
            KEPT.put(client, GSON.toJson(build(client)));
        }
        catch (RuntimeException e)
        {
            // no reason not to open the file
            PortfolioPlugin.log(e);
        }
    }

    /**
     * @throws IllegalStateException
     *             if the file was not remembered
     */
    /* package */ static synchronized JsonElement of(Client client)
    {
        String kept = KEPT.get(client);
        if (kept == null)
            throw new IllegalStateException("The file was not remembered when it was opened.");

        return JsonParser.parseString(kept);
    }

    /** The parts have the form they have in the document, with fewer fields. */
    private static JsonObject build(Client client)
    {
        JsonArray securities = new JsonArray();
        for (Security security : client.getSecurities())
            securities.add(entry(security.getUUID(), security.getName(), security.getCurrencyCode()));

        JsonArray accounts = new JsonArray();
        for (Account account : client.getAccounts())
            accounts.add(entry(account.getUUID(), account.getName(), account.getCurrencyCode()));

        JsonArray portfolios = new JsonArray();
        for (Portfolio portfolio : client.getPortfolios())
            portfolios.add(entry(portfolio.getUUID(), portfolio.getName(), null));

        JsonObject json = new JsonObject();
        json.addProperty("openedAt", JsonValues.dateTime(LocalDateTime.now()));
        json.add("securities", securities);
        json.add("accounts", accounts);
        json.add("portfolios", portfolios);
        json.add("transactions", TransactionList.of(client));
        return json;
    }

    private static JsonObject entry(String uuid, String name, String currency)
    {
        JsonObject json = new JsonObject();
        json.addProperty("uuid", uuid);
        json.addProperty("name", name);
        json.addProperty("currency", currency);
        return json;
    }
}
