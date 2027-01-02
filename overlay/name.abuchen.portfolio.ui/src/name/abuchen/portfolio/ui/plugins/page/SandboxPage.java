package name.abuchen.portfolio.ui.plugins.page;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Collection;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import com.google.gson.Gson;

/**
 * The sandbox around what comes from a plugin. A plugin gets the data of a
 * file, so whatever it does must not reach the network, the disk or the
 * application.
 * <p>
 * The browser shows a page of Portfolio Performance, and in it a frame with
 * the page of the plugin. Three things hold the plugin in the frame:
 * <ul>
 * <li>the frame has the attribute "sandbox": it may run scripts and nothing
 * else. It cannot reach the page around it, leave, open a window or save a
 * file;</li>
 * <li>a policy, the first element of the frame, forbids to load anything;</li>
 * <li>what the policy does not cover is taken away by "sandbox-frame.js" for
 * scripts, and by {@link #harmless} for the HTML of the page.</li>
 * </ul>
 * The frame can only send messages. The outer page, "sandbox-page.js", passes
 * them on to the functions that Portfolio Performance has named for it.
 */
@SuppressWarnings("nls")
public final class SandboxPage
{
    private static final String NOTHING = "default-src 'none'; form-action 'none'; base-uri 'none'; ";

    /** for the page of a plugin; "data:" is content written in the page itself */
    private static final String PLUGIN = NOTHING + "script-src 'unsafe-inline' 'unsafe-eval'; "
                    + "style-src 'unsafe-inline'; img-src data: blob:; font-src data:; webrtc 'block'; "
                    + "require-trusted-types-for 'script'; trusted-types default";

    /**
     * A second policy for the page of a plugin; what one of them forbids is
     * forbidden. Only a script written in the page is marked like this, and so
     * a "javascript:" address does not run, whose result would replace the
     * page. The mark alone would also allow a script from the internet, which
     * the first policy forbids. It is no secret: the plugin may run scripts.
     */
    private static final String MARKED_SCRIPTS = "script-src 'nonce-pp' 'unsafe-eval'";

    private static final String MARK = " nonce=pp";

    /** for the page that runs Python; the plugin is in a worker, which has the same policy */
    private static final String PYTHON = NOTHING + "script-src 'unsafe-inline' 'wasm-unsafe-eval' blob:; "
                    + "worker-src blob:";

    /**
     * For the page around the frame. The frame inherits it, so it allows what
     * one of the two needs. "swt:" is how a page calls Portfolio Performance
     * on Linux; the policies above do not allow it.
     */
    private static final String OUTER = NOTHING
                    + "script-src 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' blob:; worker-src blob:; "
                    + "style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src swt:";

    /** the frame has the size of the browser and scrolls itself */
    private static final String STYLE = "<style>html,body{margin:0;height:100%;overflow:hidden}"
                    + "iframe{display:block;border:0;width:100%;height:100%}</style>";

    /**
     * Elements that connect to a server ahead of time, or that contain another
     * page. An element has its name in the HTML as it is, never encoded.
     */
    private static final Pattern FORBIDDEN = Pattern.compile(
                    "<(?=(?:link|iframe|frame|frameset|fencedframe|portal|object|embed)[\\s/>])",
                    Pattern.CASE_INSENSITIVE);

    /**
     * With the attributes a script in the page can have, written so that there
     * is no doubt about them; a script that differs does not run.
     */
    private static final Pattern SCRIPT = Pattern.compile("<script(?=[\\s/>])"
                    + "((?:\\s+(?:type|id|class|data-[a-z-]+)(?:=\"[^\"<>&]*\")?)*\\s*>)?",
                    Pattern.CASE_INSENSITIVE);

    /** a list of addresses to load ahead of time, written as a script */
    private static final Pattern SPECULATION = Pattern.compile("speculation", Pattern.CASE_INSENSITIVE);

    private static final Gson GSON = new Gson();

    private SandboxPage()
    {
    }

    /**
     * @param style
     *            style element for the page around the frame, which is seen
     *            until the page of the plugin is drawn
     * @param html
     *            the page of the plugin
     * @param functions
     *            the functions of Portfolio Performance the page may have
     *            called
     */
    public static String ofPlugin(String style, String html, Collection<String> functions) throws IOException
    {
        return of(policy(PLUGIN) + policy(MARKED_SCRIPTS), style, harmless(html), functions);
    }

    /**
     * @param html
     *            the page that runs Python; written by Portfolio Performance,
     *            with nothing of a plugin in it, so it is taken as it is
     */
    public static String ofPython(String html, Collection<String> functions) throws IOException
    {
        return of(policy(PYTHON), "", html, functions);
    }

    private static String of(String policies, String style, String html, Collection<String> functions)
                    throws IOException
    {
        // the policies come first: they hold for what follows them
        String frame = "<!DOCTYPE html>" + policies + "<meta charset=\"utf-8\">"
                        + "<meta http-equiv=\"x-dns-prefetch-control\" content=\"off\">"
                        + "<script" + MARK + ">" + resource(SandboxPage.class, "sandbox-frame.js") + "</script>"
                        + html;

        StringBuilder page = new StringBuilder(frame.length() + 16 * 1024);
        page.append("<!DOCTYPE html><html><head>").append(policy(OUTER)).append("<meta charset=\"utf-8\">");
        page.append(style).append(STYLE).append("</head><body>");
        page.append("<iframe id=\"pp-frame\" sandbox=\"allow-scripts\" srcdoc=\"");
        appendEscaped(page, frame);
        page.append("\"></iframe><script>").append(resource(SandboxPage.class, "sandbox-page.js"));
        page.append("ppSandbox.allow(").append(GSON.toJson(functions)).append(");</script></body></html>");
        return page.toString();
    }

    private static String policy(String policy)
    {
        return "<meta http-equiv=\"Content-Security-Policy\" content=\"" + policy + "\">";
    }

    /**
     * The HTML without the elements that are not covered by the policy: the
     * start of their tags becomes text. The scripts are marked for the policy.
     */
    /* package */ static String harmless(String html)
    {
        String text = FORBIDDEN.matcher(html).replaceAll("&lt;");

        Matcher matcher = SCRIPT.matcher(text);
        StringBuilder result = new StringBuilder(text.length() + 256);
        while (matcher.find())
        {
            String attributes = matcher.group(1);
            boolean isScript = attributes != null && !SPECULATION.matcher(attributes).find();
            matcher.appendReplacement(result, Matcher.quoteReplacement(
                            isScript ? "<script" + MARK + attributes : "&lt;script"));
            if (!isScript && attributes != null)
                result.append(attributes);
        }
        matcher.appendTail(result);

        return result.toString();
    }

    private static void appendEscaped(StringBuilder page, String text)
    {
        int done = 0;
        for (int index = 0; index < text.length(); index++)
        {
            char sign = text.charAt(index);
            if (sign != '&' && sign != '"')
                continue;

            page.append(text, done, index).append(sign == '&' ? "&amp;" : "&quot;");
            done = index + 1;
        }
        page.append(text, done, text.length());
    }

    /** @return the content of a file next to a class */
    public static String resource(Class<?> owner, String name) throws IOException
    {
        return new String(resourceBytes(owner, name), StandardCharsets.UTF_8);
    }

    /** @return the bytes of a file next to a class */
    public static byte[] resourceBytes(Class<?> owner, String name) throws IOException
    {
        try (InputStream stream = owner.getResourceAsStream(name))
        {
            if (stream == null)
                throw new IOException("Missing resource: " + name);

            return stream.readAllBytes();
        }
    }
}
