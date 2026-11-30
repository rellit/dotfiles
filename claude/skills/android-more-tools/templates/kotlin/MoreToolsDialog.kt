package MORETOOLS_PACKAGE // adjust: same package as MoreTools.kt

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Checkbox
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.unit.dp
import APP_R_PACKAGE.R // adjust: the R class with the more_tools_* strings

/**
 * The "Mehr Tools" info (skill android-more-tools): place it once in the app's main content, after
 * onboarding. It counts each app start (a fresh activity, not a rotation) and every 7 to 10 starts shows
 * the other rellit tools as a dialog, until the user ticks "Nicht mehr anzeigen". Nothing shows while the
 * list is empty. With an app lock, keep it composed above the lock and pass [enabled] = unlocked: it then
 * counts once per start and shows after unlocking (inside the unlocked branch every unlock would count).
 * [onOpenLinks] is for tests; by default the first link the phone can show is opened. [registerStart] is
 * for tests too.
 */
@Composable
fun MoreToolsPromoHost(
    enabled: Boolean = true,
    onOpenLinks: ((List<String>) -> Unit)? = null,
    registerStart: (() -> Boolean)? = null,
) {
    val context = LocalContext.current
    // rememberSaveable: counted once per start, not again after a rotation or process restore
    var show by rememberSaveable {
        mutableStateOf((registerStart ?: { MoreToolsPromo.registerStart(context) }).invoke())
    }
    if (!show || !enabled) return
    val catalog = remember { MoreTools.load(context.assets) }
    val tools = catalog?.tools.orEmpty()
    if (tools.isEmpty()) return
    val icons = remember(catalog) {
        tools.mapNotNull { t -> MoreTools.icon(context.assets, t)?.let { t.slug to it } }.toMap()
    }
    val lang = stringResource(R.string.more_tools_lang)
    val open: (List<String>) -> Unit = onOpenLinks ?: { links -> MoreTools.openFirst(context, links) }
    MoreToolsDialog(
        tools = tools,
        icons = icons,
        lang = lang,
        onOpen = { tool -> open(MoreTools.links(tool, catalog!!.selfSlug)) },
        onClose = { dontShowAgain ->
            if (dontShowAgain) MoreToolsPromo.optOut(context)
            show = false
        },
    )
}

/** The dialog itself: one row per tool (icon, name, tag), the "don't show again" tick and "Schließen". */
@Composable
fun MoreToolsDialog(
    tools: List<RellitTool>,
    icons: Map<String, ImageBitmap>,
    lang: String,
    onOpen: (RellitTool) -> Unit,
    onClose: (dontShowAgain: Boolean) -> Unit,
) {
    var dontShowAgain by rememberSaveable { mutableStateOf(false) }
    AlertDialog(
        onDismissRequest = { onClose(dontShowAgain) },
        modifier = Modifier.testTag("more_tools_promo"),
        title = { Text(stringResource(R.string.more_tools_promo_title)) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                tools.forEach { tool ->
                    val label = stringResource(R.string.more_tools_open_store, tool.name)
                    Row(
                        Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(12.dp))
                            .clickable(onClickLabel = label) { onOpen(tool) }
                            .padding(vertical = 8.dp)
                            .testTag("promo_tool_${tool.slug}"),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        PromoIcon(tool, icons[tool.slug])
                        Column(Modifier.weight(1f)) {
                            Text(tool.name, style = MaterialTheme.typography.titleMedium)
                            Text(
                                tool.tag(lang),
                                style = MaterialTheme.typography.bodyMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                }
                Row(
                    Modifier
                        .fillMaxWidth()
                        .padding(top = 8.dp)
                        .toggleable(dontShowAgain, role = Role.Checkbox) { dontShowAgain = it }
                        .testTag("more_tools_promo_hide"),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Checkbox(checked = dontShowAgain, onCheckedChange = null)
                    Text(
                        stringResource(R.string.more_tools_promo_hide),
                        style = MaterialTheme.typography.bodyMedium,
                        modifier = Modifier.padding(start = 8.dp),
                    )
                }
            }
        },
        confirmButton = {
            TextButton(onClick = { onClose(dontShowAgain) }, modifier = Modifier.testTag("more_tools_promo_close")) {
                Text(stringResource(R.string.more_tools_promo_close))
            }
        },
    )
}

@Composable
private fun PromoIcon(tool: RellitTool, icon: ImageBitmap?) {
    val m = Modifier.size(44.dp).clip(RoundedCornerShape(10.dp))
    if (icon != null) {
        Image(icon, contentDescription = null, modifier = m, contentScale = ContentScale.Crop)
    } else {
        Box(
            m.background(MaterialTheme.colorScheme.secondaryContainer).clearAndSetSemantics {},
            contentAlignment = Alignment.Center,
        ) {
            Text(
                tool.name.take(1).uppercase(),
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.primary,
            )
        }
    }
}
