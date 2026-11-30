package MORETOOLS_PACKAGE // adjust: same package as MoreTools.kt; SELF_SLUG/SELF_NAME = this app in apps.ts

import android.graphics.BitmapFactory
import androidx.test.core.app.ApplicationProvider
import com.google.common.truth.Truth.assertThat
import APP_NAMESPACE.BuildConfig // adjust: the app module's namespace
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** "Mehr Tools" (DECISIONS.md#more-tools): the generated list in the assets and where a tap goes. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "de-rDE") // add sdk = [..] like the app's other Robolectric tests, if it pins one
class MoreToolsTest {
    /** Every rellit tool (kind "app" in apps.ts) – keep in step with the table in the skill android-more-tools. */
    private val allTools = listOf("Somnus", "factr", "Wasserwaage", "Funkatlas", "Messwerk", "Zenit")
    private val selfName = "SELF_NAME" // adjust: this app's name in apps.ts

    private val ctx: android.content.Context = ApplicationProvider.getApplicationContext()

    @Test
    fun bundledListHasTheOtherToolsButNotThisOne() {
        val catalog = MoreTools.load(ctx.assets)!!
        assertThat(catalog.selfSlug).isEqualTo("SELF_SLUG") // adjust: this app's slug in apps.ts
        val names = catalog.tools.map { it.name }
        assertThat(names).containsAtLeastElementsIn(allTools - selfName)
        assertThat(names).doesNotContain(selfName)
        assertThat(catalog.tools.map { it.packageName })
            .doesNotContain(BuildConfig.APPLICATION_ID.removeSuffix(".debug"))
        // published ones first, so the list starts with what can be installed today
        val firstUnpublished = catalog.tools.indexOfFirst { !it.published }
        if (firstUnpublished >= 0) assertThat(catalog.tools.drop(firstUnpublished).none { it.published }).isTrue()
        for (tool in catalog.tools) {
            assertThat(tool.tag("de")).isNotEmpty()
            assertThat(tool.description("en")).isNotEmpty()
            val icon = ctx.assets.open(tool.icon!!).use { BitmapFactory.decodeStream(it) }
            assertThat(icon.width).isEqualTo(192)
            assertThat(icon.height).isEqualTo(192)
        }
    }

    @Test
    fun publishedToolOpensThePlayStoreWithReferrerThenTheWeb() {
        val tool = RellitTool("wasserwaage", "de.timhaller.wasserwaage", "Wasserwaage", published = true)
        val query = "id=de.timhaller.wasserwaage&referrer=utm_source%3DSELF_SLUG%26utm_medium%3Dmore_tools"
        assertThat(MoreTools.links(tool, "SELF_SLUG", "de")).containsExactly(
            "market://details?$query",
            "https://play.google.com/store/apps/details?$query",
        ).inOrder()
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
        assertThat(MoreTools.links(tool, "SELF_SLUG", "de")).containsExactly("https://funkatlas.rellit.de")
        assertThat(MoreTools.links(tool, "SELF_SLUG", "en")).containsExactly("https://funkatlas.rellit.de/en")
        assertThat(MoreTools.links(tool, "SELF_SLUG", "fr")).containsExactly("https://funkatlas.rellit.de/en")
    }

    @Test
    fun parsesMissingIconAndUnknownFields() {
        val catalog = MoreTools.parse(
            """{"self":{"slug":"SELF_SLUG"},"future":1,"tools":[{"slug":"x","package":"de.rellit.x","name":"X",
               "tag":{"de":"Etikett"},"description":{"en":"Text"},"published":false,"web":{},"icon":null,
               "extra":true}]}""",
        )
        val tool = catalog.tools.single()
        assertThat(tool.icon).isNull()
        assertThat(tool.tag("en")).isEmpty()
        assertThat(tool.tag("de")).isEqualTo("Etikett")
        assertThat(tool.description("de")).isEqualTo("Text")
        assertThat(tool.web("de")).isEqualTo("https://x.rellit.de")
    }
}
