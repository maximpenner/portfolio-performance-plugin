package name.abuchen.portfolio.ui.plugins.input;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.money.Money;
import name.abuchen.portfolio.money.Values;

/**
 * Helpers shared by the JSON builders: numbers are written as plain decimals
 * in their natural unit (12.34 EUR, not 1234), dates in ISO format.
 */
@SuppressWarnings("nls")
/* package */ final class JsonValues
{
    private static final DateTimeFormatter DATE_TIME = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss");

    /** IRR and TTWROR are not meaningful beyond a few decimals */
    private static final int RATE_SCALE = 8;

    private JsonValues()
    {
    }

    /* package */ static JsonElement decimal(long value, int precision)
    {
        return decimal(BigDecimal.valueOf(value, precision));
    }

    /* package */ static JsonElement decimal(BigDecimal value)
    {
        if (value == null)
            return JsonNull.INSTANCE;

        // BigDecimal#toString switches to scientific notation (1E+3); build
        // the token from the plain form instead
        String plain = value.signum() == 0 ? "0" : value.stripTrailingZeros().toPlainString();
        return JsonParser.parseString(plain);
    }

    /* package */ static JsonElement amount(long value)
    {
        return decimal(value, Values.Money.precision());
    }

    /* package */ static JsonElement shares(long value)
    {
        return decimal(value, Values.Share.precision());
    }

    /* package */ static JsonElement quote(long value)
    {
        return decimal(value, Values.Quote.precision());
    }

    /** a rate such as 0.0712 for 7.12 %; null if the model cannot define it */
    /* package */ static JsonElement ratio(Double value)
    {
        if (value == null || !Double.isFinite(value))
            return JsonNull.INSTANCE;

        return decimal(BigDecimal.valueOf(value).setScale(RATE_SCALE, RoundingMode.HALF_UP));
    }

    /* package */ static JsonElement money(Money money)
    {
        if (money == null)
            return JsonNull.INSTANCE;

        JsonObject json = new JsonObject();
        json.add("amount", amount(money.getAmount()));
        json.addProperty("currency", money.getCurrencyCode());
        return json;
    }

    /* package */ static String date(LocalDate date)
    {
        return date != null ? date.toString() : null;
    }

    /* package */ static String dateTime(LocalDateTime dateTime)
    {
        return dateTime != null ? DATE_TIME.format(dateTime) : null;
    }

    /* package */ static String instant(Instant instant)
    {
        return instant != null ? instant.toString() : null;
    }
}
