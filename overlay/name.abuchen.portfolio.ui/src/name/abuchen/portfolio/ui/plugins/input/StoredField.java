package name.abuchen.portfolio.ui.plugins.input;

import java.lang.reflect.Field;

/**
 * Reads a field of an object of the file as it is stored.
 * <p/>
 * Some getters of PP create an empty object where the file has none, for
 * example {@code Security#getAttributes()}, and PP writes that object with
 * the next save. Building the input must leave the file as it is, so these
 * fields are read without their getter.
 */
/* package */ final class StoredField
{
    private StoredField()
    {
    }

    /**
     * @param missing
     *            what to return if the file has no value
     * @throws IllegalStateException
     *             if the object has no such field: PP has changed
     */
    @SuppressWarnings("unchecked")
    /* package */ static <T> T of(Object owner, String name, T missing)
    {
        for (Class<?> type = owner.getClass(); type != null; type = type.getSuperclass())
        {
            for (Field field : type.getDeclaredFields())
            {
                if (field.getName().equals(name))
                {
                    Object value = read(field, owner);
                    return value != null ? (T) value : missing;
                }
            }
        }

        throw new IllegalStateException(owner.getClass().getName() + " has no field " + name); //$NON-NLS-1$
    }

    private static Object read(Field field, Object owner)
    {
        try
        {
            field.setAccessible(true); // NOSONAR the only way to read without creating
            return field.get(owner);
        }
        catch (IllegalAccessException | RuntimeException e)
        {
            throw new IllegalStateException(e);
        }
    }
}
