package name.abuchen.portfolio.ui.plugins.input;

import java.text.DecimalFormatSymbols;
import java.time.chrono.IsoChronology;
import java.time.format.DateTimeFormatterBuilder;
import java.time.format.FormatStyle;
import java.util.Locale;

import com.google.gson.JsonObject;

/**
 * How the language of the application writes numbers and dates. A script
 * cannot look that up itself: it does not have the tables of Java, and its
 * own language may know other ones.
 */
@SuppressWarnings("nls")
/* package */ final class LocaleFormat
{
    /** understood everywhere; used where a language has no numeric pattern */
    /* package */ static final String ISO_DATE = "yyyy-MM-dd";

    private LocaleFormat()
    {
    }

    /* package */ static JsonObject of(Locale locale)
    {
        DecimalFormatSymbols symbols = DecimalFormatSymbols.getInstance(locale);

        JsonObject json = new JsonObject();
        json.addProperty("decimalSeparator", String.valueOf(symbols.getDecimalSeparator()));
        json.addProperty("groupingSeparator", String.valueOf(symbols.getGroupingSeparator()));
        json.addProperty("datePattern", datePattern(locale));
        return json;
    }

    /**
     * The short date of the language with all digits written out: day as
     * "dd", month as "MM" and year as "yyyy", in the order and with the
     * separators of the language. A script needs no names of months for it.
     */
    /* package */ static String datePattern(Locale locale)
    {
        String pattern = DateTimeFormatterBuilder.getLocalizedDateTimePattern(FormatStyle.SHORT, null,
                        IsoChronology.INSTANCE, locale);

        StringBuilder numeric = new StringBuilder();
        int index = 0;

        while (index < pattern.length())
        {
            char letter = pattern.charAt(index);

            int end = index;
            while (end < pattern.length() && pattern.charAt(end) == letter)
                end++;

            switch (letter)
            {
                case 'd' -> numeric.append("dd");
                case 'M', 'L' -> numeric.append("MM");
                case 'y', 'u' -> numeric.append("yyyy");
                default -> {
                    // an era, a name or quoted text: not a numeric date
                    if (isPatternLetter(letter) || letter == '\'')
                        return ISO_DATE;

                    numeric.append(pattern, index, end);
                }
            }

            index = end;
        }

        String result = numeric.toString();
        return hasOnce(result, "dd") && hasOnce(result, "MM") && hasOnce(result, "yyyy") ? result : ISO_DATE;
    }

    private static boolean isPatternLetter(char letter)
    {
        return letter >= 'A' && letter <= 'Z' || letter >= 'a' && letter <= 'z';
    }

    private static boolean hasOnce(String text, String part)
    {
        int first = text.indexOf(part);
        return first >= 0 && text.indexOf(part, first + part.length()) < 0;
    }
}
