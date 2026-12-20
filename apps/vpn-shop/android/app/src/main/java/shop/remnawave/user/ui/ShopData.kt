package shop.remnawave.user.ui

import androidx.compose.ui.graphics.ImageBitmap
import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate
import java.time.temporal.ChronoUnit

/** Everything the screens show, loaded by MainActivity from the shop API. */
data class ShopData(
    val dashboard: JSONObject = JSONObject(),
    val profiles: JSONArray = JSONArray(),
    val plans: JSONArray = JSONArray(),
    val servers: JSONObject = JSONObject(),
    val connection: JSONObject = JSONObject(),
    val traffic: JSONObject = JSONObject(),
    val devices: JSONArray = JSONArray(),
    val notifications: JSONArray = JSONArray(),
    val routing: JSONObject = JSONObject(),
    val family: JSONObject = JSONObject(),
    val status: JSONObject = JSONObject(),
    val passkeys: JSONArray = JSONArray(),
    val config: JSONObject = JSONObject(),
    val qr: ImageBitmap? = null,
    /** Published shop documents (GET /api/public/info-pages): kind, title, banner. */
    val docs: JSONArray = JSONArray(),
    /** Giveaways and wheel campaigns (GET /api/me/giveaways → items). */
    val giveaways: JSONArray = JSONArray(),
    /** «Моя статистика» (GET /api/me/stats), one-click offers (GET /api/me/upsell → offers), referral contest. */
    val stats: JSONObject = JSONObject(),
    val upsell: JSONArray = JSONArray(),
    val contest: JSONObject = JSONObject(),
    /** MASQUE links (GET /api/me/masque, v28.131.0): the shop's own subscription for a protocol the panel does not know. */
    val masque: JSONObject = JSONObject(),
) {
    val user: JSONObject get() = dashboard.optJSONObject("user") ?: JSONObject()
    val subscription: JSONObject? get() = dashboard.optJSONObject("subscription")

    val subscribed: Boolean
        get() {
            val sub = subscription ?: return false
            if (sub.optString("status") in setOf("expired", "cancelled")) return false
            val days = daysLeft()
            return days == null || days >= 0
        }

    val subscriptionUrl: String
        get() = connection.optString("subscription_url").ifBlank { subscription?.optString("subscription_url").orEmpty() }
            .takeIf { it.startsWith("https://") }.orEmpty()

    /** The first MASQUE link the customer may use now (empty: MASQUE is not handed out, or the plan's limit is used up). */
    val masqueUrl: String
        get() {
            val items = masque.optJSONArray("items") ?: return ""
            for (i in 0 until items.length()) {
                val row = items.optJSONObject(i) ?: continue
                val url = row.optString("url")
                if (!row.optBoolean("over_limit") && url.startsWith("https://")) return url
            }
            return ""
        }

    val customerId: String
        get() = user.optString("referral_code").ifBlank { user.optInt("id").takeIf { it > 0 }?.toString().orEmpty() }

    fun expiresDate(): String = subscription?.optString("expires_at").orEmpty().take(10)

    fun daysLeft(): Long? = try {
        ChronoUnit.DAYS.between(LocalDate.now(), LocalDate.parse(expiresDate()))
    } catch (_: Exception) {
        null
    }

    /** The first giveaway the customer can still join: the home screen promo banner. */
    fun openGiveaway(): JSONObject? {
        for (i in 0 until giveaways.length()) {
            val row = giveaways.optJSONObject(i) ?: continue
            if (row.optString("phase") == "open" && row.isNull("my_entry")) return row
        }
        return null
    }

    /** Matching plan of the active subscription (devices and traffic limits). */
    fun currentPlan(): JSONObject? {
        val planId = subscription?.optInt("plan_id") ?: return null
        for (i in 0 until plans.length()) plans.optJSONObject(i)?.takeIf { it.optInt("id") == planId }?.let { return it }
        return null
    }

    fun activeDevices(): Int = (0 until devices.length()).count { devices.optJSONObject(it)?.optString("status") == "active" }

    fun nodes(): List<JSONObject> {
        val rows = servers.optJSONArray("nodes") ?: return emptyList()
        return (0 until rows.length()).mapNotNull { rows.optJSONObject(it) }
    }
}

/** Switches and transient state of the interface. */
data class UiFlags(
    val vpn: VpnState = VpnState.OFF,
    val busy: Boolean = false,
    val notice: String = "",
    val offline: Boolean = false,
    val pushEnabled: Boolean = false,
    val widgetEnabled: Boolean = false,
    val selectedPlan: Int = 0,
    val languageLabel: String = "RU",
    val version: String = "",
    val topupAmount: String = "300",
    /** The embedded VPN engine is in use (Settings → «Режим VPN»). */
    val engine: Boolean = false,
    /** Only the app's own tunnel can be stopped here. Otherwise use the configured connect label. */
    val vpnPowerLabel: String? = null,
)

/** What the screens can ask the activity to do. */
interface ShopActions {
    fun run(button: LayoutButton)
    fun open(sectionId: String)
    fun link(url: String)
    fun selectPlan(planId: Int)
    fun selectSubscription(subscriptionId: Int)
    fun revokeDevice(deviceId: Int)
    fun markRead(notificationId: Int)
    fun removeFamilyMember(memberId: Int)
    fun joinFamily(code: String)
    fun deletePasskey(passkeyId: Int)
    fun setTopupAmount(amount: String)
    fun openDocument(kind: String)
    fun enterGiveaway(giveawayId: Int)
    fun buyOffer(offer: JSONObject)
    /** v28.50 «Заморозка подписки»: pause the paid subscription for [days] days / resume it. */
    fun freeze(days: Int)
    fun thaw()
    /** v28.53 «Проверка скорости»: download through the current connection, time the response, report it. */
    fun speedTest()
    /** v28.54 «Фильтр»: "" (off), "ads" or "kids". */
    fun setFilter(mode: String)
}

fun formatBytes(bytes: Long): String {
    val gb = bytes / 1_000_000_000.0
    return if (gb >= 10) "%.0f GB".format(gb) else "%.1f GB".format(gb)
}

/** Monthly price of a plan for the «… ₽/мес» line and the discount badge against the shortest plan. */
fun monthlyPrice(plan: JSONObject): Double {
    val price = plan.optString("final_price").ifBlank { plan.optString("price") }.toDoubleOrNull() ?: 0.0
    val days = plan.optInt("duration_days", 30).coerceAtLeast(1)
    return price * 30.0 / days
}
