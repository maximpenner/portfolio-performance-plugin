package name.abuchen.portfolio.ui.plugins.page;

import java.time.Duration;
import java.util.List;
import java.util.Optional;

/**
 * The process in which the browser runs a page. A script that never ends would
 * keep it busy after the page was closed, and even after the end of Portfolio
 * Performance; SWT would also wait ten seconds for its answer when the page is
 * closed. Such a process is stopped here.
 * <p>
 * Only for Linux, where the process is a child of Portfolio Performance.
 * Elsewhere none is found and nothing happens.
 */
@SuppressWarnings("nls")
/* package */ final class PageProcess
{
    private static final String PROGRAM = "WebKitWebProcess";

    /** a page that ends by itself does so in less, and does not use all of it */
    private static final Duration GRACE = Duration.ofSeconds(2);

    /** null if it is not known */
    private ProcessHandle process;

    private boolean isEnding;

    private static List<ProcessHandle> running()
    {
        return ProcessHandle.current().children()
                        .filter(child -> child.info().command().orElse("").endsWith(PROGRAM)).toList();
    }

    /**
     * @param step
     *            hands a page or a function to the browser, which starts a
     *            process for the first of them
     */
    void startedBy(Runnable step)
    {
        if (process != null)
        {
            step.run();
            return;
        }

        List<ProcessHandle> before = running();
        step.run();
        List<ProcessHandle> added = running().stream().filter(child -> !before.contains(child)).toList();

        // never guess: another page can belong to Portfolio Performance itself
        if (added.size() == 1)
            process = added.get(0);
    }

    boolean isKnown()
    {
        return process != null;
    }

    /** @return false as well if the process is not known */
    boolean hasEnded()
    {
        return process != null && !process.isAlive();
    }

    /**
     * @param action
     *            called on another thread when the process has ended; never if
     *            the process is not known
     */
    void whenEnded(Runnable action)
    {
        if (process != null)
            process.onExit().thenRun(action);
    }

    /** To be called before the browser is disposed, which can take as long as the process is busy. */
    void endIfBusy()
    {
        if (process == null || isEnding)
            return;

        isEnding = true;

        Optional<Duration> before = process.info().totalCpuDuration();

        Thread thread = new Thread(() -> {
            try
            {
                Thread.sleep(GRACE);
            }
            catch (InterruptedException e)
            {
                Thread.currentThread().interrupt();
                return;
            }

            Optional<Duration> after = process.info().totalCpuDuration();
            if (before.isPresent() && after.isPresent()
                            && after.get().minus(before.get()).compareTo(GRACE.dividedBy(2)) > 0)
                process.destroyForcibly();
        }, "End of a plugin page");
        // Portfolio Performance need not wait for it
        thread.setDaemon(true);
        thread.start();
    }
}
