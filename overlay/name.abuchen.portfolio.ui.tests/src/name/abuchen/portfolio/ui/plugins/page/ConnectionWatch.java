package name.abuchen.portfolio.ui.plugins.page;

import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Collectors;

/**
 * Servers on this computer, each for one attempt to get out: a connection to
 * it is enough, no matter whether anything is sent.
 */
@SuppressWarnings("nls")
public final class ConnectionWatch implements AutoCloseable
{
    private static final byte[] ANSWER = ("HTTP/1.1 200 OK\r\nAccess-Control-Allow-Origin: *\r\n"
                    + "Content-Type: text/javascript\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                                    .getBytes(StandardCharsets.US_ASCII);

    private final List<ServerSocket> servers = new ArrayList<>();
    private final Set<Integer> connected = new TreeSet<>();

    public ConnectionWatch(int count) throws IOException
    {
        for (int index = 0; index < count; index++)
        {
            ServerSocket server = new ServerSocket(0, 10, InetAddress.getByName("127.0.0.1"));
            servers.add(server);

            int number = index;
            Thread thread = new Thread(() -> listen(number, server), "watch " + number);
            thread.setDaemon(true);
            thread.start();
        }
    }

    private void listen(int number, ServerSocket server)
    {
        while (!server.isClosed())
        {
            try (var socket = server.accept())
            {
                synchronized (connected)
                {
                    connected.add(number);
                }
                socket.setSoTimeout(200);
                socket.getInputStream().read(new byte[4096]);
                socket.getOutputStream().write(ANSWER);
            }
            catch (IOException ignore)
            {
                // closed, by this test or by the browser
            }
        }
    }

    /** @return the ports as a JSON list */
    public String ports()
    {
        return servers.stream().map(server -> String.valueOf(server.getLocalPort()))
                        .collect(Collectors.joining(",", "[", "]"));
    }

    /** @return the numbers of the attempts that got out */
    public Set<Integer> connected()
    {
        synchronized (connected)
        {
            return new TreeSet<>(connected);
        }
    }

    @Override
    public void close() throws IOException
    {
        for (ServerSocket server : servers)
            server.close();
    }
}
