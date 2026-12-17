package shop.corgi.client

import org.junit.Assert.assertFalse
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.test.longClick
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.filter
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.assertIsEnabled
import android.content.Context
import android.net.VpnService
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onAllNodesWithTag
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performSemanticsAction
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import shop.corgi.client.data.Store
import shop.corgi.client.ui.MainActivity
import shop.corgi.client.vpn.ClientVpnService
import java.util.Locale

/** Screens of «Корги Люси: клиент» on an emulator: adding links, servers, routing rules, settings. No network. */
@RunWith(AndroidJUnit4::class)
class ClientScreensTest {
    @get:Rule val compose = createEmptyComposeRule()
    private var scenario: ActivityScenario<MainActivity>? = null
    private val context: Context get() = ApplicationProvider.getApplicationContext()
    private val links = "vless://11111111-2222-3333-4444-555555555555@nl.example.com:443?security=reality&pbk=KEY&sid=ab#Netherlands\n" +
        "trojan://secret@de.example.com:443#Germany"

    @Before fun clean() {
        Locale.setDefault(Locale.ENGLISH)
        context.getSharedPreferences("client", 0).edit().clear().commit()
        context.getSharedPreferences("client_vpn", 0).edit().clear().commit()
    }

    @After fun close() { scenario?.close() }

    private fun launch() { scenario = ActivityScenario.launch(MainActivity::class.java); compose.waitForIdle() }

    /** Scrolls to the element first when it is in a scrollable screen: a tap outside the visible area hits nothing. */
    private fun androidx.compose.ui.test.SemanticsNodeInteraction.tap() {
        runCatching { performScrollTo() }
        // The node's own click action: a touch can land on another element when the screen is still settling.
        if (fetchSemanticsNode().config.contains(androidx.compose.ui.semantics.SemanticsActions.OnClick))
            performSemanticsAction(androidx.compose.ui.semantics.SemanticsActions.OnClick) else performClick()
        compose.waitForIdle()
    }

    private fun exists(text: String) = assertTrue(text, compose.onAllNodesWithText(text, substring = true).fetchSemanticsNodes().isNotEmpty())

    @Test fun explainsVpnPermissionBeforeRequestAndAllowsCancellingInEachLanguage() {
        val store = Store(context)
        store.add(links)
        val originalSettings = store.settings
        val previousLocale = Locale.getDefault()
        val labels = mapOf(
            "ru" to listOf("Разрешение VPN", "Только прокси", "Продолжить", "Отмена"),
            "en" to listOf("VPN permission", "Proxy-only mode", "Continue", "Cancel"),
            "uk" to listOf("Дозвіл VPN", "Лише проксі", "Продовжити", "Скасувати"),
        )
        try {
            for ((lang, translated) in labels) {
                val (title, proxy, proceed, cancel) = translated
                store.settings = originalSettings.copy(lang = lang, updateOnLaunch = false)
                launch()
                scenario?.onActivity {
                    assertTrue("The emulator must start without VPN permission", VpnService.prepare(it) != null)
                    it.connect()
                }
                compose.onNodeWithText(title).assertExists()
                exists(proxy)
                compose.onNodeWithText(proceed).assertIsEnabled()
                if (lang == "en") {
                    scenario?.recreate()
                    compose.onNodeWithText(title).assertExists()
                }
                compose.onNodeWithText(cancel).tap()
                compose.onNodeWithText(title).assertDoesNotExist()
                scenario?.onActivity {
                    assertTrue(VpnService.prepare(it) != null)
                    assertEquals(ClientVpnService.STATE_OFF, ClientVpnService.current(it))
                }
                scenario?.close()
                scenario = null
            }
        } finally {
            scenario?.close()
            scenario = null
            store.settings = originalSettings
            Locale.setDefault(previousLocale)
        }
    }

    @Test fun emptyStateAddsLinksThroughTheDialog() {
        launch()
        exists("Add a subscription")
        compose.onAllNodesWithText("Add")[0].tap()
        exists("Scan QR")
        compose.onNodeWithText("Cancel").tap()
        Store(context).add(links)
        scenario?.close(); launch()
        exists("Links (2)")
        exists("Current provider".uppercase())
    }

    @Test fun theSubscriptionCardSaysWhenItIsUpdatedNext() {  // v1.10.1 (REQ-CLIENT-0012)
        val store = Store(context)
        val now = System.currentTimeMillis()
        store.profiles = listOf(
            shop.corgi.client.core.Profile("sub", "Subscription", "subscription", url = "https://sub.example.invalid/x",
                links = links.lines(), updatedAt = now),
        )
        store.settings = store.settings.copy(updateOnLaunch = false)
        launch()
        compose.onAllNodesWithTag("next-update", useUnmergedTree = true).fetchSemanticsNodes().let { assertTrue(it.isNotEmpty()) }
        exists("Next update: ")
        // Automatic updates off: nothing is planned, so the line is gone.
        store.settings = store.settings.copy(autoUpdate = false)
        scenario?.close(); launch()
        assertTrue(compose.onAllNodesWithTag("next-update", useUnmergedTree = true).fetchSemanticsNodes().isEmpty())
    }

    @Test fun serversListSearchFilterAndChoice() {
        Store(context).add(links)
        launch()
        compose.onNodeWithText("Servers").tap()
        exists("Auto select"); exists("Netherlands"); exists("Germany"); exists("REALITY")
        shot("servers")  // N13: README
        compose.onAllNodesWithText("TROJAN")[0].tap()          // the protocol chip comes first
        assertTrue(compose.onAllNodesWithText("Netherlands").fetchSemanticsNodes().isEmpty())
        compose.onNodeWithText("All").tap()
        compose.onNodeWithTag("search").performTextInput("neth")
        assertTrue(compose.onAllNodesWithText("Germany").fetchSemanticsNodes().isEmpty())
        compose.onNodeWithText("Netherlands").tap()
        assertEquals("0", Store(context).activeServer)
        compose.onNodeWithText("Home").tap()
        exists("Netherlands")
    }

    @Test fun serverListToggleNamesFollowTheNextActionInEachLanguage() {
        val store = Store(context)
        val saved = store.settings
        val previous = Locale.getDefault()
        val profile = store.add(links)
        val labels = mapOf(
            "ru" to listOf("Серверы", "Свернуть всё", "Развернуть всё", "Свернуть серверы", "Развернуть серверы"),
            "en" to listOf("Servers", "Collapse all", "Expand all", "Collapse servers", "Expand servers"),
            "uk" to listOf("Сервери", "Згорнути все", "Розгорнути все", "Згорнути сервери", "Розгорнути сервери"),
        )
        try {
            for ((lang, translated) in labels) {
                val (servers, collapseAll, expandAll, collapse, expand) = translated
                store.settings = saved.copy(lang = lang)
                launch()
                compose.onNodeWithText(servers).tap()
                val collapseProvider = compose.onNodeWithContentDescription("$collapse: ${profile.title}")
                val expandProvider = compose.onNodeWithContentDescription("$expand: ${profile.title}")
                collapseProvider.assertExists()
                compose.onNodeWithContentDescription(collapseAll).tap()
                compose.onNodeWithContentDescription(expandAll).assertExists()
                expandProvider.tap()
                collapseProvider.assertExists()
                compose.onNodeWithContentDescription(collapseAll).assertExists()
                scenario?.close()
                scenario = null
            }
        } finally {
            scenario?.close()
            scenario = null
            store.settings = saved
            Locale.setDefault(previous)
        }
    }

    @Test fun routingRulesAreAddedFromTheSettingsMenu() {
        launch()
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithText("Routing").tap()
        compose.onNodeWithText("Own rules").tap()
        assertEquals("custom", Store(context).settings.routing)
        compose.onNodeWithText("example.com / 10.0.0.0/8 / geosite:category-ads-all").performTextInput("Example.com")
        compose.onNodeWithText("Add rule").tap()
        // Adding a row above the input can leave it outside the lazy list's composed viewport.
        compose.onNodeWithTag("routing-rules-list").performScrollToNode(hasText("domain:example.com → direct"))
        exists("domain:example.com → direct")
        shot("routing")  // N13: README
        assertEquals("domain:example.com", Store(context).settings.rules.single().match)
    }

    @Test fun ruleIsDeletedOnlyAfterTheConfirmation() {  // v1.6.0 (N10)
        Store(context).let { it.settings = it.settings.copy(routing = "custom", rules = listOf(shop.corgi.client.core.Rule("domain:example.com", "direct"))) }
        launch()
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithText("Routing").tap()
        compose.onNodeWithTag("rule-menu").tap()
        compose.onNodeWithTag("rule-delete").tap()
        exists("Delete the rule?")
        compose.onNodeWithText("Cancel").tap()
        assertEquals(1, Store(context).settings.rules.size)
        compose.onNodeWithTag("rule-menu").tap()
        compose.onNodeWithTag("rule-delete").tap()
        compose.onNodeWithTag("rule-delete-confirm").tap()
        assertTrue(Store(context).settings.rules.isEmpty())
    }

    @Test fun removingTheActiveProviderLocksTheButtonUntilAServerIsChosen() {  // v1.6.0 (N10)
        val store = Store(context)
        val first = store.add(links)
        store.add("vless://11111111-2222-3333-4444-555555555555@fi.example.com:443?security=reality&pbk=KEY&sid=ab#Finland")
        store.activeProfile = first.id
        launch()
        compose.onNodeWithText("Servers").tap()
        compose.onAllNodesWithTag("provider-title")[0].performTouchInput { longClick() }
        compose.waitForIdle()
        compose.onNodeWithTag("delete-chosen").tap()
        compose.onNodeWithTag("delete-chosen-confirm").tap()
        assertTrue(Store(context).mustChoose)
        compose.onNodeWithText("Home").tap()
        exists("The server was removed")
        compose.onNodeWithTag("connect").assertIsNotEnabled()
        compose.onNodeWithText("Servers").tap()
        compose.onAllNodesWithTag("server").filter(hasText("Finland", substring = true))[0].tap()  // the provider is called «Finland» too
        assertFalse(Store(context).mustChoose)
        compose.onNodeWithText("Home").tap()
        compose.onNodeWithTag("connect").assertIsEnabled()
    }

    @Test fun appsScreenSearchesAndExportsTheChoice() {  // v1.6.0 (N10)
        launch()
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithText("Per-app proxy").tap()
        compose.onNodeWithTag("apps-mode-except").tap()
        assertEquals("except", Store(context).settings.appsMode)
        compose.waitUntil(20_000) { compose.onAllNodesWithTag("app-row").fetchSemanticsNodes().isNotEmpty() || compose.onAllNodesWithTag("apps-list").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("apps-system-tab").tap()
        compose.waitUntil(20_000) { compose.onAllNodesWithTag("app-row").fetchSemanticsNodes().isNotEmpty() }
        compose.onAllNodesWithTag("app-row")[0].tap()
        assertEquals(1, Store(context).settings.apps.size)
        exists("Chosen: 1")
        shot("apps")  // N13: README
    }

    @Test fun settingsArtworkFollowsTheChosenLanguage() {
        val store = Store(context)
        val saved = store.settings
        val previous = Locale.getDefault()
        try {
            for ((lang, tab, heading) in listOf(
                Triple("ru", "Настройки", "Всё под вашим контролем"),
                Triple("uk", "Налаштування", "Усе під вашим контролем"),
                Triple("en", "Settings", "Everything under your control"),
            )) {
                store.settings = saved.copy(lang = lang)
                launch()
                compose.onNodeWithText(tab).tap()
                exists(heading)
                val style = if (lang == "ru") "full" else "local"
                assertEquals(1, compose.onAllNodesWithTag("banner-$style-client-settings", useUnmergedTree = true)
                    .fetchSemanticsNodes().size)
                shot("settings-$lang")
                scenario?.close()
                scenario = null
            }
        } finally {
            scenario?.close()
            scenario = null
            store.settings = saved
            Locale.setDefault(previous)
        }
    }

    @Test fun everySettingsPageOpensAndSaves() {
        launch()
        compose.onNodeWithText("Settings").tap()
        exists("Everything under your control")   // the brand banner
        compose.onNodeWithText("Per-app proxy").tap()
        // v1.6.0: the apps screen — mode cards «Only through the tunnel» / «Bypass» and the number chosen.
        compose.onNodeWithTag("apps-mode-except").tap()
        assertEquals("except", Store(context).settings.appsMode)
        exists("Chosen: 0")
        compose.onNodeWithTag("back").tap()

        compose.onNodeWithText("Appearance").tap()
        compose.onNodeWithText("AMOLED black").tap()
        assertTrue(Store(context).settings.amoled)
        compose.onNodeWithText("Compact").tap()
        assertEquals("compact", Store(context).settings.connectStyle)
        compose.onNodeWithTag("back").tap()

        compose.onNodeWithText("Tunnel").tap()
        compose.onNodeWithText("Block UDP").tap()
        assertTrue(Store(context).settings.blockUdp)
        compose.onNodeWithTag("back").tap()

        compose.onNodeWithText("Provider settings").tap()
        compose.onNodeWithText("Ping on launch").tap()
        assertTrue(Store(context).settings.pingOnLaunch)
        compose.onNodeWithText("By name").tap()
        assertEquals("name", Store(context).settings.sort)
        compose.onNodeWithTag("back").tap()

        compose.onNodeWithText("Ping settings").tap()
        compose.onNodeWithText("TCP Connect").tap()
        assertEquals("tcp", Store(context).settings.pingMethod)
        compose.onNodeWithText("Dots").tap()
        assertEquals("dots", Store(context).settings.pingDisplay)
        compose.onNodeWithTag("back").tap()

        compose.onNodeWithText("Connection").tap()
        exists("Block internet without the VPN")
        compose.onNodeWithTag("back").tap()

        compose.onNodeWithText("About").tap()
        exists("HWID"); exists(Store(context).hwid)
        exists("Check for updates")
    }

    @Test fun statisticsNetworkLogAndGeekPagesForTheReadme() {  // v1.8.1 (N12): screens for the README
        launch()
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithText("Statistics and speed").tap()
        shot("stats")
        compose.onNodeWithTag("back").tap()
        compose.onNodeWithText("Network log").tap()
        shot("netlog")
        compose.onNodeWithTag("back").tap()
        compose.onNodeWithText("Geek Mode").tap()
        shot("geek")
    }

    @Test fun proxyModeSchemesBackupAndLogsPages() {
        launch()
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithText("Tunnel").tap()
        compose.onNodeWithText("Proxy only").tap()
        assertEquals("proxy", Store(context).settings.tunnelMode)
        exists("Hotspot access"); exists(Store(context).settings.proxyUser)
        compose.onNodeWithText("Hotspot access").tap()
        assertTrue(Store(context).settings.shareLan && Store(context).settings.proxyAuth)
        compose.onNodeWithTag("back").tap()
        compose.onNodeWithText("URL schemes").tap()
        exists("corgi://toggle"); exists("corgi://routing/onadd/{base64}")
        compose.onNodeWithTag("back").tap()
        compose.onNodeWithText("Backup").tap()
        exists("Export"); exists("Choose a file")
        compose.onNodeWithTag("back").tap()
        compose.onNodeWithText("Tunnel logs").tap()
        compose.onNodeWithText("debug").tap()
        assertEquals("debug", Store(context).settings.logLevel)
    }

    @Test fun aPlainBackupLinkIsCopiedOnlyAfterTheWarning() {  // v1.10.1 (REQ-CLIENT-0019)
        Store(context).add(links)
        val clipboard = context.getSystemService(android.content.ClipboardManager::class.java)
        launch()
        fun focused() {
            try {
                compose.waitUntil(10_000) {
                    var active = false
                    scenario?.onActivity { active = it.hasWindowFocus() }
                    active
                }
            } catch (failure: androidx.compose.ui.test.ComposeTimeoutException) {
                // Capture the actual focus owner before ActivityScenario teardown changes it.
                val automation = androidx.test.platform.app.InstrumentationRegistry.getInstrumentation().uiAutomation
                for (command in listOf("dumpsys power", "dumpsys window")) {
                    runCatching {
                        android.os.ParcelFileDescriptor.AutoCloseInputStream(automation.executeShellCommand(command))
                            .bufferedReader().use { println("Clipboard focus failure: $command\n${it.readText()}") }
                    }.onFailure { println("Could not collect $command: ${it.javaClass.simpleName}") }
                }
                throw failure
            }
        }
        fun clip(): String {
            focused()
            var text = ""
            androidx.test.platform.app.InstrumentationRegistry.getInstrumentation().runOnMainSync {
                text = clipboard.primaryClip?.getItemAt(0)?.text?.toString().orEmpty()
            }
            return text
        }
        // Android restricts clipboard access without focus. Establish the sentinel while resumed,
        // and verify it before exercising cancellation rather than assuming setup succeeded.
        focused()
        androidx.test.platform.app.InstrumentationRegistry.getInstrumentation().runOnMainSync {
            clipboard.setPrimaryClip(android.content.ClipData.newPlainText("t", "before"))
        }
        assertEquals("before", clip())
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithText("Backup").tap()
        compose.onNodeWithTag("backup-link").tap()
        exists("A copy without encryption")
        compose.onNodeWithText("Cancel").tap()
        assertEquals("before", clip())    // cancelled: nothing left the app
        compose.onNodeWithTag("backup-link").tap()
        compose.onNodeWithTag("plain-confirm").tap()
        // The link carries its own creation time, so the contents are compared.
        val copied = shop.corgi.client.core.Backup.parse(clip())
        assertEquals(Store(context).profiles.map { it.links }, copied.profiles.map { it.links })
    }

    @Test fun restoreLinkIsConfirmedFirst() {
        val store = Store(context)
        store.add(links)
        val link = store.backup().link()
        store.profiles.forEach { store.remove(it.id) }
        scenario = ActivityScenario.launch(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(link))
            .setClassName(context, "shop.corgi.client.ui.MainActivity"))
        compose.waitForIdle()
        exists("Restore?"); exists("Links (2) — 2")
        assertEquals(0, Store(context).profiles.size)   // nothing changes before the confirmation
        compose.onNodeWithTag("restore-confirm").tap()
        compose.waitForIdle()
        assertEquals(1, Store(context).profiles.size)
    }

    @Test fun appIconAndRoutingProfiles() {
        launch()
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithText("Appearance").tap()
        compose.onNodeWithTag("icon-night").tap()
        assertEquals("night", Store(context).settings.appIcon)
        val pm = context.packageManager
        assertEquals(android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_ENABLED,
            pm.getComponentEnabledSetting(android.content.ComponentName(context, "shop.corgi.client.ui.LauncherNight")))
        assertEquals(android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_DISABLED,
            pm.getComponentEnabledSetting(android.content.ComponentName(context, "shop.corgi.client.ui.LauncherCorgi")))
        compose.onNodeWithTag("icon-corgi").tap()
        compose.onNodeWithTag("back").tap()
        compose.onNodeWithText("Routing").tap()
        compose.onNodeWithText("Russian sites direct").tap()
        compose.onNodeWithTag("profile-name").performTextInput("Home")
        compose.onNodeWithText("Save current").tap()
        compose.onNodeWithText("Everything").tap()
        assertEquals("global", Store(context).settings.routing)
        compose.onNodeWithTag("routing-profile").tap()
        assertEquals("bypass_ru", Store(context).settings.routing)
        assertEquals(listOf("Home"), Store(context).settings.routingProfiles.map { it.name })
    }

    @Test fun homeServerCardOpensTheListAndChooses() {
        Store(context).add(links)
        launch()
        exists("FREE WOOF ON THE INTERNET!")
        exists("Auto select")
        shot("home")
        compose.onNodeWithTag("server-picker").tap()   // the card opens the list
        compose.waitForIdle()
        assertTrue(compose.onAllNodesWithTag("server-row").fetchSemanticsNodes().size == 3)   // auto + 2 servers
        exists("VLESS • TCP • REALITY")
        shot("home-servers")
        compose.onNodeWithText("Germany").tap()
        assertEquals("1", Store(context).activeServer)
        assertTrue(compose.onAllNodesWithTag("server-row").fetchSemanticsNodes().isEmpty())   // closed after the choice
        exists("Germany")
        // v1.9.5: the chosen server's card shows the signal once (the owner's screenshot of 2026-11-13 had two icons).
        val signals = (0..3).sumOf { compose.onAllNodesWithTag("signal-$it", useUnmergedTree = true).fetchSemanticsNodes().size }
        assertTrue("signal icons: $signals", signals <= 1)
        compose.onNodeWithText("Settings").tap()
        shot("settings")
    }

    /** v1.5.0: the main screen of the owner's prompt — every part is there and the ad blocking switch works. */
    @Test fun mainScreenPartsAndAdBlocking() {
        Store(context).add(links)
        launch()
        for (tag in listOf("slogan", "share", "banner-app-vpn", "banner-text", "status", "connect", "adblock", "server-picker")) {
            // The banner is one tappable element, so its text lives in the unmerged tree.
            assertTrue(tag, compose.onAllNodesWithTag(tag, useUnmergedTree = true).fetchSemanticsNodes().isNotEmpty())
        }
        // v1.9.0 (master prompt v6): the banner and the slogan of the brand …
        exists("FREE WOOF ON THE INTERNET!"); exists("Your internet. Your rules. Your Lusi"); exists("Disconnected")
        // v1.9.3: the banner in the brand style (the paw and the name) and Lusi with the globe; the globe stands still
        // while the VPN is off — no animation runs.
        assertTrue(compose.onAllNodesWithTag("banner-brand", useUnmergedTree = true).fetchSemanticsNodes().isNotEmpty())
        for (tag in listOf("mascot-idle", "globe-still")) assertTrue(tag, compose.onAllNodesWithTag(tag).fetchSemanticsNodes().isNotEmpty())
        assertTrue(compose.onAllNodesWithTag("globe-turning").fetchSemanticsNodes().isEmpty())
        // … and what the owner asked to remove is gone: the day counter with the flame, the old banner, «Безлимит».
        assertTrue("no day counter", compose.onAllNodesWithTag("streak").fetchSemanticsNodes().isEmpty())
        for (gone in listOf("PROTECTION IN ONE TAP", "Unlimited", "0 days", "Free internet without the extra Woof!")) {
            assertTrue(gone, compose.onAllNodesWithText(gone, substring = true).fetchSemanticsNodes().isEmpty())
        }
        assertTrue("no stats while disconnected", compose.onAllNodesWithTag("stats").fetchSemanticsNodes().isEmpty())
        // The slogan is right under the name: above the banner.
        val slogan = compose.onNodeWithTag("slogan").fetchSemanticsNode().boundsInRoot
        val banner = compose.onNodeWithTag("banner-app-vpn").fetchSemanticsNode().boundsInRoot
        assertTrue("slogan above the banner", slogan.bottom <= banner.top)
        shot("home-v150")
        // Without geosite.dat the switch explains what is needed and stays off.
        compose.onNodeWithTag("adblock").tap()
        exists("Geo files needed")
        assertEquals(false, Store(context).settings.adBlock)
        // With the files it turns on and is kept in the settings (the config gets the block rule — AdBlockTest).
        java.io.File(context.filesDir, "geoip.dat").writeText("x"); java.io.File(context.filesDir, "geosite.dat").writeText("x")
        compose.onNodeWithTag("adblock").tap()
        assertEquals(true, Store(context).settings.adBlock)
        java.io.File(context.filesDir, "geoip.dat").delete(); java.io.File(context.filesDir, "geosite.dat").delete()
        Store(context).settings = Store(context).settings.copy(adBlock = false)
    }

    /** Screens for the owner (pulled by android-client.yml from the app's external files into an artifact). */
    private fun shot(name: String) {
        compose.waitForIdle()
        val bitmap = compose.onRoot().captureToImage().asAndroidBitmap()
        val png = java.io.ByteArrayOutputStream().also { bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()
        // The shell user (not the app) writes into /data/local/tmp, which the workflow pulls: the bytes go through its stdin.
        val automation = androidx.test.platform.app.InstrumentationRegistry.getInstrumentation().uiAutomation
        android.os.ParcelFileDescriptor.AutoCloseInputStream(automation.executeShellCommand("mkdir -p /data/local/tmp/client-screens")).use { it.readBytes() }
        // No shell here (arguments are split on spaces, no redirection): dd writes its stdin to the file.
        val (out, input) = automation.executeShellCommandRw("dd of=/data/local/tmp/client-screens/$name.png").let { it[0] to it[1] }
        android.os.ParcelFileDescriptor.AutoCloseOutputStream(input).use { it.write(png) }
        android.os.ParcelFileDescriptor.AutoCloseInputStream(out).use { it.readBytes() }
        Thread.sleep(300)
    }

    @Test fun resetBringsDefaultsBackAndKeepsProfiles() {
        val store = Store(context)
        store.add(links)
        store.settings = store.settings.copy(blockUdp = true, sort = "ping")
        launch()
        compose.onNodeWithText("Settings").tap()
        compose.onNodeWithTag("reset").tap()
        compose.onNodeWithText("Reset").tap()
        compose.waitForIdle()
        assertEquals(false, Store(context).settings.blockUdp)
        assertEquals(1, Store(context).profiles.size)
    }
}
