package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;

import java.time.LocalDateTime;

import org.junit.Before;
import org.junit.Test;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.model.Account;
import name.abuchen.portfolio.model.AccountTransaction;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.Portfolio;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.money.CurrencyUnit;
import name.abuchen.portfolio.money.Values;

@SuppressWarnings("nls")
public class FileAtOpeningTest
{
    private Client client;
    private Account account;
    private AccountTransaction deposit;

    @Before
    public void setUp()
    {
        client = new Client();
        client.addSecurity(new Security("Example AG", CurrencyUnit.EUR));
        client.addPortfolio(new Portfolio("Depot"));

        account = new Account("Cash");
        account.setCurrencyCode(CurrencyUnit.EUR);
        client.addAccount(account);

        deposit = new AccountTransaction(LocalDateTime.of(2024, 1, 15, 0, 0), CurrencyUnit.EUR,
                        Values.Amount.factorize(100), null, AccountTransaction.Type.DEPOSIT);
        account.addTransaction(deposit);
    }

    /** As it is in the document: without the fields that are empty. */
    private static String written(JsonElement json)
    {
        return new Gson().toJson(json);
    }

    private JsonObject kept()
    {
        return FileAtOpening.of(client).getAsJsonObject();
    }

    @Test
    public void testThatLaterChangesAreNotInIt()
    {
        String before = written(TransactionList.of(client));
        FileAtOpening.remember(client);

        deposit.setAmount(Values.Amount.factorize(200));
        account.setName("Renamed");
        account.addTransaction(new AccountTransaction(LocalDateTime.of(2024, 2, 1, 0, 0), CurrencyUnit.EUR,
                        Values.Amount.factorize(5), null, AccountTransaction.Type.INTEREST));

        assertThat(written(TransactionList.of(client)), is(not(before)));
        assertThat(kept().get("transactions").toString(), is(before));
        assertThat(kept().get("accounts").toString(),
                        is("[{\"uuid\":\"" + account.getUUID() + "\",\"name\":\"Cash\",\"currency\":\"EUR\"}]"));
        assertThat(kept().getAsJsonArray("securities").size(), is(1));
        assertThat(kept().getAsJsonArray("portfolios").size(), is(1));
    }

    @Test
    public void testThatASecondWindowDoesNotStartOver()
    {
        FileAtOpening.remember(client);
        String first = kept().get("transactions").toString();

        account.deleteTransaction(deposit, client);
        FileAtOpening.remember(client);

        assertThat(kept().get("transactions").toString(), is(first));
    }

    @Test
    public void testThatAnotherFileIsApart()
    {
        FileAtOpening.remember(client);
        Client other = new Client();
        FileAtOpening.remember(other);

        assertThat(FileAtOpening.of(other).getAsJsonObject().getAsJsonArray("transactions").size(), is(0));
        assertThat(kept().getAsJsonArray("transactions").size(), is(1));
    }

    @Test(expected = IllegalStateException.class)
    public void testThatAFileThatWasNotRememberedIsNoFileWithoutChanges()
    {
        FileAtOpening.of(client);
    }
}
