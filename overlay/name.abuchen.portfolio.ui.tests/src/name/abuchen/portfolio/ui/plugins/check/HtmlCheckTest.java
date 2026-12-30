package name.abuchen.portfolio.ui.plugins.check;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.is;

import org.junit.Test;

@SuppressWarnings("nls")
public class HtmlCheckTest
{
    private static final String PAGE = """
                    <!DOCTYPE html>
                    <html>
                    <head><meta charset="utf-8"><title>Page</title></head>
                    <body>
                    <p>A paragraph without its end tag
                    <table><tr><td>a cell without its end tag</table>
                    </body>
                    </html>
                    """;

    @Test
    public void testPageWithOptionalEndTagsIsValid()
    {
        HtmlCheck.Result result = HtmlCheck.of(PAGE);

        assertThat(result.isPage(), is(true));
        assertThat(result.problems(), is(empty()));
        assertThat(result.isValid(), is(true));
    }

    @Test
    public void testPageMayStartWithByteOrderMarkAndBlankLines()
    {
        assertThat(HtmlCheck.of("\uFEFF\n  " + PAGE).isValid(), is(true));
        assertThat(HtmlCheck.of("<HTML><head><title>t</title></head><body></body></HTML>").isValid(), is(true));
    }

    @Test
    public void testTextIsNoPage()
    {
        for (String output : new String[] { "", "Hello", "<p>only a part of a page</p>", "{\"json\": true}" })
        {
            HtmlCheck.Result result = HtmlCheck.of(output);

            assertThat(output, result.isPage(), is(false));
            assertThat(output, result.isValid(), is(false));
        }
    }

    @Test
    public void testEndTagWithoutStartTagIsFoundWithItsPosition()
    {
        HtmlCheck.Result result = HtmlCheck.of(PAGE.replace("<table>", "</span>\n<table>"));

        assertThat(result.isPage(), is(true));
        assertThat(result.isValid(), is(false));
        assertThat(result.problems(), hasSize(1));

        HtmlCheck.Problem problem = result.problems().get(0);
        assertThat(problem.line(), is(6));
        assertThat(problem.source(), containsString("</span>"));
    }

    @Test
    public void testOnlyTheFirstProblemsAreListed()
    {
        HtmlCheck.Result result = HtmlCheck.of(PAGE.replace("<table>", "</span>\n".repeat(50) + "<table>"));

        assertThat(result.isValid(), is(false));
        assertThat(result.isComplete(), is(false));
        assertThat(result.problems(), hasSize(10));
    }
}
