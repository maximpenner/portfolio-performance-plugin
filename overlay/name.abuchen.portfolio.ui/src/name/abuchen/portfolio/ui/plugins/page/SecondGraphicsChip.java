package name.abuchen.portfolio.ui.plugins.page;

import java.io.IOException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;

import org.eclipse.swt.SWT;

import name.abuchen.portfolio.ui.PortfolioPlugin;

/**
 * The NVIDIA chip that many laptops have next to the one that draws the
 * screen. It sleeps when nothing uses it. On Linux, every browser asks each
 * graphics library of the system whether it can draw, the one of NVIDIA first.
 * That wakes the chip, which takes more than a second, for the answer that the
 * other chip draws the screen. A plugin that is opened after a pause would show
 * its page that much later.
 * <p>
 * The browsers are therefore told to ask only Mesa, the library of all other
 * chips.
 */
@SuppressWarnings("nls")
/* package */ final class SecondGraphicsChip
{
    /** read by libglvnd, which chooses the graphics library for a program */
    private static final String LIBRARIES = "__EGL_VENDOR_LIBRARY_FILENAMES";
    private static final String LIBRARY_FOLDERS = "__EGL_VENDOR_LIBRARY_DIRS";

    private static final Path MESA = Path.of("/usr/share/glvnd/egl_vendor.d/50_mesa.json");
    private static final Path DEVICES = Path.of("/sys/bus/pci/devices");

    private static final String NVIDIA = "0x10de";
    private static final String GRAPHICS = "0x03";

    private static boolean isDone;

    private SecondGraphicsChip()
    {
    }

    /**
     * To be called before a browser is made: the process of a page gets the
     * environment that Portfolio Performance has at that time.
     */
    static void leaveAsleep()
    {
        if (isDone)
            return;
        isDone = true;

        if (!"gtk".equals(SWT.getPlatform()) || !Files.exists(MESA) || !sleepsIn(DEVICES))
            return;

        // whoever has chosen a library keeps it
        if (System.getenv(LIBRARIES) != null || System.getenv(LIBRARY_FOLDERS) != null)
            return;

        try
        {
            // Java itself cannot change the environment
            Method setenv = Class.forName("org.eclipse.swt.internal.C").getMethod("setenv", byte[].class, byte[].class,
                            int.class);
            setenv.invoke(null, forC(LIBRARIES), forC(MESA.toString()), 1);
        }
        catch (ReflectiveOperationException e)
        {
            // the pages are only slower without it
            PortfolioPlugin.log(e);
        }
    }

    private static byte[] forC(String text)
    {
        return (text + '\0').getBytes(StandardCharsets.UTF_8);
    }

    /**
     * @param devices
     *            the folder in which Linux describes each device, in a folder of
     *            its own
     * @return true if there is a chip of NVIDIA that may sleep, and another one
     *         draws the screen
     */
    static boolean sleepsIn(Path devices)
    {
        boolean maySleep = false;
        boolean isSecond = false;

        try (DirectoryStream<Path> folders = Files.newDirectoryStream(devices))
        {
            for (Path device : folders)
            {
                if (!read(device, "class").startsWith(GRAPHICS))
                    continue;

                boolean isNvidia = NVIDIA.equals(read(device, "vendor"));
                if (isNvidia && "auto".equals(read(device, "power/control")))
                    maySleep = true;
                // the chip the computer has started its screen with
                if (!isNvidia && "1".equals(read(device, "boot_vga")))
                    isSecond = true;
            }
        }
        catch (IOException e)
        {
            return false;
        }

        return maySleep && isSecond;
    }

    /** @return empty if the device does not say it */
    private static String read(Path device, String name)
    {
        try
        {
            return Files.readString(device.resolve(name)).trim();
        }
        catch (IOException e)
        {
            return "";
        }
    }
}
