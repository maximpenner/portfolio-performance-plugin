package name.abuchen.portfolio.ui.plugins.input;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.math.BigDecimal;
import java.nio.file.Path;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.model.Account;
import name.abuchen.portfolio.model.AccountTransaction;
import name.abuchen.portfolio.model.AccountTransferEntry;
import name.abuchen.portfolio.model.Attributable;
import name.abuchen.portfolio.model.AttributeType;
import name.abuchen.portfolio.model.Attributes;
import name.abuchen.portfolio.model.BuySellEntry;
import name.abuchen.portfolio.model.Classification;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.ClientFactory;
import name.abuchen.portfolio.model.ConfigurationSet;
import name.abuchen.portfolio.model.Dashboard;
import name.abuchen.portfolio.model.InvestmentPlan;
import name.abuchen.portfolio.model.LatestSecurityPrice;
import name.abuchen.portfolio.model.Portfolio;
import name.abuchen.portfolio.model.PortfolioTransaction;
import name.abuchen.portfolio.model.PortfolioTransferEntry;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.model.SecurityEvent;
import name.abuchen.portfolio.model.SecurityPrice;
import name.abuchen.portfolio.model.SecurityProperty;
import name.abuchen.portfolio.model.Taxonomy;
import name.abuchen.portfolio.model.Transaction.Unit;
import name.abuchen.portfolio.model.Watchlist;
import name.abuchen.portfolio.money.CurrencyUnit;
import name.abuchen.portfolio.money.ExchangeRateProviderFactory;
import name.abuchen.portfolio.money.Money;
import name.abuchen.portfolio.money.Values;
import name.abuchen.portfolio.snapshot.ReportingPeriod;
import name.abuchen.portfolio.ui.parts.WelcomePart;
import name.abuchen.portfolio.ui.plugins.theme.PluginTheme;

/**
 * Files to build the input of a plugin from: one that is like the file of a
 * user, and the two extremes, one with as little and one with as much as
 * possible in each entry.
 */
@SuppressWarnings("nls")
/* package */ final class SampleFiles
{
    private static final Instant UPDATED_AT = Instant.parse("2024-01-02T03:04:05Z");

    private SampleFiles()
    {
    }

    /** The sample file of PP. */
    /* package */ static Client kommer() throws IOException
    {
        try (InputStream sample = WelcomePart.class.getResourceAsStream("kommer.xml"))
        {
            return ClientFactory.load(sample);
        }
    }

    /** One entry of each kind, with nothing but a name where that is possible. */
    /* package */ static Client bare()
    {
        Client client = new Client();
        client.addSecurity(new Security("Bare AG", CurrencyUnit.EUR));

        Account account = new Account("Cash");
        client.addAccount(account);

        Portfolio portfolio = new Portfolio("Depot");
        portfolio.setReferenceAccount(account);
        client.addPortfolio(portfolio);

        InvestmentPlan plan = new InvestmentPlan("Plan");
        plan.setAccount(account);
        plan.setType(InvestmentPlan.Type.DEPOSIT);
        plan.setStart(LocalDateTime.of(2024, 1, 1, 0, 0));
        client.addPlan(plan);

        Dashboard.Column column = new Dashboard.Column();
        column.getWidgets().add(new Dashboard.Widget());
        Dashboard dashboard = new Dashboard("board");
        dashboard.setColumns(new ArrayList<>(List.of(column)));
        client.addDashboard(dashboard);

        return client;
    }

    /** Every field that is handed to a plugin has a value somewhere. */
    /* package */ static Client full()
    {
        Client client = new Client();

        // within the reporting period, which ends today
        LocalDateTime start = LocalDate.now().minusMonths(6).atStartOfDay();

        Security security = security(client, start.toLocalDate());
        exchangeRate(client, start.toLocalDate());

        Account euros = account(client, "Cash EUR", CurrencyUnit.EUR);
        Account dollars = account(client, "Cash USD", CurrencyUnit.USD);
        Portfolio depot = portfolio(client, "Depot", euros);
        Portfolio other = portfolio(client, "Other depot", euros);

        AccountTransaction deposit = new AccountTransaction(AccountTransaction.Type.DEPOSIT);
        deposit.setDateTime(start);
        deposit.setMonetaryAmount(euros(5000));
        euros.addTransaction(deposit);

        BuySellEntry purchase = purchase(depot, euros, security, start.plusDays(1));
        dividend(euros, security, start.plusDays(30));

        AccountTransferEntry cash = new AccountTransferEntry(euros, dollars);
        cash.setDate(start.plusDays(40));
        cash.getSourceTransaction().setMonetaryAmount(euros(100));
        cash.getTargetTransaction().setMonetaryAmount(Money.of(CurrencyUnit.USD, Values.Amount.factorize(110)));
        cash.insert();

        PortfolioTransferEntry shares = new PortfolioTransferEntry(depot, other);
        shares.setDate(start.plusDays(50));
        shares.setSecurity(security);
        shares.setShares(Values.Share.factorize(3));
        shares.setCurrencyCode(CurrencyUnit.EUR);
        shares.setAmount(Values.Amount.factorize(150));
        shares.insert();

        Watchlist watchlist = new Watchlist();
        watchlist.setName("Watched");
        watchlist.addSecurity(security);
        client.addWatchlist(watchlist);

        plan(client, security, depot, euros).getTransactions().add(purchase.getPortfolioTransaction());
        taxonomy(client, security, euros);
        dashboard(client);
        client.getSettings().getConfigurationSet("view").add(new ConfigurationSet.Configuration("Standard", "data"));

        return client;
    }

    private static Money euros(double amount)
    {
        return Money.of(CurrencyUnit.EUR, Values.Amount.factorize(amount));
    }

    private static Security security(Client client, LocalDate start)
    {
        Security security = new Security("Full AG", CurrencyUnit.EUR);
        security.setOnlineId("online");
        security.setIsin("DE0000000001");
        security.setWkn("000000");
        security.setTickerSymbol("FULL");
        security.setCalendar("de");
        security.setFeed("feed");
        security.setFeedURL("https://example.com/feed");
        security.setLatestFeed("latest");
        security.setLatestFeedURL("https://example.com/latest");
        security.setNote("note");
        security.addProperty(new SecurityProperty(SecurityProperty.Type.FEED, "name", "value"));
        security.addEvent(new SecurityEvent(start, SecurityEvent.Type.NOTE, "text", "source"));
        security.addEvent(new SecurityEvent.DividendEvent(start.plusDays(28), start.plusDays(30), euros(1), "source"));
        security.setAttributes(attributes(client, Security.class));

        for (int day = 0; day < 100; day += 10)
            security.addPrice(new SecurityPrice(start.plusDays(day), Values.Quote.factorize(50 + day % 30)));
        security.setLatest(new LatestSecurityPrice(LocalDate.now(), Values.Quote.factorize(60),
                        Values.Quote.factorize(61), Values.Quote.factorize(59), 1000));

        security.setUpdatedAt(UPDATED_AT);
        client.addSecurity(security);
        return security;
    }

    private static void exchangeRate(Client client, LocalDate start)
    {
        Security rate = new Security("EUR/USD", CurrencyUnit.EUR);
        rate.setTargetCurrencyCode(CurrencyUnit.USD);
        rate.addPrice(new SecurityPrice(start, Values.Quote.factorize(1.1)));
        client.addSecurity(rate);
    }

    /** One value for the first attribute this kind of object can have. */
    private static Attributes attributes(Client client, Class<? extends Attributable> target)
    {
        AttributeType type = new AttributeType("text-" + target.getSimpleName());
        type.setName("Text");
        type.setColumnLabel("Text");
        type.setSource("source");
        type.setTarget(target);
        type.setType(String.class);
        type.setConverter(AttributeType.StringConverter.class);
        client.getSettings().addAttributeType(type);

        Attributes attributes = new Attributes();
        attributes.put(type, "value");
        return attributes;
    }

    private static Account account(Client client, String name, String currency)
    {
        Account account = new Account(name);
        account.setCurrencyCode(currency);
        account.setNote("note");
        account.setAttributes(attributes(client, Account.class));
        account.setUpdatedAt(UPDATED_AT);
        client.addAccount(account);
        return account;
    }

    private static Portfolio portfolio(Client client, String name, Account reference)
    {
        Portfolio portfolio = new Portfolio(name);
        portfolio.setReferenceAccount(reference);
        portfolio.setNote("note");
        portfolio.setAttributes(attributes(client, Portfolio.class));
        portfolio.setUpdatedAt(UPDATED_AT);
        client.addPortfolio(portfolio);
        return portfolio;
    }

    private static BuySellEntry purchase(Portfolio portfolio, Account account, Security security, LocalDateTime date)
    {
        BuySellEntry purchase = new BuySellEntry(portfolio, account);
        purchase.setType(PortfolioTransaction.Type.BUY);
        purchase.setDate(date);
        purchase.setSecurity(security);
        purchase.setShares(Values.Share.factorize(10));
        purchase.setMonetaryAmount(euros(505));
        purchase.setNote("note");
        purchase.setSource("source");
        purchase.getPortfolioTransaction().addUnit(new Unit(Unit.Type.FEE, euros(5),
                        Money.of(CurrencyUnit.USD, Values.Amount.factorize(10)), new BigDecimal("0.5")));
        purchase.insert();
        purchase.getPortfolioTransaction().setUpdatedAt(UPDATED_AT);
        return purchase;
    }

    private static void dividend(Account account, Security security, LocalDateTime date)
    {
        AccountTransaction dividend = new AccountTransaction(AccountTransaction.Type.DIVIDENDS);
        dividend.setDateTime(date);
        dividend.setExDate(date.minusDays(2));
        dividend.setSecurity(security);
        dividend.setShares(Values.Share.factorize(10));
        dividend.setMonetaryAmount(euros(7.5));
        dividend.addUnit(new Unit(Unit.Type.TAX, euros(2.5)));
        dividend.setNote("note");
        dividend.setSource("source");
        account.addTransaction(dividend);
        dividend.setUpdatedAt(UPDATED_AT);
    }

    private static InvestmentPlan plan(Client client, Security security, Portfolio portfolio, Account account)
    {
        InvestmentPlan plan = new InvestmentPlan("Plan");
        plan.setType(InvestmentPlan.Type.PURCHASE_OR_DELIVERY);
        plan.setNote("note");
        plan.setSecurity(security);
        plan.setPortfolio(portfolio);
        plan.setAccount(account);
        plan.setStart(LocalDateTime.of(2024, 1, 1, 0, 0));
        plan.setAmount(Values.Amount.factorize(100));
        plan.setFees(Values.Amount.factorize(1));
        plan.setAttributes(attributes(client, InvestmentPlan.class));
        client.addPlan(plan);
        return plan;
    }

    private static void taxonomy(Client client, Security security, Account account)
    {
        Classification root = new Classification("root", "Classes");

        Classification branch = new Classification(root, "branch", "Branch", "#112233");
        branch.setKey("key");
        branch.setNote("note");
        branch.addAssignment(new Classification.Assignment(security));
        branch.addAssignment(new Classification.Assignment(account, Classification.ONE_HUNDRED_PERCENT / 2));
        root.addChild(branch);

        Taxonomy taxonomy = new Taxonomy("Taxonomy");
        taxonomy.setSource("source");
        taxonomy.setDimensions(new ArrayList<>(List.of("Level")));
        taxonomy.setRootNode(root);
        client.addTaxonomy(taxonomy);
    }

    private static void dashboard(Client client)
    {
        Dashboard.Widget widget = new Dashboard.Widget();
        widget.setType("TOTAL_SUM");
        widget.setLabel("Total");
        widget.getConfiguration().put("key", "value");

        Dashboard.Column column = new Dashboard.Column();
        column.getWidgets().add(widget);

        Dashboard dashboard = new Dashboard("board");
        dashboard.setName("Board");
        dashboard.getConfiguration().put("key", "value");
        dashboard.setColumns(new ArrayList<>(List.of(column)));
        client.addDashboard(dashboard);
    }

    /** The input with every section, as of a plugin without a state. */
    /* package */ static JsonObject inputOf(Client client)
    {
        return inputOf(client, null, null);
    }

    /**
     * @param sections
     *            the names of the sections; null for all of them
     * @param state
     *            the file with the state of the plugin; null if it has none
     */
    /* package */ static JsonObject inputOf(Client client, Set<String> sections, Path state)
    {
        ReportingPeriod period = new ReportingPeriod.LastX(1, 0);
        PluginInput.Context context = new PluginInput.Context(client, new ExchangeRateProviderFactory(client),
                        "sample.xml", new File("sample.xml"), period, List.of(period),
                        new PluginTheme(false, Map.of(), "Sans", 10), "test", Path.of("test.py"), sections, state);

        return JsonParser.parseString(PluginInput.toJson(context)).getAsJsonObject();
    }
}
