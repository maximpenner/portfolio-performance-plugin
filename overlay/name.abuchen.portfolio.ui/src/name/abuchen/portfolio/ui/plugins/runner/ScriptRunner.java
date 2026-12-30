package name.abuchen.portfolio.ui.plugins.runner;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.text.MessageFormat;
import java.time.Duration;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.function.Consumer;

import org.eclipse.core.runtime.jobs.Job;
import org.eclipse.swt.SWTError;
import org.eclipse.swt.widgets.Display;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.registry.PluginRegistry;
import name.abuchen.portfolio.ui.plugins.registry.PythonFiles;
import name.abuchen.portfolio.ui.plugins.registry.ScriptLanguage;

/**
 * Runs the script of a Python plugin: it finds the input on its standard
 * input, and what it prints on its standard output is the result. The script
 * does not run as a program of the computer, but in a page in the sandbox, see
 * {@link PythonHost}: it reaches neither the network nor the disk.
 */
@SuppressWarnings("nls")
public final class ScriptRunner
{
    /** How a run came to its end. */
    public enum End
    {
        EXITED,
        /** stopped because it took too long */
        TIMED_OUT,
        /** stopped because it printed or wrote more than can be shown */
        TOO_MUCH_OUTPUT
    }

    /**
     * @param exitCode
     *            what a program would return, 1 after an error; meaningless if
     *            the script was stopped
     * @param files
     *            what the script has left in its output folder, by the path in
     *            the folder. The script chose the names: they are not checked
     * @param millis
     *            how long the script ran, in milliseconds
     */
    public record Result(End end, int exitCode, String stdout, String stderr, Map<String, byte[]> files, long millis)
    {
        public boolean isSuccess()
        {
            return end == End.EXITED && exitCode == 0;
        }

        private Result withStdout(String text)
        {
            return new Result(end, exitCode, text, stderr, files, millis);
        }
    }

    /**
     * What a script may print to stdout, what it may print to stderr, and what
     * its files may have together: each of the three on its own. A page this
     * large is beyond what the browser shows, and a script that prints without
     * end would otherwise use up the memory of the application.
     */
    public static final int MAX_OUTPUT_BYTES = 64 * 1024 * 1024;

    /** what comes on top of the time of the script: Python itself has to be started first */
    private static final Duration START = Duration.ofSeconds(60);

    /**
     * Longer than Python needs to start. A script that is still running then may
     * be stuck where the browser cannot stop it.
     */
    private static final Duration LONG_RUN = Duration.ofSeconds(6);

    /** a file that has just been opened is shown first */
    private static final long PREPARE_AFTER_MILLIS = 500;

    private static boolean isPrepared;

    private ScriptRunner()
    {
    }

    /**
     * Starts Python in the background, so that the first plugin need not wait
     * for it. To be called on the UI thread when a file is opened. Only the
     * first call has an effect, and only if the sidebar shows a Python plugin.
     */
    public static void prepare(PluginRegistry.Listing listing)
    {
        List<PluginRegistry.Entry> plugins = listing.plugins().stream()
                        .filter(plugin -> plugin.enabled() && plugin.language() == ScriptLanguage.PYTHON).toList();

        Display display = Display.getCurrent();
        if (isPrepared || display == null || plugins.isEmpty())
            return;

        isPrepared = true;
        boolean usesShared = plugins.stream().anyMatch(PluginRegistry.Entry::usesShared);

        Job.createSystem("Start of Python for the plugins", monitor -> {
            try
            {
                PythonHost.prepare(display, usesShared ? PythonFiles.loadShared(listing.folder()) : Map.of());
            }
            catch (IOException e)
            {
                // the first plugin tries again, and its page says what is wrong
            }
        }).schedule(PREPARE_AFTER_MILLIS);
    }

    /**
     * Not to be called on the UI thread, which has to be free for the browser.
     *
     * @throws IOException
     *             if the script could not be run at all
     */
    public static Result run(Display display, PythonFiles files, String input, Duration timeout)
                    throws IOException, InterruptedException
    {
        return run(display, files, input, timeout, MAX_OUTPUT_BYTES);
    }

    /* package */ static Result run(Display display, PythonFiles files, String input, Duration timeout,
                    int maxOutputBytes) throws IOException, InterruptedException
    {
        String id = UUID.randomUUID().toString();
        JsonObject job = job(id, files, input, timeout, maxOutputBytes);
        // a character can need several in JSON; this is only for a script that gets around its limit
        int maxLength = (int) Math.min(4L * maxOutputBytes + 1024 * 1024, Integer.MAX_VALUE / 2);

        long start = System.nanoTime();
        CompletableFuture<String> answer = new CompletableFuture<>();
        display.asyncExec(() -> {
            try
            {
                PythonHost host = PythonHost.of(display);
                host.share(files.shared());
                host.start(id, job, maxLength, answer);
            }
            catch (IOException | RuntimeException | SWTError e)
            {
                answer.completeExceptionally(e);
            }
        });

        try
        {
            Result result = result(answer.get(timeout.plus(START).toMillis(), TimeUnit.MILLISECONDS));
            if (result.end() == End.TIMED_OUT)
                onHost(display, PythonHost::disposeIfUnused);
            return result.withStdout(withLibraries(result.stdout(), id, files.shared()));
        }
        catch (InterruptedException e)
        {
            boolean isLongRun = System.nanoTime() - start > LONG_RUN.toNanos();
            onHost(display, host -> {
                host.stop(id);
                if (isLongRun)
                    host.disposeIfUnused();
            });
            throw e;
        }
        catch (TimeoutException e)
        {
            onHost(display, PythonHost::dispose);
            throw notStarted("the browser does not answer", e);
        }
        catch (ExecutionException e)
        {
            throw notStarted(String.valueOf(e.getCause().getMessage()), e.getCause());
        }
    }

    private static void onHost(Display display, Consumer<PythonHost> action)
    {
        if (display.isDisposed())
            return;

        display.asyncExec(() -> {
            PythonHost host = PythonHost.existing(display);
            if (host != null)
                action.accept(host);
        });
    }

    private static IOException notStarted(String reason, Throwable cause)
    {
        return new IOException(MessageFormat.format(PluginMessages.ErrorNoPython, reason), cause);
    }

    /** What "python-host.js" expects. */
    private static JsonObject job(String id, PythonFiles files, String input, Duration timeout, int maxOutputBytes)
    {
        JsonObject job = new JsonObject();
        job.addProperty("id", id);
        job.addProperty("script", files.script());
        job.addProperty("modules", files.modules());
        job.addProperty("output", files.output());
        job.add("files", PythonHost.encode(files.own()));
        job.addProperty("input", input);
        job.addProperty("timeoutMillis", timeout.toMillis());
        job.addProperty("maxOutput", maxOutputBytes);
        return job;
    }

    /**
     * Puts the text of a shared file back where "python-worker.js" has written
     * its name. Once for each file: a script could print a name many times,
     * and the text would then use up the memory of the application.
     */
    /* package */ static String withLibraries(String text, String id, Map<String, byte[]> shared)
    {
        String mark = "pp-file:" + id + ":";
        if (!text.contains(mark))
            return text;

        StringBuilder result = new StringBuilder(text);
        for (Map.Entry<String, byte[]> file : shared.entrySet())
        {
            String name = mark + file.getKey() + ";";
            int start = result.indexOf(name);
            if (start >= 0)
                result.replace(start, start + name.length(), new String(file.getValue(), StandardCharsets.UTF_8));
        }
        return result.toString();
    }

    /**
     * The script can have a hand in the answer, so any value can be missing or
     * of another kind.
     */
    /* package */ static Result result(String json) throws IOException
    {
        try
        {
            JsonObject answer = JsonParser.parseString(json).getAsJsonObject();
            String end = answer.get("end").getAsString();
            if (end.equals("NOT_STARTED"))
                throw notStarted(answer.get("message").getAsString(), null);

            Map<String, byte[]> files = new LinkedHashMap<>();
            if (answer.has("files"))
            {
                for (Map.Entry<String, JsonElement> file : answer.getAsJsonObject("files").entrySet())
                    files.put(file.getKey(), Base64.getDecoder().decode(file.getValue().getAsString()));
            }

            return new Result(End.valueOf(end), answer.has("exitCode") ? answer.get("exitCode").getAsInt() : -1,
                            text(answer, "stdout"), text(answer, "stderr"), files,
                            Math.round(answer.get("millis").getAsDouble()));
        }
        catch (RuntimeException e)
        {
            throw notStarted("the result cannot be read", e);
        }
    }

    private static String text(JsonObject answer, String name)
    {
        return answer.has(name) ? answer.get(name).getAsString() : "";
    }
}
