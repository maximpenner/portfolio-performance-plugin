package name.abuchen.portfolio.ui.plugins.registry;

import java.text.MessageFormat;

/** Something in the files about the plugins that cannot be used, with the reason. */
/* package */ final class InvalidEntry extends Exception
{
    private static final long serialVersionUID = 1L;

    /* package */ InvalidEntry(String pattern, Object... arguments)
    {
        super(MessageFormat.format(pattern, arguments));
    }
}
