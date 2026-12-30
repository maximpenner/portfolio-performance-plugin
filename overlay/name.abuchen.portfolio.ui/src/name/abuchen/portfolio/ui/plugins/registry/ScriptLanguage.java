package name.abuchen.portfolio.ui.plugins.registry;

import java.nio.file.Path;
import java.util.Locale;

/**
 * The languages a plugin can be written in. Portfolio Performance brings what
 * runs them; it never starts a program of the computer for a plugin.
 */
@SuppressWarnings("nls")
public enum ScriptLanguage
{
    /** runs apart from the page and returns it, see the package "runner" */
    PYTHON("Python", ".py"),
    /** runs inside the page */
    JAVASCRIPT("JavaScript", ".js");

    private final String label;
    private final String ending;

    private ScriptLanguage(String label, String ending)
    {
        this.label = label;
        this.ending = ending;
    }

    /** @return the language of a script, as its file ending says; null if it is none of these */
    public static ScriptLanguage of(Path script)
    {
        String name = script.getFileName().toString().toLowerCase(Locale.ROOT);

        for (ScriptLanguage language : values())
        {
            if (name.endsWith(language.ending))
                return language;
        }

        return null;
    }

    @Override
    public String toString()
    {
        return label;
    }
}
