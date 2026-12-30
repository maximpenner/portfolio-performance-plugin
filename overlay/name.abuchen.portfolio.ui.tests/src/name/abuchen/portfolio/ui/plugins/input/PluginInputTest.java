package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;

import java.io.IOException;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.Set;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import com.google.gson.JsonObject;

import name.abuchen.portfolio.model.Account;
import name.abuchen.portfolio.model.Client;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.model.SecurityPrice;
import name.abuchen.portfolio.money.Values;
import name.abuchen.portfolio.ui.plugins.state.PluginState;

@SuppressWarnings("nls")
public class PluginInputTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private static JsonObject input(Set<String> sections, Path state)
    {
        Client client = new Client();
        FileAtOpening.remember(client);
        return SampleFiles.inputOf(client, sections, state);
    }

    @Test
    public void testStateOfAStatefulPluginIsPartOfTheInput() throws IOException
    {
        Path state = PluginState.fileOf(folder.getRoot().toPath(), "test");

        // nothing kept yet
        assertThat(input(Set.of(), state).has("pluginState"), is(false));

        PluginState.write(state, "null", "{\"limit\":1000}");
        assertThat(input(Set.of(), state).get("pluginState").toString(), is("{\"limit\":1000}"));

        // a stateless plugin
        assertThat(input(Set.of(), null).has("pluginState"), is(false));
    }

    @Test
    public void testOnlyTheRequiredDataIsPartOfTheInput()
    {
        JsonObject input = input(Set.of("accounts"), null);

        assertThat(input.has("accounts"), is(true));
        assertThat(input.has("transactions"), is(false));
        assertThat(input.has("gui"), is(true));

        for (String section : PluginInput.SECTIONS)
            assertThat(section, input(null, null).has(section), is(true));
    }

    /** PP itself converts such a currency at 1:1. */
    @Test
    public void testACurrencyWithoutAnExchangeRateHasNone()
    {
        Client client = new Client();
        client.setBaseCurrency("EUR");
        Account account = new Account("Dong");
        // no provider of PP has a rate for it
        account.setCurrencyCode("VND");
        client.addAccount(account);

        assertThat(exchangeRatesOf(client), is("[]"));

        Security rate = new Security("EUR/VND", "EUR");
        rate.setTargetCurrencyCode("VND");
        rate.addPrice(new SecurityPrice(LocalDate.of(2024, 1, 2), Values.Quote.factorize(27000)));
        client.addSecurity(rate);

        assertThat(exchangeRatesOf(client),
                        is("[{\"base\":\"EUR\",\"term\":\"VND\",\"rates\":[[\"2024-01-02\",27000]]}]"));
    }

    private static String exchangeRatesOf(Client client)
    {
        return SampleFiles.inputOf(client, Set.of("exchangeRates"), null).get("exchangeRates").toString();
    }
}
