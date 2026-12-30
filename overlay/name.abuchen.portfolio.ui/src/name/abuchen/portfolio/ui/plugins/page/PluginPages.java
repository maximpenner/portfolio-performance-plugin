package name.abuchen.portfolio.ui.plugins.page;

import java.nio.file.Path;
import java.text.MessageFormat;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;

import name.abuchen.portfolio.money.Values;
import name.abuchen.portfolio.ui.plugins.PluginMessages;
import name.abuchen.portfolio.ui.plugins.check.HtmlCheck;
import name.abuchen.portfolio.ui.plugins.registry.SharedAssets;
import name.abuchen.portfolio.ui.plugins.runner.ScriptRunner;

/**
 * Pages shown instead of the result of a script: its errors. Also what all
 * pages of the application itself have in common. Colors and font come from
 * the theme that the view adds to every page.
 */
@SuppressWarnings("nls")
public final class PluginPages
{
    private static final String STYLE = """
                    <style>
                      /* less strong than the red of the dark theme, as in pp-elements.css; else that red */
                      :root { --error: var(--pp-red-foreground); }
                      @supports (color: oklch(from red l c h)) {
                        :root { --error: oklch(from var(--pp-red-foreground) l min(c, 0.13) h); }
                      }
                      body { margin: 2em; }
                      a { color: var(--pp-hyperlink); }
                      h1 { font-size: 1.3em; }
                      h1.error { color: var(--error); }
                      h2 { font-size: 1em; margin-top: 1.5em; }
                      pre { border: 1px solid var(--pp-gray-foreground); border-radius: 4px; padding: 0.8em;
                            white-space: pre-wrap; overflow-wrap: anywhere; }
                      .script, .path { color: var(--pp-gray-foreground); font-size: 0.9em; }
                      .problem { color: var(--error); }
                      .note { color: var(--pp-gray-foreground); font-size: 0.9em; }
                      td pre { margin: 0.4em 0 0 0; }
                      td.position { white-space: nowrap; }
                      table { border-collapse: collapse; margin-top: 1.5em; }
                      th, td { text-align: left; vertical-align: top; padding: 0.4em 1.5em 0.4em 0;
                               border-bottom: 1px solid color-mix(in srgb, var(--pp-foreground) 15%, transparent); }
                      th { color: var(--pp-gray-foreground); }
                    </style>
                    """;

    /** more of an output helps nobody and slows the browser down */
    private static final int MAX_OUTPUT = 10_000;

    private PluginPages()
    {
    }

    public static String emptyOutput(Path script, ScriptRunner.Result result)
    {
        return failure(script, PluginMessages.PageEmptyOutput, "", result.stdout(), result.stderr());
    }

    public static String failed(Path script, ScriptRunner.Result result, long timeoutSeconds)
    {
        String reason = switch (result.end())
        {
            case TIMED_OUT -> MessageFormat.format(PluginMessages.PageErrorTimeout, timeoutSeconds);
            case TOO_MUCH_OUTPUT -> MessageFormat.format(PluginMessages.PageErrorTooMuchOutput,
                            ScriptRunner.MAX_OUTPUT_BYTES / (1024 * 1024));
            default -> MessageFormat.format(PluginMessages.PageErrorExitCode, result.exitCode());
        };

        return failure(script, reason, "", result.stdout(), result.stderr());
    }

    /** In place of a page whose process is gone. */
    public static String ended()
    {
        return page("<p class=\"problem\">" + escape(PluginMessages.PageEnded) + "</p>");
    }

    /** The script ran, but the files it has written cannot be kept. */
    public static String outputNotSaved(Path script, ScriptRunner.Result result, Exception error)
    {
        return failure(script, PluginMessages.PageErrorOutput, cause(error.getMessage()), "", result.stderr());
    }

    public static String notStarted(Path script, Exception error)
    {
        return failure(script, PluginMessages.PageErrorStart, cause(error.getMessage()), "", "");
    }

    /** The script was not run, because there was nothing to hand to it. */
    public static String inputFailed(Path script, Exception error)
    {
        return failure(script, PluginMessages.PageErrorInput, cause(String.valueOf(error)), "", "");
    }

    /**
     * @param check
     *            the problems of the output; must not be valid
     */
    public static String invalidHtml(Path script, ScriptRunner.Result result, HtmlCheck.Result check)
    {
        if (!check.isPage())
            return failure(script, PluginMessages.PageErrorNotHtml, "", result.stdout(), result.stderr());

        StringBuilder problems = new StringBuilder();
        problems.append("<h2>").append(escape(PluginMessages.PageErrorProblems)).append("</h2>");
        problems.append("<table>");

        for (HtmlCheck.Problem problem : check.problems())
        {
            String position = MessageFormat.format(PluginMessages.PageErrorPosition,
                            String.valueOf(problem.line()), String.valueOf(problem.column()));

            problems.append("<tr><td class=\"position\">").append(escape(position)).append("</td>");
            problems.append("<td>").append(escape(problem.message()));
            // the end of the output has no line to show
            if (!problem.source().isBlank())
                problems.append("<pre>").append(escape(problem.source())).append("</pre>");
            problems.append("</td></tr>");
        }

        problems.append("</table>");

        if (!check.isComplete())
            note(problems, MessageFormat.format(PluginMessages.PageErrorProblemsMore, check.problems().size()));

        return failure(script, PluginMessages.PageErrorInvalidHtml, problems.toString(), result.stdout(),
                        result.stderr());
    }

    /** What Portfolio Performance itself reports, as opposed to the output of the script. */
    private static String cause(String message)
    {
        return message == null || message.isBlank() ? "" : "<pre>" + escape(message) + "</pre>";
    }

    /**
     * @param details
     *            HTML shown below the reason; may be empty
     */
    private static String failure(Path script, String reason, String details, String stdout, String stderr)
    {
        StringBuilder body = new StringBuilder();
        body.append("<h1 class=\"error\">").append(escape(PluginMessages.PageErrorTitle)).append("</h1>");
        body.append("<p>").append(escape(reason)).append("</p>");
        body.append("<p class=\"script\">").append(escape(script.toString())).append("</p>");
        body.append(details);

        output(body, PluginMessages.PageErrorStderr, stderr);
        output(body, PluginMessages.PageErrorStdout, stdout);

        return page(body.toString());
    }

    private static void output(StringBuilder body, String title, String text)
    {
        if (text.isBlank())
            return;

        boolean isShortened = text.length() > MAX_OUTPUT;

        body.append("<h2>").append(escape(title)).append("</h2>");
        body.append("<pre>").append(escape(isShortened ? text.substring(0, MAX_OUTPUT) : text)).append("</pre>");

        if (isShortened)
            note(body, MessageFormat.format(PluginMessages.PageErrorShortened, text.length() - MAX_OUTPUT));
    }

    static void header(StringBuilder body, String... titles)
    {
        body.append("<thead><tr>");
        for (String title : titles)
            body.append("<th>").append(escape(title)).append("</th>");
        body.append("</tr></thead>");
    }

    static void cell(StringBuilder body, String text)
    {
        body.append("<td>").append(escape(text)).append("</td>");
    }

    /** @return the time in the time zone of this computer, written like every time in the application */
    static String format(Instant time)
    {
        return Values.DateTime.format(LocalDateTime.ofInstant(time, ZoneId.systemDefault()));
    }

    static void path(StringBuilder body, Path file)
    {
        body.append("<span class=\"path\">").append(escape(file.toString())).append("</span>");
    }

    static void note(StringBuilder body, String text)
    {
        body.append("<p class=\"note\">").append(escape(text)).append("</p>");
    }

    static void problem(StringBuilder body, String message)
    {
        body.append("<p class=\"problem\">").append(escape(message)).append("</p>");
    }

    /**
     * Adds nothing if there are no problems.
     *
     * @param message
     *            what the problems have in common
     */
    static void problems(StringBuilder body, String message, List<String> problems)
    {
        if (problems.isEmpty())
            return;

        problem(body, message);
        body.append("<ul>");
        for (String detail : problems)
            body.append("<li class=\"problem\">").append(escape(detail)).append("</li>");
        body.append("</ul>");
    }

    static String page(String body)
    {
        return page("", body, SharedAssets.NONE);
    }

    /**
     * @param style
     *            the style element of the page; may be empty
     * @param elements
     *            the graphical elements the page is made with; their style
     *            comes after the one of this class, which is left if there are
     *            none
     */
    static String page(String style, String body, SharedAssets elements)
    {
        StringBuilder page = new StringBuilder("<!DOCTYPE html><html><head><meta charset=\"utf-8\">").append(STYLE);
        elements.styles().forEach(sheet -> page.append(style(sheet)));
        page.append(style).append("</head><body>").append(body);
        // an element can be made only when its content is there
        elements.scripts().forEach(script -> page.append(script(script)));
        return page.append("</body></html>").toString();
    }

    /** @return the element with the content of a style sheet */
    static String style(String content)
    {
        return "<style>" + keepOpen(content, "style") + "</style>";
    }

    /** @return the element with the content of a script */
    static String script(String content)
    {
        return "<script>" + keepOpen(content, "script") + "</script>";
    }

    /** a closing tag inside the text of a file would end the element early */
    private static String keepOpen(String content, String tag)
    {
        return content.replaceAll("(?i)</(" + tag + ")", "<\\\\/$1");
    }

    static String escape(String text)
    {
        StringBuilder escaped = new StringBuilder(text.length() + 16);

        for (int index = 0; index < text.length(); index++)
        {
            char c = text.charAt(index);

            switch (c)
            {
                case '&' -> escaped.append("&amp;");
                case '<' -> escaped.append("&lt;");
                case '>' -> escaped.append("&gt;");
                case '"' -> escaped.append("&quot;");
                case '\n', '\r', '\t' -> escaped.append(c);
                // a script can print anything, also what no page may contain
                default -> escaped.append(Character.isISOControl(c) ? '\uFFFD' : c);
            }
        }

        return escaped.toString();
    }
}
