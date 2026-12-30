package name.abuchen.portfolio.ui.plugins.input;

import static name.abuchen.portfolio.ui.plugins.input.JsonValues.amount;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.date;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.decimal;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.money;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.quote;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.ratio;
import static name.abuchen.portfolio.ui.plugins.input.JsonValues.shares;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.math.Risk.Drawdown;
import name.abuchen.portfolio.math.Risk.Volatility;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.CostMethod;
import name.abuchen.portfolio.model.InvestmentVehicle;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.model.SecurityPrice;
import name.abuchen.portfolio.model.TaxesAndFees;
import name.abuchen.portfolio.money.CurrencyConverter;
import name.abuchen.portfolio.money.CurrencyConverterImpl;
import name.abuchen.portfolio.money.CurrencyUnit;
import name.abuchen.portfolio.money.ExchangeRate;
import name.abuchen.portfolio.money.ExchangeRateProviderFactory;
import name.abuchen.portfolio.money.ExchangeRateTimeSeries;
import name.abuchen.portfolio.snapshot.AccountSnapshot;
import name.abuchen.portfolio.snapshot.ClientPerformanceSnapshot;
import name.abuchen.portfolio.snapshot.ClientPerformanceSnapshot.CategoryType;
import name.abuchen.portfolio.snapshot.ClientSnapshot;
import name.abuchen.portfolio.snapshot.PerformanceIndex;
import name.abuchen.portfolio.snapshot.PortfolioSnapshot;
import name.abuchen.portfolio.snapshot.SecurityPosition;
import name.abuchen.portfolio.snapshot.security.LazySecurityPerformanceRecord;
import name.abuchen.portfolio.snapshot.security.LazySecurityPerformanceSnapshot;
import name.abuchen.portfolio.util.Interval;

/**
 * JSON for values PP calculates from the file: the statement of assets, the
 * performance over the selected reporting period and the exchange rates used.
 * All amounts are in the base currency of the file unless stated otherwise.
 */
@SuppressWarnings("nls")
/* package */ final class CalculatedSections
{
    private CalculatedSections()
    {
    }

    /* package */ static JsonObject statementOfAssets(Client client, ExchangeRateProviderFactory factory,
                    LocalDate date)
    {
        CurrencyConverter converter = new CurrencyConverterImpl(factory, client.getBaseCurrency());
        ClientSnapshot snapshot = ClientSnapshot.create(client, converter, date);

        JsonObject json = new JsonObject();
        json.addProperty("date", date(snapshot.getTime()));
        json.addProperty("currency", client.getBaseCurrency());
        json.add("totalAssets", amount(snapshot.getMonetaryAssets().getAmount()));

        // every holding once, securities summed over all portfolios
        JsonArray positions = new JsonArray();
        snapshot.getAssetPositions().forEach(position -> {
            InvestmentVehicle vehicle = position.getInvestmentVehicle();
            Security security = position.getSecurity();

            JsonObject p = new JsonObject();
            p.addProperty("type", security != null ? "security" : "account");
            p.addProperty("uuid", vehicle.getUUID());
            p.addProperty("name", vehicle.getName());

            if (security != null)
                addHolding(p, position.getPosition());

            p.add("value", amount(position.getValuation().getAmount()));
            // before conversion into the base currency
            p.add("localValue", money(position.getPosition().calculateValue()));
            p.add("share", ratio(position.getShare()));
            positions.add(p);
        });
        json.add("positions", positions);

        JsonArray accounts = new JsonArray();
        for (AccountSnapshot account : snapshot.getAccounts())
        {
            JsonObject a = new JsonObject();
            a.addProperty("uuid", account.getAccount().getUUID());
            a.addProperty("name", account.getAccount().getName());
            a.add("value", amount(account.getFunds().getAmount()));
            a.add("localValue", money(account.getUnconvertedFunds()));
            accounts.add(a);
        }
        json.add("accounts", accounts);

        JsonArray portfolios = new JsonArray();
        for (PortfolioSnapshot portfolio : snapshot.getPortfolios())
        {
            JsonObject p = new JsonObject();
            p.addProperty("uuid", portfolio.getPortfolio().getUUID());
            p.addProperty("name", portfolio.getPortfolio().getName());
            p.add("value", amount(portfolio.getValue().getAmount()));

            JsonArray holdings = new JsonArray();
            for (SecurityPosition position : portfolio.getPositions())
            {
                JsonObject h = new JsonObject();
                h.addProperty("security", position.getSecurity().getUUID());
                h.addProperty("name", position.getSecurity().getName());
                addHolding(h, position);
                h.add("localValue", money(position.calculateValue()));
                holdings.add(h);
            }
            p.add("positions", holdings);

            portfolios.add(p);
        }
        json.add("portfolios", portfolios);

        return json;
    }

    private static void addHolding(JsonObject json, SecurityPosition position)
    {
        json.add("shares", shares(position.getShares()));

        // the date can be older than the snapshot if quotes are stale
        SecurityPrice price = position.getPrice();
        if (price != null)
        {
            JsonObject p = new JsonObject();
            p.add("value", quote(price.getValue()));
            p.addProperty("currency", position.getSecurity().getCurrencyCode());
            p.addProperty("date", date(price.getDate()));
            json.add("price", p);
        }
    }

    /* package */ static JsonObject performance(Client client, ExchangeRateProviderFactory factory,
                    Interval interval)
    {
        CurrencyConverter converter = new CurrencyConverterImpl(factory, client.getBaseCurrency());

        List<Exception> warnings = new ArrayList<>();
        PerformanceIndex index = PerformanceIndex.forClient(client, converter, interval, warnings);
        ClientPerformanceSnapshot snapshot = new ClientPerformanceSnapshot(client, converter, interval, true);

        JsonObject json = new JsonObject();
        json.addProperty("start", date(interval.getStart()));
        json.addProperty("end", date(interval.getEnd()));
        json.addProperty("currency", client.getBaseCurrency());
        json.addProperty("costMethod", CostMethod.FIFO.name());

        json.add("ttwror", ratio(index.getFinalAccumulatedPercentage()));
        json.add("ttwrorAnnualized", ratio(index.getFinalAccumulatedAnnualizedPercentage()));
        json.add("irr", ratio(snapshot.getPerformanceIRR()));
        addRisk(json, index.getVolatility(), index.getDrawdown());

        // openingValue + capitalGains + realizedCapitalGains + earnings - fees
        // - taxes + currencyGains + transfers = closingValue
        JsonObject breakdown = new JsonObject();
        breakdown.add("openingValue", amount(snapshot.getValue(CategoryType.INITIAL_VALUE).getAmount()));
        breakdown.add("capitalGains", amount(snapshot.getValue(CategoryType.CAPITAL_GAINS).getAmount()));
        breakdown.add("realizedCapitalGains",
                        amount(snapshot.getValue(CategoryType.REALIZED_CAPITAL_GAINS).getAmount()));
        breakdown.add("earnings", amount(snapshot.getValue(CategoryType.EARNINGS).getAmount()));
        breakdown.add("fees", amount(snapshot.getValue(CategoryType.FEES).getAmount()));
        breakdown.add("taxes", amount(snapshot.getValue(CategoryType.TAXES).getAmount()));
        breakdown.add("currencyGains", amount(snapshot.getValue(CategoryType.CURRENCY_GAINS).getAmount()));
        breakdown.add("transfers", amount(snapshot.getValue(CategoryType.TRANSFERS).getAmount()));
        breakdown.add("closingValue", amount(snapshot.getValue(CategoryType.FINAL_VALUE).getAmount()));
        breakdown.add("absoluteDelta", amount(snapshot.getAbsoluteDelta().getAmount()));
        json.add("breakdown", breakdown);

        json.add("series", series(index));
        json.add("securities", securities(client, converter, interval));

        JsonArray messages = new JsonArray();
        warnings.forEach(w -> messages.add(String.valueOf(w.getMessage())));
        json.add("warnings", messages);

        return json;
    }

    /** one value per day of the period; all arrays have the same length */
    private static JsonObject series(PerformanceIndex index)
    {
        JsonArray dates = new JsonArray();
        for (LocalDate d : index.getDates())
            dates.add(date(d));

        JsonArray totals = new JsonArray();
        for (long total : index.getTotals())
            totals.add(amount(total));

        JsonArray transferals = new JsonArray();
        for (long transferal : index.getTransferals())
            transferals.add(amount(transferal));

        JsonArray accumulated = new JsonArray();
        for (double value : index.getAccumulatedPercentage())
            accumulated.add(ratio(value));

        JsonArray delta = new JsonArray();
        for (double value : index.getDeltaPercentage())
            delta.add(ratio(value));

        JsonObject json = new JsonObject();
        json.add("dates", dates);
        json.add("totals", totals);
        json.add("transferals", transferals);
        json.add("accumulatedReturn", accumulated);
        json.add("dailyReturn", delta);
        return json;
    }

    private static JsonArray securities(Client client, CurrencyConverter converter, Interval interval)
    {
        JsonArray array = new JsonArray();

        for (LazySecurityPerformanceRecord rec : LazySecurityPerformanceSnapshot.create(client, converter, interval)
                        .getRecords())
        {
            JsonObject json = new JsonObject();
            json.addProperty("security", rec.getSecurity().getUUID());
            json.addProperty("name", rec.getSecurity().getName());

            try
            {
                json.add("shares", shares(rec.getSharesHeld()));
                json.add("openingValue", amount(rec.getOpeningValue().getAmount()));
                json.add("marketValue", amount(rec.getMarketValue().getAmount()));
                json.add("cost", amount(rec.getCost(CostMethod.FIFO, TaxesAndFees.INCLUDED).getAmount()));
                json.add("delta", amount(rec.getDelta().getAmount()));
                json.add("deltaPercent", ratio(rec.getDeltaPercent()));

                var realized = rec.getRealizedCapitalGains(CostMethod.FIFO, TaxesAndFees.INCLUDED);
                var unrealized = rec.getUnrealizedCapitalGains(CostMethod.FIFO, TaxesAndFees.INCLUDED);
                json.add("realizedCapitalGains", amount(realized.getCapitalGains().getAmount()));
                json.add("unrealizedCapitalGains", amount(unrealized.getCapitalGains().getAmount()));

                json.add("dividends", amount(rec.getSumOfDividends().getAmount()));
                json.addProperty("dividendCount", rec.getDividendEventCount());
                json.addProperty("lastDividend", date(rec.getLastDividendPayment()));
                json.add("fees", amount(rec.getFees().getAmount()));
                json.add("taxes", amount(rec.getTaxes().getAmount()));

                json.add("irr", ratio(rec.getIrr()));
                json.add("ttwror", ratio(rec.getTrueTimeWeightedRateOfReturn()));
                json.add("ttwrorAnnualized", ratio(rec.getTrueTimeWeightedRateOfReturnAnnualized()));
                addRisk(json, rec.getVolatility(), rec.getDrawdown());
            }
            catch (RuntimeException e)
            {
                // one security that cannot be calculated must not drop the rest
                json.addProperty("error", String.valueOf(e));
            }

            array.add(json);
        }

        return array;
    }

    private static void addRisk(JsonObject json, Volatility volatility, Drawdown drawdown)
    {
        if (volatility != null)
        {
            json.add("volatility", ratio(volatility.getStandardDeviation()));
            json.add("semiVolatility", ratio(volatility.getSemiDeviation()));
        }

        if (drawdown != null)
        {
            json.add("maxDrawdown", ratio(drawdown.getMaxDrawdown()));
            if (drawdown.getMaxDrawdownDuration() != null)
                json.addProperty("maxDrawdownDurationDays", drawdown.getMaxDrawdownDuration().getDays());
        }
    }

    /**
     * Rate series from the base currency of the file to every other currency
     * used in it that has a rate; 1 base = value term.
     */
    /* package */ static JsonArray exchangeRates(Client client, ExchangeRateProviderFactory factory)
    {
        JsonArray array = new JsonArray();
        String base = client.getBaseCurrency();

        for (CurrencyUnit unit : client.getUsedCurrencies())
        {
            String term = unit.getCurrencyCode();
            if (term.equals(base))
                continue;

            // without a rate PP converts at 1:1, which is no rate to hand over
            if (!factory.hasTimeSeries(base, term))
                continue;

            ExchangeRateTimeSeries series = factory.getTimeSeries(base, term);

            JsonObject json = new JsonObject();
            json.addProperty("base", base);
            json.addProperty("term", term);

            JsonArray rates = new JsonArray();
            for (ExchangeRate rate : series.getRates())
            {
                BigDecimal value = rate.getValue();

                JsonArray pair = new JsonArray();
                pair.add(date(rate.getTime()));
                pair.add(decimal(value));
                rates.add(pair);
            }
            json.add("rates", rates);

            array.add(json);
        }

        return array;
    }
}
