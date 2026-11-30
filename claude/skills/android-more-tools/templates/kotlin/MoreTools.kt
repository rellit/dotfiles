package MORETOOLS_PACKAGE // adjust: e.g. de.rellit.zenit.data.moretools (namespace + .moretools)

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.res.AssetManager
import android.graphics.BitmapFactory
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.core.content.edit
import androidx.core.net.toUri
import kotlin.random.Random
import org.json.JSONObject

/**
 * One rellit tool on "Mehr Tools": texts in German and English as in the app registry of rellit.de,
 * [icon] is the asset path of its Play Store icon (null: none on the build machine, the page shows the
 * initial). Only tools that are on Google Play are in the list.
 */
data class RellitTool(
    val slug: String,
    val packageName: String,
    val name: String,
    val tag: Map<String, String> = emptyMap(),
    val description: Map<String, String> = emptyMap(),
    val icon: String? = null,
) {
    fun tag(lang: String): String = tag[lang] ?: tag["en"].orEmpty()
    fun description(lang: String): String = description[lang] ?: description["en"].orEmpty()
}

/** The generated list: [selfSlug] is this app (Play referrer), [tools] the others in the order of apps.ts. */
data class ToolCatalog(val selfSlug: String, val tools: List<RellitTool>)

/**
 * "Mehr Tools" (skill android-more-tools; the same file in every rellit tool app). The list is
 * `assets/more_tools/catalog.json`, written at every build by `tools/more_tools.py` from rellit.de's app
 * registry (`kind: "app"`, `published: true`, this app apart). No network, no tracking: the only signal is
 * the Play referrer `utm_source=<this app>&utm_medium=more_tools` for the Play Console's acquisition report.
 */
object MoreTools {
    const val CATALOG = "more_tools/catalog.json"

    fun parse(text: String): ToolCatalog {
        val root = JSONObject(text)
        val list = root.optJSONArray("tools")
        val tools = (0 until (list?.length() ?: 0)).map { tool(list!!.getJSONObject(it)) }
        return ToolCatalog(root.optJSONObject("self")?.optString("slug").orEmpty(), tools)
    }

    private fun tool(o: JSONObject) = RellitTool(
        slug = o.getString("slug"),
        packageName = o.getString("package"),
        name = o.getString("name"),
        tag = o.optJSONObject("tag").strings(),
        description = o.optJSONObject("description").strings(),
        icon = if (o.isNull("icon")) null else o.optString("icon").ifEmpty { null },
    )

    private fun JSONObject?.strings(): Map<String, String> =
        this?.keys()?.asSequence()?.associateWith { getString(it) }.orEmpty()

    /** The list from the app's assets; null if it is missing or cannot be read. */
    fun load(assets: AssetManager): ToolCatalog? =
        runCatching { parse(assets.open(CATALOG).bufferedReader().use { it.readText() }) }.getOrNull()

    fun icon(assets: AssetManager, tool: RellitTool): ImageBitmap? {
        val path = tool.icon ?: return null
        return runCatching { assets.open(path).use { BitmapFactory.decodeStream(it) }?.asImageBitmap() }.getOrNull()
    }

    /** Play install referrer, URL-encoded: tells the Play Console that a user came from this app's list. */
    fun referrer(selfSlug: String): String = "utm_source%3D$selfSlug%26utm_medium%3Dmore_tools"

    /** Where a tap on [tool] goes, best first: the Play Store app, then the same page on the web. */
    fun links(tool: RellitTool, selfSlug: String): List<String> {
        val query = "id=${tool.packageName}&referrer=${referrer(selfSlug)}"
        return listOf("market://details?$query", "https://play.google.com/store/apps/details?$query")
    }

    /** Opens the first of [links] something on the phone can show; false if nothing can. */
    fun openFirst(context: Context, links: List<String>): Boolean {
        for (link in links) {
            try {
                context.startActivity(Intent(Intent.ACTION_VIEW, link.toUri()).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                return true
            } catch (_: ActivityNotFoundException) {
                // no Play Store or no browser: the next link
            }
        }
        return false
    }
}

/** Where the "Mehr Tools" info stands: starts since it was last shown, the start it comes at, opted out. */
data class PromoState(val starts: Int = 0, val showAt: Int = 0, val optedOut: Boolean = false)

/**
 * The "Mehr Tools" info: every 7 to 10 app starts (drawn anew each time) the list comes up as a dialog,
 * until the user ticks "Nicht mehr anzeigen". [next] is the pure rule, [registerStart] keeps the state in
 * SharedPreferences.
 */
object MoreToolsPromo {
    const val MIN_STARTS = 7
    const val MAX_STARTS = 10
    private const val PREFS = "more_tools_promo"
    private const val KEY_STARTS = "starts"
    private const val KEY_SHOW_AT = "show_at"
    private const val KEY_OPTED_OUT = "opted_out"

    private fun draw(random: Random) = random.nextInt(MIN_STARTS, MAX_STARTS + 1)

    /** One app start: the new state and whether the info comes up now. */
    fun next(state: PromoState, random: Random): Pair<PromoState, Boolean> {
        if (state.optedOut) return state to false
        val showAt = if (state.showAt in MIN_STARTS..MAX_STARTS) state.showAt else draw(random)
        val starts = state.starts + 1
        return if (starts >= showAt) PromoState(0, draw(random)) to true else PromoState(starts, showAt) to false
    }

    /** Counts one app start; true if the info should come up now. */
    fun registerStart(context: Context, random: Random = Random.Default): Boolean {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val state = PromoState(
            prefs.getInt(KEY_STARTS, 0),
            prefs.getInt(KEY_SHOW_AT, 0),
            prefs.getBoolean(KEY_OPTED_OUT, false),
        )
        val (next, show) = next(state, random)
        if (next != state) {
            prefs.edit {
                putInt(KEY_STARTS, next.starts)
                putInt(KEY_SHOW_AT, next.showAt)
            }
        }
        return show
    }

    /** "Nicht mehr anzeigen": the info never comes again; the entry in the settings stays. */
    fun optOut(context: Context) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit { putBoolean(KEY_OPTED_OUT, true) }
    }
}
