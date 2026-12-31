package name.abuchen.portfolio.ui.plugins.view;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;

import java.io.IOException;
import java.nio.file.Path;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.state.PluginState;

@SuppressWarnings("nls")
public class PluginViewTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    @Test
    public void testQuestionNamesTheFileThatIsDeleted() throws IOException
    {
        Path file = PluginState.fileOf(folder.getRoot().toPath(), "example");
        PluginState.write(file, "null", "{}");

        String question = PluginView.resetQuestion("My Example", file);

        assertThat(question, containsString("\"My Example\""));
        assertThat(question, containsString("This file will be deleted:\n" + file.toAbsolutePath() + "\n"));
    }

    @Test
    public void testQuestionSaysThatThereIsNothingToDelete()
    {
        Path file = PluginState.fileOf(folder.getRoot().toPath(), "example");

        String question = PluginView.resetQuestion("My Example", file);

        assertThat(question, containsString("nothing is deleted"));
        assertThat(question, not(containsString("This file will be deleted")));
        assertThat(question, containsString(file.toAbsolutePath().toString()));
    }

    @Test
    public void testPluginAndFileAreNamedAboveTheState()
    {
        Path file = PluginState.fileOf(folder.getRoot().toPath(), "example");

        String source = PluginView.aboutState(PluginMessages.ShowStateSource, "My Example", file);

        assertThat(source, containsString("\"My Example\""));
        assertThat(source, containsString(":\n" + file.toAbsolutePath()));
    }

    @Test
    public void testAmpersandIsShownAsItIs()
    {
        Path file = PluginState.fileOf(folder.getRoot().toPath().resolve("R&D"), "example");

        // the dialog shows two as one, and one as the mark of a shortcut
        assertThat(PluginView.resetQuestion("Profit & Loss", file), containsString("\"Profit && Loss\""));
        assertThat(PluginView.resetQuestion("Profit & Loss", file), containsString("R&&D"));
    }
}
