package MORETOOLS_PACKAGE // adjust: same package as MoreTools.kt; SELF_SLUG/SELF_NAME = this app in apps.ts

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * "Mehr Tools" (skill android-more-tools) for apps without Robolectric: the generated list read from the
 * source tree and where a tap goes. Needs a real `org.json` as testImplementation (android.jar only has stubs).
 */
class MoreToolsTest {
    /** Every rellit tool (kind "app" in apps.ts) – keep in step with the table in the skill android-more-tools. */
    private val allTools = listOf("Somnus", "factr", "Wasserwaage", "Funkatlas", "Messwerk", "Zenit")
    private val selfName = "SELF_NAME" // adjust: this app's name in apps.ts

    /** Gradle runs unit tests in the module folder; the IDE sometimes in the project folder. */
    private val assets: File = listOf(File("src/main/assets"), File("app/src/main/assets"))
        .first { File(it, MoreTools.CATALOG).isFile }

    @Test
    fun bundledListHasTheOtherToolsButNotThisOne() {
        val catalog = MoreTools.parse(File(assets, MoreTools.CATALOG).readText())
        assertEquals("SELF_SLUG", catalog.selfSlug) // adjust: this app's slug in apps.ts
        val names = catalog.tools.map { it.name }
        assertTrue("missing: ${allTools - selfName - names.toSet()}", names.containsAll(allTools - selfName))
        assertFalse(selfName in names)
        // published ones first, so the list starts with what can be installed today
        val firstUnpublished = catalog.tools.indexOfFirst { !it.published }
        if (firstUnpublished >= 0) assertTrue(catalog.tools.drop(firstUnpublished).none { it.published })
        for (tool in catalog.tools) {
            assertTrue(tool.tag("de").isNotEmpty())
            assertTrue(tool.description("en").isNotEmpty())
            val path = tool.icon
            assertNotNull("${tool.slug}: icon", path)
            val header = File(assets, path!!).readBytes()
            val webp = header.size > 12 && String(header, 0, 4) == "RIFF" && String(header, 8, 4) == "WEBP"
            assertTrue("${tool.slug}: WebP icon", webp)
        }
    }

    @Test
    fun publishedToolOpensThePlayStoreWithReferrerThenTheWeb() {
        val tool = RellitTool("wasserwaage", "de.timhaller.wasserwaage", "Wasserwaage", published = true)
        val query = "id=de.timhaller.wasserwaage&referrer=utm_source%3DSELF_SLUG%26utm_medium%3Dmore_tools"
        assertEquals(
            listOf("market://details?$query", "https://play.google.com/store/apps/details?$query"),
            MoreTools.links(tool, "SELF_SLUG", "de"),
        )
    }

    @Test
    fun unpublishedToolOpensItsProductPageInTheAppLanguage() {
        val tool = RellitTool(
            "funkatlas",
            "de.rellit.funkatlas",
            "Funkatlas",
            published = false,
            web = mapOf("de" to "https://funkatlas.rellit.de", "en" to "https://funkatlas.rellit.de/en"),
        )
        assertEquals(listOf("https://funkatlas.rellit.de"), MoreTools.links(tool, "SELF_SLUG", "de"))
        assertEquals(listOf("https://funkatlas.rellit.de/en"), MoreTools.links(tool, "SELF_SLUG", "en"))
        assertEquals(listOf("https://funkatlas.rellit.de/en"), MoreTools.links(tool, "SELF_SLUG", "fr"))
    }

    @Test
    fun parsesMissingIconAndUnknownFields() {
        val catalog = MoreTools.parse(
            """{"self":{"slug":"SELF_SLUG"},"future":1,"tools":[{"slug":"x","package":"de.rellit.x","name":"X",
               "tag":{"de":"Etikett"},"description":{"en":"Text"},"published":false,"web":{},"icon":null,
               "extra":true}]}""",
        )
        val tool = catalog.tools.single()
        assertNull(tool.icon)
        assertEquals("", tool.tag("en"))
        assertEquals("Etikett", tool.tag("de"))
        assertEquals("Text", tool.description("de"))
        assertEquals("https://x.rellit.de", tool.web("de"))
    }
}
