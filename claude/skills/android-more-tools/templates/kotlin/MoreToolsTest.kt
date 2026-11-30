package MORETOOLS_PACKAGE // adjust: same package as MoreTools.kt; SELF_SLUG/SELF_NAME = this app in apps.ts

import android.graphics.BitmapFactory
import androidx.test.core.app.ApplicationProvider
import com.google.common.truth.Truth.assertThat
import APP_NAMESPACE.BuildConfig // adjust: the app module's namespace
import kotlin.random.Random
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** "Mehr Tools" (skill android-more-tools): the generated list, where a tap goes, and the info every 7-10 starts. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "de-rDE") // add sdk = [..] like the app's other Robolectric tests, if it pins one
class MoreToolsTest {
    /** Every rellit tool (kind "app" in apps.ts) – keep in step with the table in the skill android-more-tools. */
    private val allTools = listOf("Somnus", "factr", "Wasserwaage", "Funkatlas", "Messwerk", "Zenit")
    private val selfName = "SELF_NAME" // adjust: this app's name in apps.ts

    private val ctx: android.content.Context = ApplicationProvider.getApplicationContext()

    @Test
    fun bundledListHasOtherPublishedToolsButNotThisOne() {
        val catalog = MoreTools.load(ctx.assets)!!
        assertThat(catalog.selfSlug).isEqualTo("SELF_SLUG") // adjust: this app's slug in apps.ts
        val names = catalog.tools.map { it.name }
        assertThat(names).isNotEmpty()
        assertThat(allTools - selfName).containsAtLeastElementsIn(names)
        assertThat(catalog.tools.map { it.packageName })
            .doesNotContain(BuildConfig.APPLICATION_ID.removeSuffix(".debug"))
        for (tool in catalog.tools) {
            assertThat(tool.tag("de")).isNotEmpty()
            assertThat(tool.description("en")).isNotEmpty()
            val icon = ctx.assets.open(tool.icon!!).use { BitmapFactory.decodeStream(it) }
            assertThat(icon.width).isEqualTo(192)
            assertThat(icon.height).isEqualTo(192)
        }
    }

    @Test
    fun aToolOpensThePlayStoreWithReferrerThenTheWeb() {
        val tool = RellitTool("wasserwaage", "de.timhaller.wasserwaage", "Wasserwaage")
        val query = "id=de.timhaller.wasserwaage&referrer=utm_source%3DSELF_SLUG%26utm_medium%3Dmore_tools"
        assertThat(MoreTools.links(tool, "SELF_SLUG")).containsExactly(
            "market://details?$query",
            "https://play.google.com/store/apps/details?$query",
        ).inOrder()
    }

    @Test
    fun parsesMissingIconAndUnknownFields() {
        val catalog = MoreTools.parse(
            """{"self":{"slug":"SELF_SLUG"},"future":1,"tools":[{"slug":"x","package":"de.rellit.x","name":"X",
               "tag":{"de":"Etikett"},"description":{"en":"Text"},"icon":null,"extra":true}]}""",
        )
        val tool = catalog.tools.single()
        assertThat(tool.icon).isNull()
        assertThat(tool.tag("en")).isEmpty()
        assertThat(tool.tag("de")).isEqualTo("Etikett")
        assertThat(tool.description("de")).isEqualTo("Text")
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
        assertThat(gaps.all { it in MoreToolsPromo.MIN_STARTS..MoreToolsPromo.MAX_STARTS }).isTrue()
        assertThat(gaps.toSet().size).isGreaterThan(1)
        val optedOut = state.copy(optedOut = true)
        assertThat(MoreToolsPromo.next(optedOut, random)).isEqualTo(optedOut to false)
    }

    @Test
    fun startsAreCountedAcrossLaunchesAndTheTickStopsTheInfo() {
        val shows = (1..10).count { MoreToolsPromo.registerStart(ctx, Random(it)) }
        assertThat(shows).isEqualTo(1)
        MoreToolsPromo.optOut(ctx)
        assertThat((1..30).none { MoreToolsPromo.registerStart(ctx) }).isTrue()
    }
}
