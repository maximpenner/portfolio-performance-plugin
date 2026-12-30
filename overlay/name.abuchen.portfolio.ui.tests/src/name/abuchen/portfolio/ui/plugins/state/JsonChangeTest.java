package name.abuchen.portfolio.ui.plugins.state;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;

import org.junit.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonParser;

@SuppressWarnings("nls")
public class JsonChangeTest
{
    private static String apply(String before, String after, String target)
    {
        return JsonChange.apply(json(before), json(after), json(target)).toString();
    }

    private static JsonElement json(String text)
    {
        return JsonParser.parseString(text);
    }

    @Test
    public void testWithoutAnotherChangeEverythingIsAsWanted()
    {
        for (String before : new String[] { "null", "1", "[1,2]", "{\"b\":1,\"a\":{\"x\":1}}" })
            for (String after : new String[] { "null", "2", "[2]", "{}", "{\"a\":{\"y\":2},\"b\":1}" })
                assertThat(before + " to " + after, apply(before, after, before), is(after));
    }

    @Test
    public void testWhatIsNotChangedStaysAsItIs()
    {
        assertThat(apply("{\"a\":1}", "{\"a\":1}", "{\"a\":2,\"b\":3}"), is("{\"a\":2,\"b\":3}"));
        assertThat(apply("{\"a\":1}", "{\"a\":1}", "null"), is("null"));
    }

    @Test
    public void testChangesOfDifferentKeysAreBothThere()
    {
        assertThat(apply("null", "{\"files\":{\"two\":{\"p\":2}}}", "{\"files\":{\"one\":{\"p\":1}}}"),
                        is("{\"files\":{\"one\":{\"p\":1},\"two\":{\"p\":2}}}"));
        assertThat(apply("{\"a\":1,\"b\":1}", "{\"a\":1,\"b\":2}", "{\"a\":3,\"b\":1}"), is("{\"a\":3,\"b\":2}"));
        assertThat(apply("{\"a\":1,\"b\":1}", "{\"b\":1}", "{\"a\":1,\"b\":3}"), is("{\"b\":3}"));
    }

    @Test
    public void testTheLastChangeOfAValueCounts()
    {
        assertThat(apply("{\"a\":1}", "{\"a\":2}", "{\"a\":3}"), is("{\"a\":2}"));
        assertThat(apply("{\"a\":[1]}", "{\"a\":[1,2]}", "{\"a\":[1,3]}"), is("{\"a\":[1,2]}"));
        assertThat(apply("{\"a\":1}", "[1]", "{\"a\":3}"), is("[1]"));
    }

    @Test
    public void testWhatWasDeletedDoesNotComeBack()
    {
        String before = "{\"files\":{\"one\":{\"p\":1},\"two\":{\"p\":2,\"q\":3}}}";
        String after = "{\"files\":{\"one\":{\"p\":1},\"two\":{\"p\":4,\"q\":3}}}";

        assertThat(apply(before, after, "null"), is("{\"files\":{\"two\":{\"p\":4}}}"));
        assertThat(apply(before, after, "{}"), is("{\"files\":{\"two\":{\"p\":4}}}"));
    }

    @Test
    public void testNothingThatIsHandedOverIsChanged()
    {
        JsonElement before = json("{\"a\":{\"x\":1}}");
        JsonElement after = json("{\"a\":{\"x\":2}}");
        JsonElement target = json("{\"a\":{\"x\":1,\"y\":1}}");

        assertThat(JsonChange.apply(before, after, target).toString(), is("{\"a\":{\"x\":2,\"y\":1}}"));
        assertThat(before + " " + after + " " + target,
                        is("{\"a\":{\"x\":1}} {\"a\":{\"x\":2}} {\"a\":{\"x\":1,\"y\":1}}"));
    }
}
