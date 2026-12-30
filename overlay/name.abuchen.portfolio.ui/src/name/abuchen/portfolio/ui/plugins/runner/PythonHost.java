package name.abuchen.portfolio.ui.plugins.runner;

import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.Base64;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.concurrent.CompletableFuture;

import org.eclipse.swt.SWT;
import org.eclipse.swt.SWTError;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;

import com.google.gson.Gson;
import com.google.gson.JsonObject;

import name.abuchen.portfolio.ui.plugins.page.SandboxBrowser;
import name.abuchen.portfolio.ui.plugins.page.SandboxPage;
import name.abuchen.portfolio.ui.plugins.registry.PythonFiles;

/**
 * The Python of Portfolio Performance: a browser nobody sees, whose page runs
 * the scripts of the plugins, see "python-host.js". Python was translated for
 * browsers (Pyodide, see the folder "pyodide"), so it needs no installation
 * and can do no more than a page, and this page is in the sandbox.
 * <p>
 * There is one for all plugins, and it is kept: starting Python takes longer
 * than running a plugin. To be used on the UI thread.
 */
@SuppressWarnings("nls")
/* package */ final class PythonHost
{
    /** called by the page once it takes messages */
    private static final String READY_FUNCTION = "ppPythonReady";

    /** called by the page with a part of the result of a run */
    private static final String ANSWER_FUNCTION = "ppPythonAnswer";

    /** the page finds the content in an element with this id */
    private static final Map<String, String> FILES = Map.of( //
                    "pp-pyodide", "pyodide/pyodide.mjs", //
                    "pp-pyodide-module", "pyodide/pyodide.asm.mjs", //
                    "pp-pyodide-lock", "pyodide/pyodide-lock.json", //
                    "pp-python", "pyodide/pyodide.asm.wasm", //
                    "pp-python-library", "pyodide/python_stdlib.zip", //
                    "pp-worker", "python-worker.js", //
                    "pp-run-plugin", "run_plugin.py");

    /** a longer text is handed over in parts: not every browser takes it at once */
    private static final int PART = 400_000;

    private static final Gson GSON = new Gson();

    /** What has arrived of the result of a run. */
    private record Run(StringBuilder received, int maxLength, CompletableFuture<String> answer)
    {
    }

    private final Shell shell;
    private final SandboxBrowser browser;

    private final Map<String, Run> running = new HashMap<>();

    /** messages for a page that is still loading; null once it is ready */
    private Queue<String> waiting = new ArrayDeque<>();

    /** the shared files the page has, by their path */
    private Map<String, byte[]> shared = Map.of();

    /** @return the one of this display; null if there is none yet */
    static PythonHost existing(Display display)
    {
        PythonHost host = (PythonHost) display.getData(PythonHost.class.getName());
        if (host == null || host.shell.isDisposed())
            return null;

        if (host.browser.isBroken())
        {
            host.fail();
            return null;
        }
        return host;
    }

    /**
     * @return the one of this display; made if there is none yet
     * @throws org.eclipse.swt.SWTError
     *             if the system has no browser that can be embedded
     */
    static PythonHost of(Display display) throws IOException
    {
        PythonHost host = existing(display);
        if (host == null)
        {
            host = new PythonHost(display, page());
            display.setData(PythonHost.class.getName(), host);
        }
        return host;
    }

    /**
     * Makes the one of this display ahead of the first plugin. Not to be
     * called on the UI thread, which would stand still for a moment.
     *
     * @param shared
     *            the shared files the plugins will use, by their path
     */
    static void prepare(Display display, Map<String, byte[]> shared) throws IOException
    {
        String page = page();
        if (display.isDisposed())
            return;

        display.asyncExec(() -> {
            // a plugin was faster
            if (existing(display) != null)
                return;

            try
            {
                PythonHost host = new PythonHost(display, page);
                display.setData(PythonHost.class.getName(), host);
                host.share(shared);
            }
            catch (RuntimeException | SWTError e)
            {
                // the first plugin tries again, and its page says what is wrong
            }
        });
    }

    private PythonHost(Display display, String page)
    {
        // never opened
        shell = new Shell(display, SWT.NO_TRIM);

        try
        {
            browser = new SandboxBrowser(shell);
        }
        catch (RuntimeException | Error e)
        {
            shell.dispose();
            throw e;
        }

        browser.provide(ANSWER_FUNCTION, this::receive);
        browser.provide(READY_FUNCTION, arguments -> sendWaiting());
        browser.whenBroken(this::fail);
        browser.show(page);
    }

    private static String page() throws IOException
    {
        StringBuilder page = new StringBuilder();
        for (Map.Entry<String, String> file : FILES.entrySet())
        {
            page.append("<script type=\"text/plain\" id=\"").append(file.getKey()).append("\">");
            page.append(base64(file.getValue())).append("</script>");
        }

        page.append("<script>").append(SandboxPage.resource(PythonHost.class, "python-host.js")).append("</script>");
        return SandboxPage.ofPython(page.toString(), List.of(ANSWER_FUNCTION, READY_FUNCTION));
    }

    private static String base64(String name) throws IOException
    {
        try (InputStream stream = PythonHost.class.getResourceAsStream(name))
        {
            if (stream == null)
                throw new IOException("Missing resource: " + name);

            return Base64.getEncoder().encodeToString(stream.readAllBytes());
        }
    }

    /**
     * Hands over the shared files, unless the page has them as they are. To be
     * called before a plugin that uses them is started.
     */
    void share(Map<String, byte[]> files)
    {
        if (files.isEmpty() || isShared(files))
            return;

        shared = files;

        JsonObject content = new JsonObject();
        content.add("files", encode(files));
        content.addProperty("modules", PythonFiles.SHARED_MODULES);
        handOver("shared", content);
    }

    private boolean isShared(Map<String, byte[]> files)
    {
        return files.keySet().equals(shared.keySet()) && files.entrySet().stream()
                        .allMatch(file -> Arrays.equals(file.getValue(), shared.get(file.getKey())));
    }

    /** @return the files as base64, by their path */
    static JsonObject encode(Map<String, byte[]> files)
    {
        JsonObject content = new JsonObject();
        files.forEach((path, bytes) -> content.addProperty(path, Base64.getEncoder().encodeToString(bytes)));
        return content;
    }

    /**
     * @param job
     *            what to run, see "python-host.js"
     * @param maxLength
     *            how long the result may be; a longer one is an error
     * @param answer
     *            gets the result, as JSON
     */
    void start(String id, JsonObject job, int maxLength, CompletableFuture<String> answer)
    {
        running.put(id, new Run(new StringBuilder(), maxLength, answer));

        JsonObject content = new JsonObject();
        content.add("job", job);
        handOver(id, content);
    }

    /** Hands a message of any length to the page, in parts. */
    private void handOver(String id, JsonObject content)
    {
        String text = GSON.toJson(content);
        int parts = Math.max(1, (text.length() + PART - 1) / PART);
        for (int index = 0; index < parts; index++)
        {
            JsonObject message = new JsonObject();
            message.addProperty("id", id);
            message.addProperty("isLast", index == parts - 1);
            message.addProperty("part", text.substring(index * PART, Math.min(text.length(), (index + 1) * PART)));
            send(GSON.toJson(message));
        }
    }

    /** Ends a run without a result; nothing happens if it has ended. */
    void stop(String id)
    {
        if (running.remove(id) == null || shell.isDisposed())
            return;

        JsonObject message = new JsonObject();
        message.addProperty("stop", id);
        send(GSON.toJson(message));
    }

    /** Without its browser there is no answer to wait for; the next plugin gets a new one. */
    private void fail()
    {
        List<Run> runs = List.copyOf(running.values());
        dispose();
        runs.forEach(run -> run.answer().completeExceptionally(
                        new IOException("it was ended by the system, which may be short of memory")));
    }

    /** For a browser that does not answer any more; the next plugin gets a new one. */
    void dispose()
    {
        running.clear();
        shell.dispose();
    }

    /**
     * After a script was stopped that may be stuck: some browsers cannot stop
     * it in the middle of a function of the library of Python, but it ends
     * with the browser. The next plugin gets a new one.
     */
    void disposeIfUnused()
    {
        if (running.isEmpty())
            dispose();
    }

    private void send(String message)
    {
        if (waiting != null)
            waiting.add(message);
        else
            browser.tell(message);
    }

    private void sendWaiting()
    {
        if (waiting == null)
            return;

        Queue<String> messages = waiting;
        waiting = null;
        messages.forEach(browser::tell);
    }

    /**
     * @param arguments
     *            the run, whether this is the last part, and the part
     */
    private void receive(String[] arguments)
    {
        Run run = arguments.length == 3 ? running.get(arguments[0]) : null;
        if (run == null)
            return;

        if (run.received().length() + arguments[2].length() > run.maxLength())
        {
            stop(arguments[0]);
            run.answer().completeExceptionally(new IOException("the result is too long"));
            return;
        }

        run.received().append(arguments[2]);

        if (Boolean.parseBoolean(arguments[1]))
        {
            running.remove(arguments[0]);
            run.answer().complete(run.received().toString());
        }
    }
}
