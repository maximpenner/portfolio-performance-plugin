package name.abuchen.portfolio.ui.plugins.runner;

import static org.hamcrest.CoreMatchers.is;
import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.not;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.Assert.assertThrows;
import static org.junit.Assume.assumeThat;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.stream.Collectors;

import org.eclipse.swt.SWT;
import org.eclipse.swt.widgets.Display;
import org.junit.Before;
import org.junit.Test;

import name.abuchen.portfolio.ui.plugins.page.ConnectionWatch;
import name.abuchen.portfolio.ui.plugins.page.SandboxPage;
import name.abuchen.portfolio.ui.plugins.page.TestBrowser;
import name.abuchen.portfolio.ui.plugins.registry.PythonFiles;
import name.abuchen.portfolio.ui.plugins.runner.ScriptRunner.End;
import name.abuchen.portfolio.ui.plugins.runner.ScriptRunner.Result;

/** Runs small Python scripts the way the script of a plugin is run. */
@SuppressWarnings("nls")
public class ScriptRunnerTest
{
    private static final Duration LONG_ENOUGH = Duration.ofSeconds(30);

    private static final String SCRIPT = "/plugins/python/example/example.py";

    private Display display;

    @Before
    public void setUp()
    {
        display = TestBrowser.display();
    }

    /** A plugin that uses the shared files if one of the others is among them. */
    private static PythonFiles files(String script, String... others)
    {
        Map<String, byte[]> own = new LinkedHashMap<>();
        Map<String, byte[]> shared = new LinkedHashMap<>();
        own.put(SCRIPT, script.getBytes(StandardCharsets.UTF_8));
        for (int index = 0; index < others.length; index += 2)
            (others[index].startsWith("/plugins/shared/") ? shared : own).put(others[index],
                            others[index + 1].getBytes(StandardCharsets.UTF_8));
        return new PythonFiles(SCRIPT, shared.isEmpty() ? "" : PythonFiles.SHARED_MODULES, "/local/example/output",
                        own, shared);
    }

    private Result run(PythonFiles files)
    {
        return run(files, "", LONG_ENOUGH, ScriptRunner.MAX_OUTPUT_BYTES);
    }

    /** The runner waits for the browser, and the browser works on the thread of this test. */
    private Result run(PythonFiles files, String input, Duration timeout, int maxOutput)
    {
        CompletableFuture<Result> result = new CompletableFuture<>();
        Thread thread = new Thread(() -> {
            try
            {
                result.complete(ScriptRunner.run(display, files, input, timeout, maxOutput));
            }
            catch (IOException | InterruptedException | RuntimeException e)
            {
                result.completeExceptionally(e);
            }
        });
        thread.start();

        TestBrowser.runUntil(display, Duration.ofSeconds(90), result::isDone);
        return result.join();
    }

    private Result run(String script)
    {
        return run(files(script), "", LONG_ENOUGH, ScriptRunner.MAX_OUTPUT_BYTES);
    }

    @Test
    public void testThatInputIsHandedOverAndOutputReturned()
    {
        String input = "{\"text\": \"\u00e4\u00f6\u00fc \u20ac \ud83d\ude00 </script>\\n\"}";

        Result result = run(files("import sys\nsys.stdout.write(sys.stdin.read())"), input, LONG_ENOUGH,
                        ScriptRunner.MAX_OUTPUT_BYTES);

        assertThat(result.stderr(), is(""));
        assertThat(result.end(), is(End.EXITED));
        assertThat(result.exitCode(), is(0));
        assertThat(result.isSuccess(), is(true));
        assertThat(result.stdout(), is(input));
        assertThat(result.files().isEmpty(), is(true));
    }

    @Test
    public void testThatLongTextsArriveWhole()
    {
        // both ways in several parts
        String input = "0123456789\u00e4".repeat(150_000);

        Result result = run(files("import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())"), input, LONG_ENOUGH,
                        ScriptRunner.MAX_OUTPUT_BYTES);

        assertThat(result.stdout().equals(input), is(true));
    }

    @Test
    public void testThatNoSignIsLostWhereATextIsCutIntoParts()
    {
        // each sign is two characters for Java and for JavaScript; with and
        // without the "a", one of the inputs is cut within a sign
        for (String start : new String[] { "", "a" })
        {
            String input = start + "\ud83d\ude00".repeat(500_000);

            Result result = run(files("import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())"), input,
                            LONG_ENOUGH, ScriptRunner.MAX_OUTPUT_BYTES);

            assertThat(result.stdout().equals(input), is(true));
        }
    }

    @Test
    public void testThatAScriptFindsItsFilesAndTheSharedModules()
    {
        Result result = run(files("""
                        import os
                        from pathlib import Path
                        import own.part, shared_part
                        print(own.part.NAME, shared_part.NAME, (Path(__file__).parent / "own" / "a.css").read_text(),
                              os.getcwd(), __name__, end="")
                        """, "/plugins/python/example/own/part.py", "NAME = 'own'",
                        "/plugins/python/example/own/a.css", "style", "/plugins/shared/python/shared_part.py",
                        "NAME = 'shared'"), "", LONG_ENOUGH, ScriptRunner.MAX_OUTPUT_BYTES);

        assertThat(result.stderr(), is(""));
        assertThat(result.stdout(), is("own shared style /plugins/python/example __main__"));
    }

    @Test
    public void testThatTheSharedModulesAreLoadedBeforeTheScript()
    {
        String script = "import sys\nprint('shared_part' in sys.modules)\nimport shared_part\nprint(shared_part.NAME)";
        String module = "/plugins/shared/python/shared_part.py";

        assertThat(run(files(script, module, "NAME = 'one'")).stdout(), is("True\none\n"));
        // changed while Python has the old one: a plugin never sees that
        assertThat(run(files(script, module, "NAME = 'two'")).stdout(), is("True\ntwo\n"));
    }

    @Test
    public void testThatAScriptChangesNoSharedModuleForTheNextOne()
    {
        String module = "/plugins/shared/python/shared_part.py";

        run(files("import shared_part\nshared_part.NAME = 'changed'\nopen(shared_part.__file__, 'w').write('x')",
                        module, "NAME = 'shared'"));

        assertThat(run(files("import shared_part\nprint(shared_part.NAME, open(shared_part.__file__).read())", module,
                        "NAME = 'shared'")).stdout(), is("shared NAME = 'shared'\n"));
    }

    @Test
    public void testThatASelfContainedPluginFindsNoSharedFile()
    {
        run(files("", "/plugins/shared/python/shared_part.py", "", "/plugins/shared/web/a.js", "x"));

        Result result = run("""
                        import importlib.util, os, sys
                        sys.path.insert(0, "/plugins/shared/python")
                        print("shared_part" in sys.modules, importlib.util.find_spec("shared_part"),
                              [name for _, _, names in os.walk("/plugins/shared") for name in names])
                        """);

        assertThat(result.stderr(), is(""));
        assertThat(result.stdout(), is("False None []\n"));
    }

    @Test
    public void testThatAnOwnModuleGoesBeforeASharedOneOfTheSameName()
    {
        Result result = run(files("import parse, render\nprint(parse.NAME, render.NAME)", //
                        "/plugins/python/example/parse.py", "NAME = 'own'", //
                        "/plugins/shared/python/parse/__init__.py", "NAME = 'shared'", //
                        "/plugins/shared/python/render/__init__.py", "from parse import NAME"));

        assertThat(result.stderr(), is(""));
        assertThat(result.stdout(), is("own own\n"));
    }

    @Test
    public void testThatABrokenSharedModuleConcernsThoseWhoUseItOnly()
    {
        String[] shared = { "/plugins/shared/python/a.py", "NAME = 'a'", //
                        "/plugins/shared/python/broken.py", "import sys\nsys.exit('broken')" };

        assertThat(run(files("import a\nprint(a.NAME)", shared)).stdout(), is("a\n"));

        Result result = run(files("import broken", shared));
        assertThat(result.exitCode(), is(1));
        assertThat(result.stderr(), is("broken\n"));
    }

    @Test
    public void testThatALibraryInThePageArrivesWhole()
    {
        // long enough to be handed back by its name, with signs that mean something in a replacement
        String library = "$& $1 \u00e4 \ud83d\ude00 \\n ".repeat(10_000);

        Result result = run(files("""
                        import sys
                        text = open("/plugins/shared/web/library.js", encoding="utf-8").read()
                        sys.stdout.write("<" + text + "|" + text + ">")
                        """, "/plugins/shared/python/a.py", "", "/plugins/shared/web/library.js", library));

        assertThat(result.stderr(), is(""));
        assertThat(result.stdout().equals("<" + library + "|" + library + ">"), is(true));
    }

    @Test
    public void testThatALibraryIsPutBackOnce()
    {
        Map<String, byte[]> shared = Map.of("/a.js", "text".getBytes(StandardCharsets.UTF_8));

        // a script could print the name without end
        assertThat(ScriptRunner.withLibraries("1 pp-file:id:/a.js; 2 pp-file:id:/a.js;", "id", shared),
                        is("1 text 2 pp-file:id:/a.js;"));
        assertThat(ScriptRunner.withLibraries("pp-file:other:/a.js; pp-file:id:/b.js;", "id", shared),
                        is("pp-file:other:/a.js; pp-file:id:/b.js;"));
    }

    @Test
    public void testThatPythonCanBeStartedAhead() throws IOException
    {
        PythonHost host = PythonHost.existing(display);
        if (host != null)
            host.dispose();

        PythonFiles files = files("import shared_part\nprint(shared_part.NAME)",
                        "/plugins/shared/python/shared_part.py", "NAME = 'shared'");
        PythonHost.prepare(display, files.shared());
        TestBrowser.runUntil(display, LONG_ENOUGH, () -> PythonHost.existing(display) != null);
        PythonHost prepared = PythonHost.existing(display);
        assertThat(prepared, is(not(nullValue())));

        assertThat(run(files).stdout(), is("shared\n"));

        // a second one would only take memory
        PythonHost.prepare(display, files.shared());
        TestBrowser.runFor(display, Duration.ofMillis(200));
        assertThat(PythonHost.existing(display) == prepared, is(true));
    }

    @Test
    public void testThatExitCodeAndErrorOutputAreReturned()
    {
        Result result = run("import sys\nprint('partly')\nprint('problem', file=sys.stderr)\nsys.exit(3)");

        assertThat(result.end(), is(End.EXITED));
        assertThat(result.exitCode(), is(3));
        assertThat(result.isSuccess(), is(false));
        assertThat(result.stdout(), is("partly\n"));
        assertThat(result.stderr(), is("problem\n"));
    }

    @Test
    public void testThatAnExitCodeCanBeTrueOrFalse()
    {
        assertThat(run("import sys\nsys.exit(True)").exitCode(), is(1));
        assertThat(run("import sys\nsys.exit(False)").exitCode(), is(0));
    }

    @Test
    public void testThatAnErrorNamesFileAndLineOfTheScript()
    {
        Result result = run("def main():\n    raise ValueError('wrong')\nmain()");

        assertThat(result.exitCode(), is(1));
        assertThat(result.stderr(), containsString("File \"" + SCRIPT + "\", line 2, in main"));
        assertThat(result.stderr(), containsString("ValueError: wrong"));
        assertThat(result.stderr(), not(containsString("run_plugin")));
    }

    @Test
    public void testThatFilesOfTheOutputFolderAreReturned()
    {
        Result result = run("""
                        from pathlib import Path
                        folder = Path(__file__).parents[3] / "local" / "example" / "output"
                        folder.mkdir(parents=True, exist_ok=True)
                        (folder / "a.txt").write_bytes(b"a\\x00\\xff")
                        (folder / "sub").mkdir()
                        (folder / "sub" / "b.txt").write_text("b")
                        Path("/elsewhere.txt").write_text("not returned")
                        """);

        assertThat(result.stderr(), is(""));
        assertThat(result.files().keySet(), is(Set.of("a.txt", "sub/b.txt")));
        assertThat(result.files().get("a.txt"), is(new byte[] { 'a', 0, (byte) 0xff }));
    }

    @Test
    public void testThatTheFilesAreLimitedTogether()
    {
        String script = """
                        import os
                        os.makedirs("/local/example/output")
                        for name in ("a.txt", "b.txt"):
                            open("/local/example/output/" + name, "w").write("x" * 600)
                        """;

        assertThat(run(files(script), "", LONG_ENOUGH, 1200).files().size(), is(2));

        Result result = run(files(script), "", LONG_ENOUGH, 1199);
        assertThat(result.end(), is(End.TOO_MUCH_OUTPUT));
        assertThat(result.files().isEmpty(), is(true));
    }

    @Test
    public void testThatSlowScriptIsStoppedAndTheNextOneRuns()
    {
        Result result = run(files("while True: pass"), "", Duration.ofMillis(500), 1000);

        assertThat(result.end(), is(End.TIMED_OUT));
        assertThat(result.isSuccess(), is(false));
        assertThat(result.millis() < 20_000, is(true));

        assertThat(run("print('next')").stdout(), is("next\n"));
    }

    @Test
    public void testThatEndlessOutputIsStopped()
    {
        Result result = run(files("while True: print('0123456789')"), "", LONG_ENOUGH, 1000);

        assertThat(result.end(), is(End.TOO_MUCH_OUTPUT));
        assertThat(result.isSuccess(), is(false));
        assertThat(result.stdout().length() <= 1000, is(true));

        // a script cannot get around the limit by handing over its result itself
        assertThrows(RuntimeException.class, () -> run(files("""
                        import js
                        from pyodide.ffi import to_js
                        js.postMessage(to_js({"end": "EXITED", "stdout": "x" * 9000000},
                                             dict_converter=js.Object.fromEntries))
                        while True: pass
                        """), "", LONG_ENOUGH, 1000));
    }

    @Test
    public void testThatAScriptLeavesNothingToTheNextOne()
    {
        run("import json\njson.left = 1\nopen('/left.txt', 'w').write('x')");

        assertThat(run("import json, os\nprint(hasattr(json, 'left'), os.path.exists('/left.txt'))").stdout(),
                        is("False False\n"));
    }

    @Test
    public void testThatAScriptCannotKeepTheNextOneFromRunning()
    {
        run("""
                        import js
                        for address in [js.location.href] + [entry.name for entry in js.performance.getEntries()]:
                            js.URL.revokeObjectURL(address)
                        """);

        assertThat(run("print('next')").stdout(), is("next\n"));
    }

    @Test
    public void testThatPythonIsStartedAnewAfterItsEnd()
    {
        assumeThat(SWT.getPlatform(), is("gtk"));

        // while it waits for a script
        run("");
        endPages();
        // known at once, although the display has had no time to tell it
        assertThat(PythonHost.existing(display), is(nullValue()));
        assertThat(run("print('next')").stdout(), is("next\n"));

        // while it runs one
        display.timerExec(1500, ScriptRunnerTest::endPages);
        long start = System.nanoTime();
        assertThrows(RuntimeException.class, () -> run("while True: pass"));
        assertThat(Duration.ofNanos(System.nanoTime() - start).compareTo(Duration.ofSeconds(10)) < 0, is(true));
        assertThat(run("print('next')").stdout(), is("next\n"));
    }

    private static List<ProcessHandle> pages()
    {
        return ProcessHandle.current().children()
                        .filter(child -> child.info().command().orElse("").endsWith("WebKitWebProcess")).toList();
    }

    private static void endPages()
    {
        List<ProcessHandle> pages = pages();
        pages.forEach(ProcessHandle::destroyForcibly);
        pages.forEach(page -> page.onExit().join());
    }

    /** What each process of the browser has used so far; known on Linux only. */
    private static Map<Long, Duration> usedByPages()
    {
        return pages().stream().collect(Collectors.toMap(ProcessHandle::pid,
                        child -> child.info().totalCpuDuration().orElse(Duration.ZERO)));
    }

    private boolean isAPageBusy()
    {
        Map<Long, Duration> before = usedByPages();
        TestBrowser.runFor(display, Duration.ofSeconds(1));
        return usedByPages().entrySet().stream().anyMatch(page -> page.getValue()
                        .minus(before.getOrDefault(page.getKey(), Duration.ZERO)).toMillis() > 500);
    }

    /** Not at once: the browser needs some time to end a script or a page. */
    private void assertThatThePagesComeToRest()
    {
        assertThat(TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> !isAPageBusy()), is(true));
    }

    @Test
    public void testThatAScriptIsStoppedInsideOfAFunction()
    {
        Result result = run(files("import itertools\nsum(itertools.count())"), "", Duration.ofSeconds(1),
                        ScriptRunner.MAX_OUTPUT_BYTES);
        assertThat(result.end(), is(End.TIMED_OUT));

        assertThatThePagesComeToRest();
        assertThat(run("print('next')").stdout(), is("next\n"));
    }

    /** As when the page of the plugin is left while its script is running. */
    private void runAndInterrupt(String script, Duration after) throws InterruptedException
    {
        // Python is ready then, and the next script starts at once
        run("");

        CompletableFuture<Result> result = new CompletableFuture<>();
        Thread thread = new Thread(() -> {
            try
            {
                result.complete(ScriptRunner.run(display, files(script), "", LONG_ENOUGH));
            }
            catch (IOException | InterruptedException e)
            {
                result.completeExceptionally(e);
            }
        });
        thread.start();
        TestBrowser.runFor(display, after);

        thread.interrupt();
        TestBrowser.runUntil(display, LONG_ENOUGH, result::isDone);

        ExecutionException error = assertThrows(ExecutionException.class, result::get);
        assertThat(error.getCause() instanceof InterruptedException, is(true));
    }

    @Test
    public void testThatAScriptIsStoppedWithItsThread() throws InterruptedException
    {
        runAndInterrupt("while True: pass", Duration.ofSeconds(2));

        assertThatThePagesComeToRest();
        assertThat(run("print('next')").stdout(), is("next\n"));
    }

    @Test
    public void testThatALongRunIsStoppedInsideOfAFunction() throws InterruptedException
    {
        runAndInterrupt("import itertools\nsum(itertools.count())", Duration.ofMillis(6500));

        assertThatThePagesComeToRest();
        assertThat(run("print('next')").stdout(), is("next\n"));
    }

    @Test
    public void testThatAScriptReachesNeitherNetworkNorComputer() throws IOException
    {
        try (ConnectionWatch watch = new ConnectionWatch(20))
        {
            String script = SandboxPage.resource(ScriptRunnerTest.class, "attacks.py").replace("[PORTS]",
                            watch.ports());

            Result result = run(script);
            TestBrowser.runFor(display, Duration.ofMillis(500));

            assertThat(result.stderr(), is(""));
            assertThat(result.stdout(), is("tried 20\n"));
            assertThat(watch.connected(), is(empty()));
        }
    }

    @Test
    public void testThatAStrangeAnswerIsAnError()
    {
        for (String answer : new String[] { "", "null", "[]", "{}", "{\"end\": \"OTHER\", \"millis\": 1}",
                        "{\"end\": \"EXITED\"}", "{\"end\": \"EXITED\", \"millis\": 1, \"exitCode\": [1, 2]}",
                        "{\"end\": \"EXITED\", \"millis\": 1, \"files\": {\"a\": \"%\"}}",
                        "{\"end\": \"NOT_STARTED\", \"message\": \"why\"}" })
            assertThrows(answer, IOException.class, () -> ScriptRunner.result(answer));
    }
}
