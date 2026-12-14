package shop.corgi.client.ui

import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import shop.corgi.client.R
import shop.corgi.client.core.Ping
import shop.corgi.client.core.tr

/** «Стекло»: a translucent surface with a thin light border over the deep background (the brand's dark look). */
fun Modifier.glass(shape: androidx.compose.ui.graphics.Shape, tint: Color, border: Color = Color.White.copy(alpha = 0.08f)): Modifier =
    this.clip(shape).background(tint.copy(alpha = 0.72f)).border(1.dp, border, shape)

/** Section art has Russian lettering on the left. Keep titles and hints native in other languages. */
@Composable
fun Banner(asset: String, title: String, subtitle: String = "") {
    val context = LocalContext.current
    val russian = java.util.Locale.getDefault().language == "ru"
    // These two stickers also contain Cyrillic lettering on the illustration itself.
    val icon = when {
        russian -> null
        asset == "client-about" -> R.drawable.mascot_happy
        asset == "client-backup" -> R.drawable.mascot_globe
        else -> null
    }
    val bitmap = remember(asset, icon) {
        if (icon != null) null else runCatching {
            context.assets.open("banners/$asset.jpg").use { BitmapFactory.decodeStream(it)?.asImageBitmap() }
        }.getOrNull()
    }
    val card = Modifier.fillMaxWidth().glass(RoundedCornerShape(24.dp), MaterialTheme.colorScheme.surface).testTag("banner-$asset")
    val corners = RoundedCornerShape(18.dp)
    if (russian && bitmap != null) {
        Column(card.padding(8.dp)) {
            Image(bitmap, null, Modifier.fillMaxWidth().aspectRatio(2.5f).clip(corners).testTag("banner-full-$asset"), contentScale = ContentScale.Fit)
            BannerCaption(title, subtitle, Modifier.padding(horizontal = 8.dp, vertical = 6.dp))
        }
    } else {
        Row(card.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            BannerCaption(title, subtitle, Modifier.weight(1f).padding(end = 10.dp).testTag("banner-local-$asset"))
            // A 1.1:1 viewport shows the illustration on the right of the 2.5:1 artwork.
            val picture = Modifier.size(width = 110.dp, height = 100.dp).clip(corners)
            if (icon != null) {
                Image(painterResource(icon), null, picture, contentScale = ContentScale.Fit)
            } else if (bitmap != null) {
                Image(bitmap, null, picture, alignment = Alignment.CenterEnd, contentScale = ContentScale.Crop)
            }
        }
    }
}

@Composable
private fun BannerCaption(title: String, subtitle: String, modifier: Modifier) {
    Column(modifier, verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        if (subtitle.isNotBlank()) Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
fun Section(title: String, content: @Composable () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(title.uppercase(), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.padding(start = 4.dp, top = 8.dp))
        Card(shape = RoundedCornerShape(20.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)) {
            Column(Modifier.padding(vertical = 4.dp)) { content() }
        }
    }
}

@Composable
fun Glyph(icon: ImageVector, tint: Color = MaterialTheme.colorScheme.primary) {
    Box(Modifier.size(40.dp).clip(RoundedCornerShape(12.dp)).background(tint.copy(alpha = 0.16f)), contentAlignment = Alignment.Center) {
        Icon(icon, null, tint = tint)
    }
}

/** A menu row: icon, title, a hint under it, the current value on the right and an arrow. */
@Composable
fun NavRow(icon: ImageVector, title: String, value: String = "", hint: String = "", onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Glyph(icon)
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleSmall)
            if (hint.isNotBlank()) Text(hint, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        if (value.isNotBlank()) Text(value, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
fun ToggleRow(title: String, hint: String = "", value: Boolean, icon: ImageVector? = null, onChange: (Boolean) -> Unit) {
    val haptic = LocalHapticFeedback.current
    val vibrate = LocalVibration.current
    Row(Modifier.fillMaxWidth().clickable { if (vibrate) haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove); onChange(!value) }
        .padding(horizontal = 14.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        icon?.let { Glyph(it) }
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleSmall)
            if (hint.isNotBlank()) Text(hint, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = value, onCheckedChange = { if (vibrate) haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove); onChange(it) })
    }
}

/** One of a few values as chips. */
@Composable
fun ChoiceRow(title: String, hint: String = "", options: List<Pair<String, String>>, value: String, onChange: (String) -> Unit) {
    Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(title, style = MaterialTheme.typography.titleSmall)
        if (hint.isNotBlank()) Text(hint, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        androidx.compose.foundation.lazy.LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            items(options.size) { i ->
                val (key, label) = options[i]
                FilterChip(selected = key == value, onClick = { onChange(key) }, label = { Text(label) })
            }
        }
    }
}

/** The delay as the user chose to see it: digits, a bar, both, or a dot. */
@Composable
fun PingBadge(ms: Int?, display: String) {
    val level = Ping.level(ms)
    val color = when (level) { 1 -> Brand.Success; 2 -> Color(0xFFF5C451); 3 -> Brand.Danger; else -> MaterialTheme.colorScheme.onSurfaceVariant }
    val text = when { ms == null -> ""; ms < 0 -> tr("нет ответа", "timeout", "немає відповіді"); else -> "$ms ms" }
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        if (display == "dots" || display == "digits") Box(Modifier.size(10.dp).clip(CircleShape).background(color))
        if (display == "bar" || display == "both") Row(horizontalArrangement = Arrangement.spacedBy(2.dp), verticalAlignment = Alignment.Bottom) {
            val bars = when (level) { 1 -> 4; 2 -> 2; 3 -> 1; else -> 0 }
            for (b in 1..4) Box(Modifier.size(width = 4.dp, height = (4 + b * 3).dp).clip(RoundedCornerShape(1.dp))
                .background(if (b <= bars) color else MaterialTheme.colorScheme.outline))
        }
        if (display != "dots" && display != "bar" && text.isNotBlank()) Text(text, style = MaterialTheme.typography.bodySmall, color = color)
        // v1.6.0 (N10): the Wi-Fi bars next to the digits (green < 100 ms, yellow 100–300 ms, red — no answer).
        if (display == "digits" && ms != null) shop.corgi.client.ui.home.SignalIcon(ms)
    }
}

val LocalVibration = androidx.compose.runtime.staticCompositionLocalOf { true }
