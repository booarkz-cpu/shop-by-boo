package shop.remnawave.user

import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Rect
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.view.PixelCopy
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onAllNodesWithContentDescription
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import shop.remnawave.user.ui.BannerCache
import shop.remnawave.user.ui.LayoutBanner
import shop.remnawave.user.ui.LayoutStore
import shop.remnawave.user.ui.SectionBanner
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import kotlin.math.abs
import kotlin.math.roundToInt

/**
 * UI tests of the customer app on the demo mode of the debug build (fixed data, no network):
 * the bundled layout, the tab bar, buttons and sections work end to end on a device.
 */
@RunWith(AndroidJUnit4::class)
class AppScreensTest {
    @get:Rule val compose = createEmptyComposeRule()
    private var scenario: ActivityScenario<MainActivity>? = null

    private fun launch(tab: String = "vpn", vpnOn: Boolean = false) {
        val intent = Intent(ApplicationProvider.getApplicationContext(), MainActivity::class.java)
            .putExtra("corgi_demo", true).putExtra("corgi_tab", tab).putExtra("corgi_lang", "ru").putExtra("corgi_vpn_on", vpnOn)
        scenario = ActivityScenario.launch(intent)
        compose.waitForIdle()
    }

    @After fun close() { scenario?.close() }

    @Test fun vpnScreenShowsConnectAndPlan() {
        launch()
        compose.onAllNodesWithText("Подключить").fetchSemanticsNodes().let { assertTrue("connect button", it.isNotEmpty()) }
        compose.onNodeWithText("Премиум · 12 месяцев").assertExists()
    }

    @Test fun vpnArtworkFollowsInAppLanguageChangesOffline() {
        launch()
        assertVpnArtwork("ru", "Защита в одно касание. Подключение без лишних шагов")
        compose.onNodeWithText("Настройки").performClick()
        compose.onNodeWithText("Язык").performClick()
        compose.onNodeWithText("VPN").performClick()
        assertVpnArtwork("en", "One-tap protection. Connect without extra steps")
        compose.onNodeWithText("Settings").performClick()
        compose.onNodeWithText("Language").performClick()
        compose.onNodeWithText("VPN").performClick()
        assertVpnArtwork("uk", "Захист одним дотиком. Підключення без зайвих кроків")
    }

    private fun assertVpnArtwork(language: String, description: String) {
        compose.waitUntil(10_000) {
            compose.onAllNodesWithContentDescription(description).fetchSemanticsNodes().isNotEmpty()
        }
        val actual = copyBannerFrame(description)
        val assets = ApplicationProvider.getApplicationContext<Context>().assets
        // Compare the lettering on screen with all three real packaged images.
        val closest = listOf("ru", "en", "uk").minBy { lang ->
            val path = if (lang == "ru") "banners/app-vpn.jpg" else "banners/$lang/app-vpn.jpg"
            val artwork = assets.open(path).use { requireNotNull(BitmapFactory.decodeStream(it)) }
            val expected = Bitmap.createScaledBitmap(artwork, actual.width, actual.height, true)
            var error = 0L
            for (y in actual.height / 8 until actual.height * 7 / 8 step 5) {
                for (x in actual.width / 20 until actual.width / 2 step 5) {
                    val a = actual.getPixel(x, y)
                    val b = expected.getPixel(x, y)
                    error += abs(Color.red(a) - Color.red(b)) + abs(Color.green(a) - Color.green(b)) + abs(Color.blue(a) - Color.blue(b))
                }
            }
            error
        }
        assertEquals("Displayed VPN artwork", language, closest)
    }

    // Copy the rendered window instead of asking the instrumentation thread to draw Compose.
    private fun copyBannerFrame(description: String): Bitmap {
        compose.waitForIdle()
        val node = compose.onNodeWithContentDescription(description).fetchSemanticsNode()
        val committed = CountDownLatch(1)
        val activity = requireNotNull(scenario)
        activity.onActivity { screen ->
            val view = screen.window.decorView
            if (Build.VERSION.SDK_INT >= 29 && view.isHardwareAccelerated) {
                view.viewTreeObserver.registerFrameCommitCallback { committed.countDown() }
                view.invalidate()
            } else {
                view.postOnAnimation { view.postOnAnimation { committed.countDown() } }
            }
        }
        assertTrue("Banner frame was not submitted", committed.await(5, TimeUnit.SECONDS))

        val copied = CountDownLatch(1)
        lateinit var bitmap: Bitmap
        var result = -1
        activity.onActivity { screen ->
            val bounds = node.boundsInWindow
            val rect = Rect(bounds.left.roundToInt(), bounds.top.roundToInt(),
                bounds.right.roundToInt(), bounds.bottom.roundToInt())
            check(!rect.isEmpty) { "Empty VPN banner bounds: $rect" }
            bitmap = Bitmap.createBitmap(rect.width(), rect.height(), Bitmap.Config.ARGB_8888)
            PixelCopy.request(screen.window, rect, bitmap, { code ->
                result = code
                copied.countDown()
            }, Handler(Looper.getMainLooper()))
        }
        assertTrue("Banner copy timed out", copied.await(5, TimeUnit.SECONDS))
        assertEquals("PixelCopy of VPN banner", PixelCopy.SUCCESS, result)
        return bitmap
    }

    @Test fun statusFollowsTheTunnel() {
        launch()
        compose.onNodeWithText("VPN отключён").assertExists()
        scenario?.close()
        launch(vpnOn = true)
        compose.onNodeWithText("VPN подключён").assertExists()
        compose.onNodeWithText("Отключить").assertExists()
        compose.onNodeWithContentDescription("Отключить").performClick()
        compose.onNodeWithText("VPN отключён").assertExists()
        compose.onNodeWithText("Подключить").assertExists()
        compose.onNodeWithContentDescription("Подключить").performClick()
        compose.onNodeWithText("VPN подключён").assertExists()
        compose.onNodeWithContentDescription("Отключить").assertExists()
    }

    @Test fun tabBarOpensPremiumWithPlans() {
        launch()
        compose.onAllNodesWithText("Премиум")[0].performClick()
        compose.waitForIdle()
        compose.onNodeWithText("12 месяцев").assertExists()
        compose.onNodeWithText("Оплатить").assertExists()
    }

    @Test fun giveawaysListAndHomePromo() {
        launch("giveaways")
        compose.onNodeWithText("Новогоднее колесо").assertExists()
        compose.onNodeWithText("Участвовать").assertExists()
        scenario?.close()
        launch("vpn")
        compose.onNodeWithText("Новогоднее колесо").assertExists() // the home promo banner
    }

    @Test fun settingsShowDocumentsAndSignOut() {
        launch("settings")
        compose.onNodeWithText("Документы").assertExists()
        compose.onNodeWithText("Выйти").assertExists()
    }
}

/** Give the banner its own composition instead of replacing a running shop screen. */
@RunWith(AndroidJUnit4::class)
class ShopBannerTest {
    @get:Rule val compose = createComposeRule()

    @Test fun configuredShopBannerKeepsItsImageAndLink() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val base = "https://shop.example"
        assertEquals("$base/media/spring.jpg", BannerCache.resolve(context, base, "/media/spring.jpg", "en"))
        val banner = LayoutBanner("/api/bot/banners/default/app-premium.jpg", "$base/promo")
        assertEquals("asset:banners/app-premium.jpg", BannerCache.resolve(context, base, banner.url, "uk"))
        val layout = LayoutStore.bundled(context, "uk")
        var opened: String? = null
        compose.setContent { SectionBanner(base, banner, layout) { opened = it } }
        compose.onNode(hasClickAction()).performClick()
        compose.runOnIdle { assertEquals(banner.link, opened) }
    }
}
