package name.abuchen.portfolio.ui.plugins.page;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.junit.Assume.assumeThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import org.eclipse.swt.SWT;
import org.eclipse.swt.widgets.Display;
import org.eclipse.swt.widgets.Shell;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class SecondGraphicsChipTest
{
    private static final String INTEL = "0x8086";
    private static final String NVIDIA = "0x10de";

    private static final String SCREEN = "0x030000";
    /** a chip without an output for a screen */
    private static final String NO_SCREEN = "0x030200";
    private static final String SOUND = "0x040300";

    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    private void device(String kind, String vendor, String bootVga, String power) throws IOException
    {
        Path device = folder.newFolder().toPath();
        Files.createDirectory(device.resolve("power"));
        // each file ends with a line break, as those of Linux do
        Files.writeString(device.resolve("class"), kind + "\n");
        Files.writeString(device.resolve("vendor"), vendor + "\n");
        Files.writeString(device.resolve("power/control"), power + "\n");
        if (bootVga != null)
            Files.writeString(device.resolve("boot_vga"), bootVga + "\n");
    }

    private boolean sleeps()
    {
        return SecondGraphicsChip.sleepsIn(folder.getRoot().toPath());
    }

    @Test
    public void testALaptopWithASecondChip() throws IOException
    {
        device(SCREEN, INTEL, "1", "auto");
        device(SCREEN, NVIDIA, "0", "auto");
        assertThat(sleeps(), is(true));
    }

    @Test
    public void testASecondChipWithoutAScreen() throws IOException
    {
        device(NO_SCREEN, NVIDIA, null, "auto");
        device(SCREEN, INTEL, "1", "on");
        assertThat(sleeps(), is(true));
    }

    @Test
    public void testThatAChipThatNeverSleepsIsUsed() throws IOException
    {
        device(SCREEN, INTEL, "1", "auto");
        device(SCREEN, NVIDIA, "0", "on");
        assertThat(sleeps(), is(false));
    }

    @Test
    public void testThatTheChipOfTheScreenIsUsed() throws IOException
    {
        device(SCREEN, NVIDIA, "1", "auto");
        assertThat(sleeps(), is(false));

        device(SCREEN, INTEL, "0", "auto");
        assertThat(sleeps(), is(false));
    }

    @Test
    public void testAComputerWithoutAChipOfNvidia() throws IOException
    {
        device(SCREEN, INTEL, "1", "auto");
        assertThat(sleeps(), is(false));
    }

    @Test
    public void testThatOtherDevicesDoNotCount() throws IOException
    {
        device(SCREEN, INTEL, "1", "auto");
        device(SOUND, NVIDIA, null, "auto");
        assertThat(sleeps(), is(false));
    }

    @Test
    public void testASystemThatDescribesNoDevices()
    {
        assertThat(SecondGraphicsChip.sleepsIn(folder.getRoot().toPath().resolve("missing")), is(false));
    }

    /** Only on a computer with two such chips. */
    @Test
    public void testThatAPageDoesNotAskTheLibraryOfNvidia() throws IOException
    {
        assumeThat(SWT.getPlatform(), is("gtk"));
        assumeThat(SecondGraphicsChip.sleepsIn(Path.of("/sys/bus/pci/devices")), is(true));

        Display display = TestBrowser.display();
        Shell shell = new Shell(display);
        try
        {
            List<ProcessHandle> before = ProcessHandle.current().children().toList();
            List<String> heard = new ArrayList<>();

            SandboxBrowser browser = new SandboxBrowser(shell);
            browser.provide("ppSay", arguments -> heard.add(arguments[0]));
            browser.show(browser.sandboxed("", "<!DOCTYPE html><html><body><script>ppFrame.call('ppSay','there');"
                            + "</script></body></html>"));
            assertThat(TestBrowser.runUntil(display, Duration.ofSeconds(10), () -> !heard.isEmpty()), is(true));

            List<ProcessHandle> pages = ProcessHandle.current().children()
                            .filter(child -> child.info().command().orElse("").endsWith("WebKitWebProcess"))
                            .filter(child -> !before.contains(child)).toList();
            assertThat(pages.size(), is(1));

            // the libraries the process has loaded
            String loaded = Files.readString(Path.of("/proc", String.valueOf(pages.get(0).pid()), "maps"));
            assertThat(loaded, containsString("libEGL.so"));
            assertThat(loaded, not(containsString("libEGL_nvidia")));
        }
        finally
        {
            shell.dispose();
        }
    }
}
