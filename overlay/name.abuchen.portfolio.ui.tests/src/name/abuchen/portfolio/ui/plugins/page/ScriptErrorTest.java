package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;
import org.junit.After;
import org.junit.Before;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

/**
 * An error in a script is only of use with its message and its place. The
 * browser keeps both to itself for scripts it takes for those of a stranger,
 * and inside the sandbox it is quick to do so.
 */
@SuppressWarnings("nls")
public class ScriptErrorTest
{
    /** reports the box with the error, which is put on top of the page */
    private static final String REPORT = "<head><script>window.setInterval(function(){"
                    + "var box=document.body&&document.body.querySelector('div h1');"
                    + "if(box)ppFrame.call('ppReport',box.parentNode.textContent);},50);</script>";

    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private Display display;
    private Shell shell;

    @Before
    public void setUp()
    {
        display = TestBrowser.display();
        shell = new Shell(display);
    }

    @After
    public void tearDown()
    {
        if (shell != null)
            shell.dispose();
    }

    /** @return what the page says about the error of a plugin with these two files */
    private String errorOf(String first, String entry) throws IOException
    {
        Path plugin = folder.newFolder().toPath().resolve("plugins/javascript/broken");
        Files.createDirectories(plugin.resolve("calculating"));
        Files.writeString(plugin.resolve("calculating/first.js"), first);
        Path script = Files.writeString(plugin.resolve("broken.js"), entry);

        List<String> reports = new ArrayList<>();
        SandboxBrowser browser = new SandboxBrowser(shell);
        browser.provide("ppReport", arguments -> reports.add(arguments[0]));
        browser.show(browser.sandboxed("", ScriptHostPage.build(script, "{}", null).replaceFirst("<head>", REPORT)));

        assertThat(TestBrowser.runUntil(display, Duration.ofSeconds(20), () -> !reports.isEmpty()), is(true));
        return reports.get(0);
    }

    @Test
    public void testErrorInTheEntryScript() throws IOException
    {
        String error = errorOf("window.one = 1;\n",
                        "function fail() {\n    throw new Error('own text');\n}\nfail();\n");

        assertThat(error, containsString("own text"));
        assertThat(error, containsString("broken.js:2:"));
    }

    @Test
    public void testErrorInAnotherFile() throws IOException
    {
        String error = errorOf("\n\nmissing();\n", "document.body.textContent = 'not reached';\n");

        assertThat(error, containsString("missing"));
        assertThat(error, containsString("calculating/first.js:3:"));
    }

    @Test
    public void testErrorAfterTheScriptHasEnded() throws IOException
    {
        String error = errorOf("function later() {\n    missing();\n}\n", "window.setTimeout(later, 10);\n");

        assertThat(error, containsString("missing"));
        assertThat(error, containsString("calculating/first.js:2:"));
    }

    @Test
    public void testErrorInAFunctionTheBrowserCalls() throws IOException
    {
        for (String entry : new String[] { //
                        "document.body.addEventListener('click', called);\ndocument.body.click();\n",
                        "document.body.addEventListener('click', { handleEvent: called });\ndocument.body.click();\n",
                        "document.body.onclick = called;\ndocument.body.click();\n",
                        "window.onresize = called;\nwindow.dispatchEvent(new Event('resize'));\n",
                        "queueMicrotask(called);\n", //
                        "Promise.resolve().then(called);\n", //
                        "const text = document.createElement('p');\n"
                                        + "new MutationObserver(called).observe(text, { childList: true });\n"
                                        + "text.append('x');\n" })
        {
            String error = errorOf("function called() {\n    missing();\n}\n", entry);

            assertThat(entry, error, containsString("missing"));
            assertThat(entry, error, containsString("calculating/first.js:2:"));
        }
    }

    /** What is watched for errors works as in any other browser. */
    @Test
    public void testThatListenersAreCalledAndRemoved() throws IOException
    {
        String error = errorOf("""
                        window.calls = [];
                        window.listener = { name: 'object', handleEvent(e) { calls.push(this.name + e.type); } };
                        window.mine = function (e) { calls.push((this === document.body) + e.type); };
                        """, """
                        document.body.addEventListener('click', listener);
                        document.body.onclick = mine;
                        document.body.click();
                        document.body.removeEventListener('click', listener);
                        document.body.onclick = null;
                        document.body.click();
                        throw new Error(calls.join(' ') + ' ' + document.body.onclick);
                        """);

        assertThat(error, containsString("objectclick trueclick null"));
    }

    @Test
    public void testScriptThatCannotBeRead() throws IOException
    {
        String error = errorOf("window.one = 1;\n", "var a = ;\n");

        assertThat(error, containsString("SyntaxError"));
        assertThat(error, containsString("broken.js"));
    }
}
