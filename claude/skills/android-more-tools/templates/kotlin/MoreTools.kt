package MORETOOLS_PACKAGE // adjust: e.g. de.rellit.zenit.data.moretools (namespace + .moretools)

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.res.AssetManager
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import org.json.JSONObject

/**
 * One rellit tool on "Mehr Tools": texts in German and English as in the app registry of rellit.de,
 * [icon] is the asset path of its Play Store icon (null: none on the build machine, the page shows the
 * initial). [published] = on Google Play; until then a tap opens the product page [web].
 */
data class RellitTool(
    val slug: String,
    val packageName: String,
    val name: String,
    val tag: Map<String, String> = emptyMap(),
    val description: Map<String, String> = emptyMap(),
    val published: Boolean = false,
    val web: Map<String, String> = emptyMap(),
    val icon: String? = null,
) {
    fun tag(lang: String): String = tag[lang] ?: tag["en"].orEmpty()
    fun description(lang: String): String = description[lang] ?: description["en"].orEmpty()
    fun web(lang: String): String = web[lang] ?: web["en"] ?: "https://$slug.rellit.de"
}

/** The generated list: [selfSlug] is this app (Play referrer), [tools] the others, published ones first. */
data class ToolCatalog(val selfSlug: String, val tools: List<RellitTool>)

/**
 * "Mehr Tools" (skill android-more-tools; the same file in every rellit tool app). The list is
 * `assets/more_tools/catalog.json`, written at every build by `tools/more_tools.py` from rellit.de's app
 * registry (`kind: "app"`, this app apart). No network, no tracking: the only signal is the Play
 * referrer `utm_source=<this app>&utm_medium=more_tools` for the Play Console's acquisition report.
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
        published = o.optBoolean("published"),
        web = o.optJSONObject("web").strings(),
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

    /**
     * Where a tap on [tool] goes, best first: the Play Store app, then the same page on the web (phones
     * without Play Store); not on Google Play yet: its product page on rellit.de in [lang].
     */
    fun links(tool: RellitTool, selfSlug: String, lang: String): List<String> =
        if (tool.published) {
            val query = "id=${tool.packageName}&referrer=${referrer(selfSlug)}"
            listOf("market://details?$query", "https://play.google.com/store/apps/details?$query")
        } else {
            listOf(tool.web(lang))
        }

    /** Opens the first of [links] something on the phone can show; false if nothing can. */
    fun openFirst(context: Context, links: List<String>): Boolean {
        for (link in links) {
            try {
                context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(link)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                return true
            } catch (_: ActivityNotFoundException) {
                // no Play Store or no browser: the next link
            }
        }
        return false
    }
}
