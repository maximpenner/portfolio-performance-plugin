package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

import org.junit.Test;

import com.google.gson.JsonObject;

@SuppressWarnings("nls")
public class LocaleFormatTest
{
    @Test
    public void testDatePatternKeepsOrderAndSeparatorsOfTheLanguage()
    {
        assertThat(LocaleFormat.datePattern(Locale.GERMANY), is("dd.MM.yyyy"));
        assertThat(LocaleFormat.datePattern(Locale.US), is("MM/dd/yyyy"));
        assertThat(LocaleFormat.datePattern(Locale.UK), is("dd/MM/yyyy"));
    }

    @Test
    public void testDatePatternIsNumericForEveryLanguage()
    {
        LocalDate date = LocalDate.of(2024, 3, 9);

        for (Locale locale : Locale.getAvailableLocales())
        {
            String pattern = LocaleFormat.datePattern(locale);

            // day, month and year once each, all digits, nothing a script
            // would have to translate
            String text = DateTimeFormatter.ofPattern(pattern, Locale.ROOT).format(date);
            String digits = text.replaceAll("[^0-9]", "");

            assertThat(locale + " " + pattern, digits.length(), is(8));
            assertThat(locale + " " + pattern, pattern.replaceAll("dd|MM|yyyy", "").matches("[^A-Za-z']*"),
                            is(true));
        }
    }

    @Test
    public void testSeparatorsOfNumbers()
    {
        JsonObject german = LocaleFormat.of(Locale.GERMANY);
        assertThat(german.get("decimalSeparator").getAsString(), is(","));
        assertThat(german.get("groupingSeparator").getAsString(), is("."));
        assertThat(german.get("datePattern").getAsString(), is("dd.MM.yyyy"));

        JsonObject american = LocaleFormat.of(Locale.US);
        assertThat(american.get("decimalSeparator").getAsString(), is("."));
        assertThat(american.get("groupingSeparator").getAsString(), is(","));
    }
}
