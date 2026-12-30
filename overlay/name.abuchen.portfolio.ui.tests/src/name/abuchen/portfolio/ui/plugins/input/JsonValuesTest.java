package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;

import org.junit.Test;

import com.google.gson.JsonNull;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.money.Money;
import name.abuchen.portfolio.money.Values;

@SuppressWarnings("nls")
public class JsonValuesTest
{
    @Test
    public void testNumbersAreWrittenInTheirNaturalUnit()
    {
        // 12.34 EUR is stored as 1234
        assertThat(JsonValues.amount(1234).toString(), is("12.34"));
        assertThat(JsonValues.amount(-5).toString(), is("-0.05"));
        assertThat(JsonValues.shares(Values.Share.factorize(1.5)).toString(), is("1.5"));
        assertThat(JsonValues.quote(Values.Quote.factorize(99.1234)).toString(), is("99.1234"));
    }

    @Test
    public void testNumbersHaveNoTrailingZerosAndNoExponent()
    {
        assertThat(JsonValues.amount(100000).toString(), is("1000"));
        assertThat(JsonValues.amount(0).toString(), is("0"));
        assertThat(JsonValues.decimal(new BigDecimal("1E+3")).toString(), is("1000"));
        assertThat(JsonValues.decimal(new BigDecimal("0.000000012300")).toString(), is("0.0000000123"));
    }

    @Test
    public void testRatesAreRoundedAndUndefinedRatesAreLeftOut()
    {
        assertThat(JsonValues.ratio(0.071234567891).toString(), is("0.07123457"));
        assertThat(JsonValues.ratio(Double.NaN), is(JsonNull.INSTANCE));
        assertThat(JsonValues.ratio(Double.POSITIVE_INFINITY), is(JsonNull.INSTANCE));
        assertThat(JsonValues.ratio(null), is(JsonNull.INSTANCE));
    }

    @Test
    public void testMoneyIsAmountAndCurrency()
    {
        JsonObject money = JsonValues.money(Money.of("USD", 1050)).getAsJsonObject();

        assertThat(money.get("amount").toString(), is("10.5"));
        assertThat(money.get("currency").getAsString(), is("USD"));
        assertThat(JsonValues.money(null), is(JsonNull.INSTANCE));
    }

    @Test
    public void testDatesAreWrittenInIsoFormat()
    {
        assertThat(JsonValues.date(LocalDate.of(2024, 3, 9)), is("2024-03-09"));
        // seconds are written also if they are zero
        assertThat(JsonValues.dateTime(LocalDateTime.of(2024, 3, 9, 14, 5)), is("2024-03-09T14:05:00"));
        assertThat(JsonValues.dateTime(LocalDate.of(2024, 3, 9).atStartOfDay()), is("2024-03-09T00:00:00"));
    }
}
