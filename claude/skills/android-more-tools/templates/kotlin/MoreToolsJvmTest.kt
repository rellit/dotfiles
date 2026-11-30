package MORETOOLS_PACKAGE // adjust: same package as MoreTools.kt; SELF_SLUG/SELF_NAME = this app in apps.ts

import java.io.File
import kotlin.random.Random
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * "Mehr Tools" (skill android-more-tools) for apps without Robolectric: the generated list read from the
 * source tree, where a tap goes, and the info every 7-10 starts. Needs a real `org.json` as testImplementation
 * (android.jar only has stubs).
 */
class MoreToolsTest {
    /** Every rellit tool (kind "app" in apps.ts) – keep in step with the table in the skill android-more-tools. */
    private val allTools = listOf("Somnus", "factr", "Wasserwaage", "Funkatlas", "Messwerk", "Zenit")
    private val selfName = "SELF_NAME" // adjust: this app's name in apps.ts

    /** Gradle runs unit tests in the module folder; the IDE sometimes in the project folder. */
    private val assets: File = listOf(File("src/main/assets"), File("app/src/main/assets"))
        .first { File(it, MoreTools.CATALOG).isFile }

    @Test
    fun bundledListHasOtherPublishedToolsButNotThisOne() {
        val catalog = MoreTools.parse(File(assets, MoreTools.CATALOG).readText())
        assertEquals("SELF_SLUG", catalog.selfSlug) // adjust: this app's slug in apps.ts
        val names = catalog.tools.map { it.name }
        assertTrue(names.isNotEmpty())
        assertTrue("not a rellit tool: ${names - allTools.toSet()}", (allTools - selfName).containsAll(names))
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
    fun aToolOpensThePlayStoreWithReferrerThenTheWeb() {
        val tool = RellitTool("wasserwaage", "de.timhaller.wasserwaage", "Wasserwaage")
        val query = "id=de.timhaller.wasserwaage&referrer=utm_source%3DSELF_SLUG%26utm_medium%3Dmore_tools"
        assertEquals(
            listOf("market://details?$query", "https://play.google.com/store/apps/details?$query"),
            MoreTools.links(tool, "SELF_SLUG"),
        )
    }

    @Test
    fun parsesMissingIconAndUnknownFields() {
        val catalog = MoreTools.parse(
            """{"self":{"slug":"SELF_SLUG"},"future":1,"tools":[{"slug":"x","package":"de.rellit.x","name":"X",
               "tag":{"de":"Etikett"},"description":{"en":"Text"},"icon":null,"extra":true}]}""",
        )
        val tool = catalog.tools.single()
        assertNull(tool.icon)
        assertEquals("", tool.tag("en"))
        assertEquals("Etikett", tool.tag("de"))
        assertEquals("Text", tool.description("de"))
    }

    @Test
    fun infoComesEverySevenToTenStartsUntilOptedOut() {
        val random = Random(7)
        var state = PromoState()
        val shownAt = mutableListOf<Int>()
        for (start in 1..200) {
            val (next, show) = MoreToolsPromo.next(state, random)
            if (show) shownAt += start
            state = next
        }
        val gaps = listOf(shownAt.first()) + shownAt.zipWithNext { a, b -> b - a }
        assertTrue("gaps $gaps", gaps.all { it in MoreToolsPromo.MIN_STARTS..MoreToolsPromo.MAX_STARTS })
        assertTrue(gaps.toSet().size > 1)
        val optedOut = state.copy(optedOut = true)
        assertEquals(optedOut to false, MoreToolsPromo.next(optedOut, random))
        assertFalse(MoreToolsPromo.next(optedOut, random).second)
    }
}
