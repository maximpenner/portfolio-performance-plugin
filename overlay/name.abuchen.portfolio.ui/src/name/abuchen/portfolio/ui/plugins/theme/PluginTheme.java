package name.abuchen.portfolio.ui.plugins.theme;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

import org.eclipse.swt.graphics.FontData;
import org.eclipse.swt.widgets.Control;

import name.abuchen.portfolio.ui.util.Colors;
import name.abuchen.portfolio.ui.util.ValueColorScheme;

/**
 * The look of Portfolio Performance as a plugin page needs it: the colors of
 * the active theme and the font of the user interface.
 * <p>
 * The values reach a plugin in two ways. They are part of the input document,
 * and they are added to every page as CSS custom properties ("--pp-..."), so
 * that a page has the background, text color and font of the application even
 * if its script does nothing about it.
 *
 * @param dark
 *            whether the dark theme is active
 * @param colors
 *            color name (camel case) to "#rrggbb"
 * @param fontFamily
 *            name of the user interface font
 * @param fontSize
 *            size of the user interface font in points
 */
@SuppressWarnings("nls")
public record PluginTheme(boolean dark, Map<String, String> colors, String fontFamily, int fontSize)
{
    private static final String STYLE_ID = "pp-theme";

    /**
     * Reads the active theme. Must be called on the UI thread.
     *
     * @param control
     *            a control of the view, for its font
     */
    public static PluginTheme capture(Control control, boolean dark)
    {
        Colors.Theme theme = Colors.theme();
        ValueColorScheme scheme = ValueColorScheme.current();

        Map<String, String> colors = new LinkedHashMap<>();
        colors.put("background", Colors.toHex(theme.defaultBackground()));
        colors.put("foreground", Colors.toHex(theme.defaultForeground()));
        colors.put("grayForeground", Colors.toHex(theme.grayForeground()));
        colors.put("hyperlink", Colors.toHex(theme.hyperlink()));
        colors.put("chipBackground", Colors.toHex(theme.chipBackground()));
        colors.put("warningForeground", Colors.toHex(theme.warningForeground()));
        colors.put("warningBackground", Colors.toHex(theme.warningBackground()));
        colors.put("redForeground", Colors.toHex(theme.redForeground()));
        colors.put("redBackground", Colors.toHex(theme.redBackground()));
        colors.put("greenForeground", Colors.toHex(theme.greenForeground()));
        colors.put("greenBackground", Colors.toHex(theme.greenBackground()));

        if (scheme != null)
        {
            // the colors the user picked for gains and losses
            colors.put("positiveForeground", Colors.toHex(scheme.positiveForeground()));
            colors.put("negativeForeground", Colors.toHex(scheme.negativeForeground()));
        }

        FontData font = control.getFont().getFontData()[0];

        return new PluginTheme(dark, Collections.unmodifiableMap(colors), font.getName(), font.getHeight());
    }

    /** "light" or "dark" */
    public String name()
    {
        return dark ? "dark" : "light";
    }

    /**
     * @return a style element that gives the theme to a page. It belongs in
     *         front of everything else: what the page defines itself comes
     *         later and therefore wins
     */
    public String asStyle()
    {
        StringBuilder css = new StringBuilder();
        css.append("<style id=\"").append(STYLE_ID).append("\">:root{color-scheme:").append(name()).append(';');

        colors.forEach((name, value) -> css.append("--pp-").append(toKebabCase(name)).append(':').append(value)
                        .append(';'));

        css.append("--pp-font-family:\"").append(fontFamily.replaceAll("[\"\\\\<>\\r\\n]", ""))
                        .append("\",sans-serif;");
        css.append("--pp-font-size:").append(fontSize).append("pt;}");

        css.append("html{background:var(--pp-background);color:var(--pp-foreground);")
                        .append("font-family:var(--pp-font-family);font-size:var(--pp-font-size);}");
        css.append("</style>");

        return css.toString();
    }

    private static String toKebabCase(String camelCase)
    {
        // not the language of the user: Turkish lower-cases "I" to a letter
        // without a dot
        return camelCase.replaceAll("([A-Z])", "-$1").toLowerCase(Locale.ROOT);
    }
}
