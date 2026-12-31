package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.Assert.assertThrows;

import org.junit.Test;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.input.PluginInput;

@SuppressWarnings("nls")
public class VersionNumberTest
{
    private static void fit(String version, String needed) throws InvalidEntry
    {
        VersionNumber.of(version).mustFit(VersionNumber.of(needed), PluginMessages.ListInputTooNew,
                        PluginMessages.ListInputTooOld);
    }

    private static String reason(String version, String needed)
    {
        return assertThrows(needed, InvalidEntry.class, () -> fit(version, needed)).getMessage();
    }

    @Test
    public void testTheInputHasAVersion()
    {
        assertThat(VersionNumber.ofInput().toString(), is(PluginInput.API_VERSION));
        assertThat(VersionNumber.of("3"), is(nullValue()));
    }

    @Test
    public void testWhatWasAddedOrCorrectedLaterDoesNotDisturb() throws InvalidEntry
    {
        for (String needed : new String[] { "1.0.0", "1.2.0", "1.9.9", "1.10.0", "1.10.1" })
            fit("1.10.1", needed);

        fit("0.3.0", "0.1.0");
    }

    @Test
    public void testPluginThatNeedsALaterVersionDoesNotFit()
    {
        for (String needed : new String[] { "1.10.2", "1.11.0", "2.0.0" })
            assertThat(reason("1.10.1", needed),
                            is("it needs version " + needed + " of the input, but this build of Portfolio Performance "
                                            + "passes version 1.10.1 to plugins. Run apply.sh and build Portfolio "
                                            + "Performance again."));
    }

    @Test
    public void testPluginForAnEarlierFirstNumberDoesNotFit()
    {
        for (String needed : new String[] { "0.9.0", "1.99.0" })
            assertThat(reason("2.0.0", needed),
                            is("it was written for version " + needed + " of the input and does not work with version "
                                            + "2.0.0, which this build of Portfolio Performance passes to plugins. "
                                            + "The plugin must be adapted."));
    }
}
