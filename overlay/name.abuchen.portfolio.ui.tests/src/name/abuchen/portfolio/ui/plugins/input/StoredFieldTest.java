package name.abuchen.portfolio.ui.plugins.input;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.Assert.assertThrows;

import java.util.List;

import org.junit.Test;

import name.abuchen.portfolio.model.Attributes;
import name.abuchen.portfolio.model.Security;
import name.abuchen.portfolio.model.SecurityEvent;
import name.abuchen.portfolio.money.CurrencyUnit;

@SuppressWarnings("nls")
public class StoredFieldTest
{
    private static class Base
    {
        @SuppressWarnings("unused")
        private String inherited = "from the base";
    }

    private static class Derived extends Base
    {
    }

    @Test
    public void testAFieldWithoutValueStaysWithoutValue()
    {
        Security security = new Security("Example AG", CurrencyUnit.EUR);

        assertThat(StoredField.<Attributes>of(security, "attributes", null), is(nullValue()));
        assertThat(StoredField.<List<SecurityEvent>>of(security, "events", List.of()), is(List.of()));

        // the getter of PP creates the object, which is why it is not used
        Attributes created = security.getAttributes();
        assertThat(StoredField.<Attributes>of(security, "attributes", null), is(created));
    }

    @Test
    public void testAFieldOfABaseClassIsFound()
    {
        assertThat(StoredField.<String>of(new Derived(), "inherited", null), is("from the base"));
    }

    @Test
    public void testAFieldThatDoesNotExistIsAnError()
    {
        Security security = new Security("Example AG", CurrencyUnit.EUR);

        assertThrows(IllegalStateException.class, () -> StoredField.of(security, "noSuchField", null));
    }
}
