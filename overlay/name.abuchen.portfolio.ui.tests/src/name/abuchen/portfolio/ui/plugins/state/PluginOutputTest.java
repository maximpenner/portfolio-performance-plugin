package name.abuchen.portfolio.ui.plugins.state;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsInAnyOrder;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.junit.Assert.assertThrows;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import java.util.stream.Stream;

import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class PluginOutputTest
{
    @Rule
    public TemporaryFolder temporary = new TemporaryFolder();

    private Path folder;

    @Before
    public void setUp()
    {
        folder = PluginOutput.folderOf(temporary.getRoot().toPath().resolve("local"), "example");
    }

    private static byte[] bytes(String text)
    {
        return text.getBytes(StandardCharsets.UTF_8);
    }

    /** @return every file below the folder of the test */
    private List<String> all() throws IOException
    {
        Path root = temporary.getRoot().toPath();
        try (Stream<Path> files = Files.walk(root))
        {
            return files.filter(Files::isRegularFile)
                            .map(file -> root.relativize(file).toString().replace('\\', '/')).toList();
        }
    }

    @Test
    public void testFilesAreSavedAndReplaced() throws IOException
    {
        PluginOutput.save(folder, Map.of("input.json", bytes("{}"), "Table 1.csv", bytes("a;b")));
        PluginOutput.save(folder, Map.of("input.json", bytes("[1]")));

        assertThat(all(), containsInAnyOrder("local/example/output/input.json", "local/example/output/Table 1.csv"));
        assertThat(Files.readString(folder.resolve("input.json")), is("[1]"));
    }

    @Test
    public void testNothingWrittenMakesNoFolder() throws IOException
    {
        PluginOutput.save(folder, Map.of());

        assertThat(Files.exists(folder), is(false));
    }

    @Test
    public void testNamesThatAreNotAllowed() throws IOException
    {
        for (String name : new String[] { "../state/state.json", "../a.json", "/etc/a.txt", "sub/a.txt", "sub\\a.txt",
                        "C:a.txt", "a.txt:b.txt", "", ".json", ".hidden.txt", "-a.txt", " a.txt", "a.txt ", "a.txt.",
                        "a\n.txt", "a\0.txt", "a", "a.html", "a.svg", "a.xml", "a.sh", "a.exe", "a.txt.lnk",
                        "a.desktop", "a.JSON.bat", "con.txt", "NUL.csv", "com1.txt", "Aux .txt", "nul.a.txt",
                        "a".repeat(200) + ".txt" })
        {
            Map<String, byte[]> files = Map.of("good.txt", bytes("x"), name, bytes("x"));

            IOException error = assertThrows(name, IOException.class, () -> PluginOutput.save(folder, files));
            assertThat(error.getMessage(), containsString("cannot write a file with this name"));
        }

        // neither the file nor the good one beside it
        assertThat(all().isEmpty(), is(true));
    }

    @Test
    public void testNamesThatAreAllowed()
    {
        for (String name : new String[] { "a.txt", "input.json", "2024-01 K\u00e4ufe_x.csv", "a.b.md", "console.txt",
                        "chart.png" })
            assertThat(name, PluginOutput.isAllowed(name), is(true));
    }

    @Test
    public void testTooManyFiles()
    {
        Map<String, byte[]> files = IntStream.rangeClosed(0, PluginOutput.MAX_FILES).mapToObj(i -> i + ".txt")
                        .collect(Collectors.toMap(Function.identity(), PluginOutputTest::bytes));

        assertThrows(IOException.class, () -> PluginOutput.save(folder, files));
        assertThat(Files.exists(folder), is(false));
    }

    @Test
    public void testFolderIsNotReplaced() throws IOException
    {
        Files.createDirectories(folder.resolve("a.txt"));

        assertThrows(IOException.class, () -> PluginOutput.save(folder, Map.of("a.txt", bytes("x"))));
        assertThat(Files.isDirectory(folder.resolve("a.txt")), is(true));
    }
}
