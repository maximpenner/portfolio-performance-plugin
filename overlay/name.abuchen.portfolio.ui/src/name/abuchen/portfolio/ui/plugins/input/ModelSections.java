package name.abuchen.portfolio.ui.plugins.input;

import static name.abuchen.portfolio.ui.plugins.input.JsonValues.amount;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.date;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.dateTime;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.decimal;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.instant;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.money;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.quote;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.shares;

import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.model.Account;
import name.abuchen.portfolio.model.AccountTransaction;
import name.abuchen.portfolio.model.AccountTransferEntry;
import name.abuchen.portfolio.model.Attributable;
import name.abuchen.portfolio.model.AttributeType;
import name.abuchen.portfolio.model.Attributes;
import name.abuchen.portfolio.model.BuySellEntry;
import name.abuchen.portfolio.model.Classification;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.CrossEntry;
import name.abuchen.portfolio.model.Dashboard;
import name.abuchen.portfolio.model.InvestmentPlan;
import name.abuchen.portfolio.model.InvestmentVehicle;
import name.abuchen.portfolio.model.LatestSecurityPrice;
import name.abuchen.portfolio.model.Portfolio;
import name.abuchen.portfolio.model.PortfolioTransaction;
import name.abuchen.portfolio.model.PortfolioTransferEntry;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.model.SecurityEvent;
import name.abuchen.portfolio.model.SecurityPrice;
import name.abuchen.portfolio.model.SecurityProperty;
import name.abuchen.portfolio.model.Taxonomy;
import name.abuchen.portfolio.model.Transaction;
import name.abuchen.portfolio.model.Watchlist;
import name.abuchen.portfolio.money.Values;

/**
 * JSON for everything stored in the file: master data, prices, transactions,
 * taxonomies and settings. Entities refer to each other by UUID.
 */
@SuppressWarnings("nls")
/* package */ final class ModelSections
{
    private ModelSections()
    {
    }

    /* package */ static JsonArray securities(Client client)
    {
        JsonArray array = new JsonArray();
        for (Security security : client.getSecurities())
        {
            JsonObject json = new JsonObject();
            json.addProperty("uuid", security.getUUID());
            json.addProperty("onlineId", security.getOnlineId());
            json.addProperty("name", security.getName());
            json.addProperty("currency", security.getCurrencyCode());
            json.addProperty("targetCurrency", security.getTargetCurrencyCode());
            json.addProperty("isin", security.getIsin());
            json.addProperty("wkn", security.getWkn());
            json.addProperty("tickerSymbol", security.getTickerSymbol());
            json.addProperty("calendar", security.getCalendar());
            json.addProperty("feed", security.getFeed());
            json.addProperty("feedUrl", security.getFeedURL());
            json.addProperty("latestFeed", security.getLatestFeed());
            json.addProperty("latestFeedUrl", security.getLatestFeedURL());
            json.addProperty("note", security.getNote());
            json.addProperty("retired", security.isRetired());
            json.addProperty("isExchangeRate", security.isExchangeRate());
            json.addProperty("updatedAt", instant(security.getUpdatedAt()));
            json.add("attributes", attributes(client, security, Security.class));

            JsonArray properties = new JsonArray();
            for (SecurityProperty p : StoredField.<List<SecurityProperty>>of(security, "properties", List.of()))
            {
                JsonObject property = new JsonObject();
                property.addProperty("type", p.getType().name());
                property.addProperty("name", p.getName());
                property.addProperty("value", p.getValue());
                properties.add(property);
            }
            json.add("properties", properties);

            JsonArray events = new JsonArray();
            for (SecurityEvent event : StoredField.<List<SecurityEvent>>of(security, "events", List.of()))
                events.add(event(event));
            json.add("events", events);

            LatestSecurityPrice latest = security.getLatest();
            if (latest != null)
                json.add("latest", latest(latest));

            // one [date, value] pair per price keeps a long history compact
            JsonArray prices = new JsonArray();
            for (SecurityPrice price : security.getPrices())
            {
                JsonArray pair = new JsonArray();
                pair.add(date(price.getDate()));
                pair.add(quote(price.getValue()));
                prices.add(pair);
            }
            json.add("prices", prices);

            array.add(json);
        }
        return array;
    }

    private static JsonObject event(SecurityEvent event)
    {
        JsonObject json = new JsonObject();
        json.addProperty("type", event.getType().name());
        json.addProperty("date", date(event.getDate()));
        json.addProperty("details", event.getDetails());
        json.addProperty("source", event.getSource());

        if (event instanceof SecurityEvent.DividendEvent dividend)
        {
            json.addProperty("paymentDate", date(dividend.getPaymentDate()));
            json.add("amount", money(dividend.getAmount()));
        }

        return json;
    }

    private static JsonObject latest(LatestSecurityPrice latest)
    {
        JsonObject json = new JsonObject();
        json.addProperty("date", date(latest.getDate()));
        json.add("value", quote(latest.getValue()));

        if (latest.getHigh() != LatestSecurityPrice.NOT_AVAILABLE)
            json.add("high", quote(latest.getHigh()));
        if (latest.getLow() != LatestSecurityPrice.NOT_AVAILABLE)
            json.add("low", quote(latest.getLow()));
        if (latest.getVolume() != LatestSecurityPrice.NOT_AVAILABLE)
            json.addProperty("volume", latest.getVolume());

        return json;
    }

    /* package */ static JsonArray accounts(Client client)
    {
        JsonArray array = new JsonArray();
        for (Account account : client.getAccounts())
        {
            JsonObject json = new JsonObject();
            json.addProperty("uuid", account.getUUID());
            json.addProperty("name", account.getName());
            json.addProperty("currency", account.getCurrencyCode());
            json.addProperty("note", account.getNote());
            json.addProperty("retired", account.isRetired());
            json.addProperty("updatedAt", instant(account.getUpdatedAt()));
            json.add("attributes", attributes(client, account, Account.class));

            JsonArray transactions = new JsonArray();
            for (AccountTransaction transaction : account.getTransactions())
            {
                JsonObject tx = transaction(transaction);
                tx.addProperty("type", transaction.getType().name());
                tx.addProperty("exDate", dateTime(transaction.getExDate()));
                transactions.add(tx);
            }
            json.add("transactions", transactions);

            array.add(json);
        }
        return array;
    }

    /* package */ static JsonArray portfolios(Client client)
    {
        JsonArray array = new JsonArray();
        for (Portfolio portfolio : client.getPortfolios())
        {
            JsonObject json = new JsonObject();
            json.addProperty("uuid", portfolio.getUUID());
            json.addProperty("name", portfolio.getName());
            json.addProperty("note", portfolio.getNote());
            json.addProperty("retired", portfolio.isRetired());
            json.addProperty("updatedAt", instant(portfolio.getUpdatedAt()));

            Account reference = portfolio.getReferenceAccount();
            if (reference != null)
                json.addProperty("referenceAccount", reference.getUUID());

            json.add("attributes", attributes(client, portfolio, Portfolio.class));

            JsonArray transactions = new JsonArray();
            for (PortfolioTransaction transaction : portfolio.getTransactions())
            {
                JsonObject tx = transaction(transaction);
                tx.addProperty("type", transaction.getType().name());
                transactions.add(tx);
            }
            json.add("transactions", transactions);

            array.add(json);
        }
        return array;
    }

    /**
     * A transaction as it is stored. A purchase consists of two records: one
     * in the portfolio (shares) and one in the account (cash); "crossEntry"
     * links the two. {@link TransactionList} has one entry for both.
     */
    private static JsonObject transaction(Transaction transaction)
    {
        JsonObject json = new JsonObject();
        json.addProperty("uuid", transaction.getUUID());
        json.addProperty("dateTime", dateTime(transaction.getDateTime()));
        json.addProperty("currency", transaction.getCurrencyCode());
        json.add("amount", amount(transaction.getAmount()));

        if (transaction.getShares() != 0)
            json.add("shares", shares(transaction.getShares()));
        if (transaction.getSecurity() != null)
            json.addProperty("security", transaction.getSecurity().getUUID());

        json.addProperty("note", transaction.getNote());
        json.addProperty("source", transaction.getSource());
        json.addProperty("updatedAt", instant(transaction.getUpdatedAt()));

        json.add("units", units(transaction));

        CrossEntry crossEntry = transaction.getCrossEntry();
        if (crossEntry != null)
            json.add("crossEntry", crossEntry(crossEntry, transaction));

        return json;
    }

    /** The parts of the amount: fees, taxes, and the gross value in the currency of the security. */
    /* package */ static JsonArray units(Transaction transaction)
    {
        JsonArray units = new JsonArray();
        transaction.getUnits().forEach(unit -> {
            JsonObject u = new JsonObject();
            u.addProperty("type", unit.getType().name());
            u.add("amount", money(unit.getAmount()));
            if (unit.getForex() != null)
            {
                u.add("forex", money(unit.getForex()));
                u.add("exchangeRate", decimal(unit.getExchangeRate()));
            }
            units.add(u);
        });
        return units;
    }

    private static JsonObject crossEntry(CrossEntry crossEntry, Transaction transaction)
    {
        JsonObject json = new JsonObject();

        if (crossEntry instanceof BuySellEntry)
            json.addProperty("type", "BUY_SELL");
        else if (crossEntry instanceof AccountTransferEntry)
            json.addProperty("type", "ACCOUNT_TRANSFER");
        else if (crossEntry instanceof PortfolioTransferEntry)
            json.addProperty("type", "PORTFOLIO_TRANSFER");

        Object owner = crossEntry.getCrossOwner(transaction);
        if (owner instanceof Account account)
            json.addProperty("account", account.getUUID());
        else if (owner instanceof Portfolio portfolio)
            json.addProperty("portfolio", portfolio.getUUID());

        Transaction other = crossEntry.getCrossTransaction(transaction);
        if (other != null)
            json.addProperty("transaction", other.getUUID());

        return json;
    }

    /**
     * Custom attributes as PP displays them, keyed by the id of the attribute
     * type (see settings.attributeTypes).
     */
    private static JsonObject attributes(Client client, Attributable object, Class<? extends Attributable> target)
    {
        JsonObject json = new JsonObject();

        Attributes attributes = StoredField.of(object, "attributes", null);
        if (attributes == null)
            return json;

        Map<String, Object> stored = attributes.getMap();

        client.getSettings().getAttributeTypes().filter(type -> type.supports(target)).forEach(type -> {
            Object value = stored.get(type.getId());
            if (value == null || type.getConverter() instanceof AttributeType.ImageConverter)
                return;

            try
            {
                json.addProperty(type.getId(), type.getConverter().toString(value));
            }
            catch (RuntimeException e)
            {
                // the stored value does not fit the type (anymore)
                json.addProperty(type.getId(), String.valueOf(value));
            }
        });

        return json;
    }

    /* package */ static JsonArray watchlists(Client client)
    {
        JsonArray array = new JsonArray();
        for (Watchlist watchlist : client.getWatchlists())
        {
            JsonObject json = new JsonObject();
            json.addProperty("name", watchlist.getName());

            JsonArray securities = new JsonArray();
            watchlist.getSecurities().forEach(s -> securities.add(s.getUUID()));
            json.add("securities", securities);

            array.add(json);
        }
        return array;
    }

    /* package */ static JsonArray investmentPlans(Client client)
    {
        JsonArray array = new JsonArray();
        for (InvestmentPlan plan : client.getPlans())
        {
            JsonObject json = new JsonObject();
            json.addProperty("name", plan.getName());
            json.addProperty("note", plan.getNote());
            json.addProperty("type", plan.getPlanType().name());
            json.addProperty("currency", plan.getCurrencyCode());

            if (plan.getSecurity() != null)
                json.addProperty("security", plan.getSecurity().getUUID());
            if (plan.getPortfolio() != null)
                json.addProperty("portfolio", plan.getPortfolio().getUUID());
            if (plan.getAccount() != null)
                json.addProperty("account", plan.getAccount().getUUID());

            json.addProperty("autoGenerate", plan.isAutoGenerate());
            json.addProperty("start", date(plan.getStart()));
            json.addProperty("interval", plan.getInterval());
            json.add("amount", amount(plan.getAmount()));
            json.add("fees", amount(plan.getFees()));
            json.add("taxes", amount(plan.getTaxes()));
            json.add("attributes", attributes(client, plan, InvestmentPlan.class));

            JsonArray transactions = new JsonArray();
            plan.getTransactions().forEach(t -> transactions.add(t.getUUID()));
            json.add("transactions", transactions);

            array.add(json);
        }
        return array;
    }

    /* package */ static JsonArray taxonomies(Client client)
    {
        JsonArray array = new JsonArray();
        for (Taxonomy taxonomy : client.getTaxonomies())
        {
            JsonObject json = new JsonObject();
            json.addProperty("id", taxonomy.getId());
            json.addProperty("name", taxonomy.getName());
            json.addProperty("source", taxonomy.getSource());

            if (taxonomy.getDimensions() != null)
            {
                JsonArray dimensions = new JsonArray();
                taxonomy.getDimensions().forEach(dimensions::add);
                json.add("dimensions", dimensions);
            }

            if (taxonomy.getRoot() != null)
                json.add("root", classification(taxonomy.getRoot()));

            array.add(json);
        }
        return array;
    }

    private static JsonObject classification(Classification classification)
    {
        JsonObject json = new JsonObject();
        json.addProperty("id", classification.getId());
        json.addProperty("name", classification.getName());
        json.addProperty("key", classification.getKey());
        json.addProperty("note", classification.getNote());
        json.addProperty("color", classification.getColor());
        // percentage of the parent: 100 means all of it
        json.add("weight", decimal(classification.getWeight(), Values.Weight.precision()));
        json.addProperty("rank", classification.getRank());

        JsonArray assignments = new JsonArray();
        for (Classification.Assignment assignment : classification.getAssignments())
        {
            InvestmentVehicle vehicle = assignment.getInvestmentVehicle();

            JsonObject a = new JsonObject();
            a.addProperty("type", vehicle instanceof Security ? "security" : "account");
            a.addProperty("uuid", vehicle.getUUID());
            a.addProperty("name", vehicle.getName());
            a.add("weight", decimal(assignment.getWeight(), Values.Weight.precision()));
            a.addProperty("rank", assignment.getRank());
            assignments.add(a);
        }
        json.add("assignments", assignments);

        JsonArray children = new JsonArray();
        for (Classification child : classification.getChildren())
            children.add(classification(child));
        json.add("children", children);

        return json;
    }

    /* package */ static JsonObject settings(Client client)
    {
        JsonObject json = new JsonObject();

        JsonArray bookmarks = new JsonArray();
        client.getSettings().getBookmarks().forEach(bookmark -> {
            JsonObject b = new JsonObject();
            b.addProperty("label", bookmark.getLabel());
            b.addProperty("pattern", bookmark.getPattern());
            b.addProperty("separator", bookmark.isSeparator());
            bookmarks.add(b);
        });
        json.add("bookmarks", bookmarks);

        JsonArray attributeTypes = new JsonArray();
        client.getSettings().getAttributeTypes().forEach(type -> {
            JsonObject t = new JsonObject();
            t.addProperty("id", type.getId());
            t.addProperty("name", type.getName());
            t.addProperty("columnLabel", type.getColumnLabel());
            t.addProperty("source", type.getSource());
            if (type.getTarget() != null)
                t.addProperty("target", type.getTarget().getSimpleName());
            if (type.getType() != null)
                t.addProperty("type", type.getType().getSimpleName());
            if (type.getConverter() != null)
                t.addProperty("converter", type.getConverter().getClass().getSimpleName());
            attributeTypes.add(t);
        });
        json.add("attributeTypes", attributeTypes);

        // saved view configurations (columns, filters, chart series, ...)
        JsonObject configurationSets = new JsonObject();
        client.getSettings().getConfigurationSets().forEach(entry -> {
            JsonArray configurations = new JsonArray();
            entry.getValue().getConfigurations().forEach(config -> {
                JsonObject c = new JsonObject();
                c.addProperty("uuid", config.getUUID());
                c.addProperty("name", config.getName());
                c.addProperty("data", config.getData());
                configurations.add(c);
            });
            configurationSets.add(entry.getKey(), configurations);
        });
        json.add("configurationSets", configurationSets);

        return json;
    }

    /* package */ static JsonArray dashboards(Client client)
    {
        JsonArray array = new JsonArray();
        client.getDashboards().forEach(dashboard -> {
            JsonObject json = new JsonObject();
            json.addProperty("id", dashboard.getId());
            json.addProperty("name", dashboard.getName());
            json.add("configuration", map(StoredField.of(dashboard, "configuration", null)));

            JsonArray columns = new JsonArray();
            for (Dashboard.Column column : StoredField.<List<Dashboard.Column>>of(dashboard, "columns", List.of()))
            {
                JsonObject c = new JsonObject();
                c.addProperty("weight", column.getWeight());

                JsonArray widgets = new JsonArray();
                for (Dashboard.Widget widget : column.getWidgets())
                {
                    JsonObject w = new JsonObject();
                    w.addProperty("type", widget.getType());
                    w.addProperty("label", widget.getLabel());
                    w.add("configuration", map(StoredField.of(widget, "configuration", null)));
                    widgets.add(w);
                }
                c.add("widgets", widgets);

                columns.add(c);
            }
            json.add("columns", columns);

            array.add(json);
        });
        return array;
    }

    private static JsonObject map(Map<String, String> map)
    {
        JsonObject json = new JsonObject();
        if (map != null)
            map.forEach(json::addProperty);
        return json;
    }
}
