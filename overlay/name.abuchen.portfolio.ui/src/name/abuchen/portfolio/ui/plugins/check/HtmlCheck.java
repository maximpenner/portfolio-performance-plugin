package name.abuchen.portfolio.ui.plugins.check;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import org.jsoup.parser.ParseError;
import org.jsoup.parser.Parser;

/**
 * Checks whether the output of a script is an HTML page. A browser shows
 * anything it is given and guesses what was meant; a plugin author is better
 * served by a list of the problems.
 */
public final class HtmlCheck
{
    /**
     * @param line
     *            line in the output, starting at 1
     * @param column
     *            column in that line, starting at 1
     * @param source
     *            the line, shortened to the part around the column
     */
    public record Problem(int line, int column, String message, String source)
    {
    }

    /**
     * @param isPage
     *            false if the output does not even start like an HTML page
     * @param problems
     *            what the parser reports, in the order of the output
     * @param isComplete
     *            false if there may be more problems than the listed ones
     */
    public record Result(boolean isPage, List<Problem> problems, boolean isComplete)
    {
        public boolean isValid()
        {
            return isPage && problems.isEmpty();
        }
    }

    private static final int MAX_PROBLEMS = 10;

    private static final int SOURCE_BEFORE = 80;
    private static final int SOURCE_AFTER = 40;

    private static final String BYTE_ORDER_MARK = "\uFEFF"; //$NON-NLS-1$
    private static final List<String> STARTS = List.of("<!doctype html", "<html"); //$NON-NLS-1$ //$NON-NLS-2$

    private HtmlCheck()
    {
    }

    public static Result of(String output)
    {
        // a byte order mark is not part of the page; the parser would take it
        // for text
        String html = output.startsWith(BYTE_ORDER_MARK) ? output.substring(1) : output;

        if (!startsLikeAPage(html))
            return new Result(false, List.of(), true);

        Parser parser = Parser.htmlParser().setTrackErrors(MAX_PROBLEMS);
        parser.parseInput(html, ""); //$NON-NLS-1$

        List<Problem> problems = new ArrayList<>();
        for (ParseError error : parser.getErrors())
            problems.add(problem(html, error));

        return new Result(true, problems, problems.size() < MAX_PROBLEMS);
    }

    private static boolean startsLikeAPage(String html)
    {
        String start = html.stripLeading();
        String lower = start.substring(0, Math.min(start.length(), 20)).toLowerCase(Locale.ROOT);

        return STARTS.stream().anyMatch(lower::startsWith);
    }

    private static Problem problem(String html, ParseError error)
    {
        int position = Math.clamp(error.getPosition(), 0, html.length());

        int line = 1;
        int lineStart = 0;
        for (int index = html.indexOf('\n'); index >= 0 && index < position; index = html.indexOf('\n', index + 1))
        {
            line++;
            lineStart = index + 1;
        }

        int lineEnd = html.indexOf('\n', position);
        if (lineEnd < 0)
            lineEnd = html.length();

        // a page can be one single line of many thousand characters
        int from = Math.max(lineStart, position - SOURCE_BEFORE);
        int to = Math.min(lineEnd, position + SOURCE_AFTER);

        StringBuilder source = new StringBuilder();
        if (from > lineStart)
            source.append("... "); //$NON-NLS-1$
        source.append(html, from, to);
        if (to < lineEnd)
            source.append(" ..."); //$NON-NLS-1$

        return new Problem(line, position - lineStart + 1, error.getErrorMessage(), source.toString().strip());
    }
}
