package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.notNullValue;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

import org.junit.Before;
import org.junit.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.json.JTransaction;
import name.abuchen.portfolio.model.Account;
import name.abuchen.portfolio.model.AccountTransaction;
import name.abuchen.portfolio.model.AccountTransferEntry;
import name.abuchen.portfolio.model.BuySellEntry;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.Portfolio;
import name.abuchen.portfolio.model.PortfolioTransaction;
import name.abuchen.portfolio.model.PortfolioTransferEntry;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.model.Transaction.Unit;
import name.abuchen.portfolio.money.CurrencyUnit;
import name.abuchen.portfolio.money.Money;
import name.abuchen.portfolio.money.Values;

@SuppressWarnings("nls")
public class TransactionListTest
{
    private static final LocalDateTime DAY = LocalDateTime.of(2024, 1, 15, 0, 0);

    private Client client;
    private Security security;
    private Account euros;
    private Account dollars;
    private Portfolio depot;
    private Portfolio otherDepot;

    @Before
    public void setup()
    {
        client = new Client();

        security = new Security("Example AG", CurrencyUnit.EUR);
        client.addSecurity(security);

        euros = new Account("Cash EUR");
        euros.setCurrencyCode(CurrencyUnit.EUR);
        client.addAccount(euros);

        dollars = new Account("Cash USD");
        dollars.setCurrencyCode(CurrencyUnit.USD);
        client.addAccount(dollars);

        depot = new Portfolio("Depot");
        depot.setReferenceAccount(euros);
        client.addPortfolio(depot);

        otherDepot = new Portfolio("Other depot");
        otherDepot.setReferenceAccount(euros);
        client.addPortfolio(otherDepot);
    }

    private List<JsonObject> transactions()
    {
        JsonArray array = TransactionList.of(client);

        List<JsonObject> entries = new ArrayList<>();
        for (JsonElement element : array)
            entries.add(element.getAsJsonObject());
        return entries;
    }

    private static String text(JsonObject entry, String key)
    {
        return entry.has(key) ? entry.get(key).getAsString() : null;
    }

    private BuySellEntry purchase(LocalDateTime date)
    {
        BuySellEntry purchase = new BuySellEntry(depot, euros);
        purchase.setType(PortfolioTransaction.Type.BUY);
        purchase.setDate(date);
        purchase.setSecurity(security);
        purchase.setShares(Values.Share.factorize(10));
        purchase.setMonetaryAmount(Money.of(CurrencyUnit.EUR, Values.Amount.factorize(505)));
        purchase.getPortfolioTransaction()
                        .addUnit(new Unit(Unit.Type.FEE, Money.of(CurrencyUnit.EUR, Values.Amount.factorize(5))));
        purchase.insert();
        return purchase;
    }

    @Test
    public void testPurchaseIsOneEntryThatNamesBothAccounts()
    {
        BuySellEntry purchase = purchase(DAY);

        List<JsonObject> transactions = transactions();
        assertThat(transactions.size(), is(1));

        JsonObject entry = transactions.get(0);
        // the record of the securities account stands for the purchase
        assertThat(text(entry, "uuid"), is(purchase.getPortfolioTransaction().getUUID()));
        assertThat(text(entry, "type"), is("PURCHASE"));
        assertThat(text(entry, "dateTime"), is("2024-01-15T00:00:00"));
        assertThat(text(entry, "portfolio"), is(depot.getUUID()));
        assertThat(text(entry, "account"), is(euros.getUUID()));
        assertThat(text(entry, "security"), is(security.getUUID()));
        assertThat(text(entry, "currency"), is("EUR"));
        assertThat(entry.get("amount").toString(), is("505"));
        assertThat(entry.get("shares").toString(), is("10"));
        assertThat(entry.has("targetAccount"), is(false));
        assertThat(entry.has("targetPortfolio"), is(false));

        JsonObject fee = entry.getAsJsonArray("units").get(0).getAsJsonObject();
        assertThat(text(fee, "type"), is("FEE"));
        assertThat(fee.getAsJsonObject("amount").get("amount").toString(), is("5"));
    }

    @Test
    public void testTransferBetweenCurrenciesIsSeenFromTheSendingSide()
    {
        AccountTransferEntry transfer = new AccountTransferEntry(euros, dollars);
        transfer.setDate(DAY);
        transfer.getSourceTransaction().setMonetaryAmount(Money.of(CurrencyUnit.EUR, Values.Amount.factorize(100)));
        transfer.getTargetTransaction().setMonetaryAmount(Money.of(CurrencyUnit.USD, Values.Amount.factorize(108)));
        transfer.insert();

        List<JsonObject> transactions = transactions();
        assertThat(transactions.size(), is(1));

        JsonObject entry = transactions.get(0);
        assertThat(text(entry, "uuid"), is(transfer.getSourceTransaction().getUUID()));
        assertThat(text(entry, "type"), is("CASH_TRANSFER"));
        assertThat(text(entry, "account"), is(euros.getUUID()));
        assertThat(text(entry, "targetAccount"), is(dollars.getUUID()));
        assertThat(entry.get("amount").toString(), is("100"));

        JsonObject received = entry.getAsJsonObject("targetAmount");
        assertThat(received.get("amount").toString(), is("108"));
        assertThat(text(received, "currency"), is("USD"));
    }

    @Test
    public void testTransferOfTheSameAmountHasNoTargetAmount()
    {
        Account savings = new Account("Savings");
        savings.setCurrencyCode(CurrencyUnit.EUR);
        client.addAccount(savings);

        AccountTransferEntry transfer = new AccountTransferEntry(euros, savings);
        transfer.setDate(DAY);
        transfer.setCurrencyCode(CurrencyUnit.EUR);
        transfer.setAmount(Values.Amount.factorize(100));
        transfer.insert();

        JsonObject entry = transactions().get(0);
        assertThat(text(entry, "targetAccount"), is(savings.getUUID()));
        assertThat(entry.has("targetAmount"), is(false));
    }

    @Test
    public void testTransferOfSecuritiesNamesTheReceivingDepot()
    {
        PortfolioTransferEntry transfer = new PortfolioTransferEntry(depot, otherDepot);
        transfer.setDate(DAY);
        transfer.setSecurity(security);
        transfer.setShares(Values.Share.factorize(3));
        transfer.setCurrencyCode(CurrencyUnit.EUR);
        transfer.setAmount(Values.Amount.factorize(150));
        transfer.insert();

        List<JsonObject> transactions = transactions();
        assertThat(transactions.size(), is(1));

        JsonObject entry = transactions.get(0);
        assertThat(text(entry, "type"), is("SECURITY_TRANSFER"));
        assertThat(text(entry, "portfolio"), is(depot.getUUID()));
        assertThat(text(entry, "targetPortfolio"), is(otherDepot.getUUID()));
        assertThat(entry.has("account"), is(false));
    }

    @Test
    public void testDividendHasItsExDateWithoutTime()
    {
        AccountTransaction dividend = new AccountTransaction(AccountTransaction.Type.DIVIDENDS);
        dividend.setDateTime(DAY);
        dividend.setExDate(LocalDateTime.of(2024, 1, 10, 0, 0));
        dividend.setSecurity(security);
        dividend.setMonetaryAmount(Money.of(CurrencyUnit.EUR, Values.Amount.factorize(7.5)));
        dividend.setNote("first dividend");
        euros.addTransaction(dividend);

        JsonObject entry = transactions().get(0);
        assertThat(text(entry, "type"), is("DIVIDEND"));
        assertThat(text(entry, "exDate"), is("2024-01-10"));
        assertThat(text(entry, "account"), is(euros.getUUID()));
        assertThat(text(entry, "note"), is("first dividend"));
        assertThat(entry.has("portfolio"), is(false));
        assertThat(entry.has("shares"), is(false));
    }

    @Test
    public void testEntriesAreOrderedByTimeAndCashComesFirstWithinADay()
    {
        purchase(DAY);
        purchase(DAY.minusDays(7));

        AccountTransaction deposit = new AccountTransaction(AccountTransaction.Type.DEPOSIT);
        deposit.setDateTime(DAY);
        deposit.setMonetaryAmount(Money.of(CurrencyUnit.EUR, Values.Amount.factorize(1000)));
        euros.addTransaction(deposit);

        List<String> order = transactions().stream().map(entry -> text(entry, "dateTime") + " " + text(entry, "type"))
                        .toList();

        assertThat(order, is(List.of("2024-01-08T00:00:00 PURCHASE", "2024-01-15T00:00:00 DEPOSIT",
                        "2024-01-15T00:00:00 PURCHASE")));
    }

    @Test
    public void testEveryTypeHasANameOfTheJsonExport()
    {
        for (AccountTransaction.Type type : AccountTransaction.Type.values())
            assertThat(type.name(), JTransaction.Type.valueOf(TransactionList.type(new AccountTransaction(type))),
                            is(notNullValue()));

        for (PortfolioTransaction.Type type : PortfolioTransaction.Type.values())
        {
            PortfolioTransaction transaction = new PortfolioTransaction();
            transaction.setType(type);

            assertThat(type.name(), JTransaction.Type.valueOf(TransactionList.type(transaction)),
                            is(notNullValue()));
        }
    }
}
