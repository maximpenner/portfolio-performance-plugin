package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class HiddenPluginsTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    private Path folder;

    @Before
    public void setUp()
    {
        // does not exist until something is kept
        folder = temporary.getRoot().toPath().resolve("local");
    }

    @Test
    public void testNothingIsHiddenAtFirst() throws InvalidEntry
    {
        assertThat(HiddenPlugins.read(folder), is(Set.of()));
        assertThat(Files.exists(folder), is(false));
    }

    @Test
    public void testChoiceIsReadAgain() throws IOException, InvalidEntry
    {
        HiddenPlugins.write(folder, "tranches", true);
        HiddenPlugins.write(folder, "box_spread", true);
        assertThat(HiddenPlugins.read(folder), is(Set.of("box_spread", "tranches")));

        // for people as well: one name per line, in the order of the alphabet
        assertThat(Files.readString(folder.resolve("sidebar.json")), is("""
                        {
                          "hidden": [
                            "box_spread",
                            "tranches"
                          ]
                        }
                        """));

        HiddenPlugins.write(folder, "tranches", false);
        HiddenPlugins.write(folder, "never hidden", false);
        assertThat(HiddenPlugins.read(folder), is(Set.of("box_spread")));

        // no draft is left behind
        assertThat(folder.toFile().list(), is(new String[] { "sidebar.json" }));
    }
}
