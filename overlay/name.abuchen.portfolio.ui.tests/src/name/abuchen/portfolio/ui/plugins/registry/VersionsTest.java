package name.abuchen.portfolio.ui.plugins.registry;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.hamcrest.Matchers.nullValue;

import java.io.IOException;
import java.io.StringReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.OffsetDateTime;
import java.util.Properties;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

@SuppressWarnings("nls")
public class VersionsTest
{
    @Rule
    public TemporaryFolder folder = new TemporaryFolder();

    /** as apply.sh writes them */
    private static Properties commits(String... lines) throws IOException
    {
        Properties commits = new Properties();
        commits.load(new StringReader(String.join("\n", lines)));
        return commits;
    }

    @Test
    public void testVersionAndCommitsAreReadAsApplyWritesThem() throws IOException
    {
        Versions versions = Versions.of("1.2.3", commits( //
                        "application.commit=0123abcd", //
                        "application.time=2026-12-26T10:20:50+01:00", //
                        "application.link=https://example.com/pp/commit/0123abcd", //
                        "overlay.version=4.5.6", //
                        "overlay.commit=4567cdef", //
                        "overlay.time=2026-12-28T09:00:00Z", //
                        "overlay.changed=true"), null);

        assertThat(versions.application(), is("1.2.3"));
        assertThat(versions.applicationCommit(), is(new Versions.Commit("0123abcd",
                        OffsetDateTime.parse("2026-12-26T10:20:50+01:00"), "https://example.com/pp/commit/0123abcd",
                        false)));
        assertThat(versions.overlay(), is("4.5.6"));
        assertThat(versions.overlayCommit(), is(new Versions.Commit("4567cdef",
                        OffsetDateTime.parse("2026-12-28T09:00:00Z"), null, true)));
    }

    @Test
    public void testWhatIsNotRecordedIsMissing() throws IOException
    {
        Versions nothing = Versions.of("1.2.3", new Properties(), null);
        assertThat(nothing.applicationCommit(), is(nullValue()));
        assertThat(nothing.overlay(), is(nullValue()));
        assertThat(nothing.overlayCommit(), is(nullValue()));
        assertThat(nothing.shared(), is(nullValue()));

        Versions noTime = Versions.of("1.2.3", commits("overlay.commit=4567cdef", "overlay.time=yesterday"), null);
        assertThat(noTime.overlayCommit(), is(new Versions.Commit("4567cdef", null, null, false)));
    }

    @Test
    public void testSharedVersionIsReadFromTheFolder() throws IOException
    {
        Path plugins = folder.getRoot().toPath();
        assertThat(Versions.of("1.2.3", new Properties(), plugins).shared(), is(nullValue()));

        Path file = plugins.resolve("shared/version.json");
        Files.createDirectories(file.getParent());
        Files.writeString(file, "{ \"version\": \"2.7.0\" }", StandardCharsets.UTF_8);
        assertThat(Versions.of("1.2.3", new Properties(), plugins).shared(), is("2.7.0"));

        Files.writeString(file, "{ broken", StandardCharsets.UTF_8);
        assertThat(Versions.of("1.2.3", new Properties(), plugins).shared(), is(nullValue()));
    }

    /** the tests run in a checkout that apply.sh has patched */
    @Test
    public void testThisBuildKnowsWhatItWasPatchedFrom()
    {
        Versions versions = Versions.read();

        assertThat(versions.application().matches("\\d+\\.\\d+\\.\\d+"), is(true));
        assertThat(versions.applicationCommit().hash().matches("[0-9a-f]{40,64}"), is(true));
        assertThat(versions.applicationCommit().time(), is(not(nullValue())));
        assertThat(versions.overlay().matches("\\d+\\.\\d+\\.\\d+"), is(true));
        assertThat(versions.shared(), is(not(nullValue())));
    }
}
