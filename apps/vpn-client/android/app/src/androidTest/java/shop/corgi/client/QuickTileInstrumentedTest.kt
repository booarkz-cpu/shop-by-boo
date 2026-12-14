package shop.corgi.client

import android.content.ComponentName
import android.graphics.Bitmap
import android.os.Build
import android.os.ParcelFileDescriptor
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.SemanticsNodeInteraction
import androidx.compose.ui.test.hasAnyChild
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onAllNodesWithTag
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performSemanticsAction
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.Until
import java.util.Locale
import org.junit.After
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import shop.corgi.client.ui.MainActivity
import shop.corgi.client.vpn.QuickTile

/** Adds the real tile through Android's system dialog, not through a mocked callback. */
@RunWith(AndroidJUnit4::class)
class QuickTileInstrumentedTest {
    @get:Rule
    val compose = createEmptyComposeRule()

    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val context = ApplicationProvider.getApplicationContext<android.content.Context>()
    private val device = UiDevice.getInstance(instrumentation)
    private var scenario: ActivityScenario<MainActivity>? = null
    private var originalTiles: String? = null
    private var savedTiles = false
    private val componentSpec = "custom(${ComponentName(context, QuickTile::class.java).flattenToString()})"

    @Before
    fun removeTileForTheRequest() {
        assumeTrue("The system addition API starts with Android 13", Build.VERSION.SDK_INT >= 33)
        Locale.setDefault(Locale.ENGLISH)
        context.getSharedPreferences("client", 0).edit().clear().commit()
        context.getSharedPreferences("client_vpn", 0).edit().clear().commit()
        originalTiles = readTiles().takeUnless { it == "null" }
        savedTiles = true
        val remaining = originalTiles?.split(',')
            ?.filterNot { it.contains(componentSpec) }
            ?.joinToString(",")
        writeTiles(if (originalTiles == null) null else remaining)
        assertFalse("The test must start without $componentSpec", readTiles().contains(componentSpec))
    }

    @After
    fun restoreTiles() {
        runCatching { scenario?.close() }
        if (savedTiles) {
            var restored = ""
            for (attempt in 1..3) {
                writeTiles(originalTiles)
                Thread.sleep(500)
                restored = readTiles()
                if (originalTiles?.let { restored == it } ?: (restored == "null")) break
            }
            println("QUICK_TILE_RESTORE_EXPECTED=$originalTiles")
            println("QUICK_TILE_RESTORE_ACTUAL=$restored")
            assertTrue(
                "Quick Settings tile state was not restored; expected=$originalTiles actual=$restored",
                restored.contains(componentSpec) == (originalTiles?.contains(componentSpec) ?: false)
            )
        }
    }

    @Test
    fun systemDialogAddsTheTileAndReportsTheResult() {
        scenario = ActivityScenario.launch(MainActivity::class.java)
        compose.waitForIdle()
        compose.onNodeWithText("Settings").tap()
        val connectionVisible = runCatching {
            compose.waitUntil(NAVIGATION_TIMEOUT) {
                compose.onAllNodesWithText("Connection").fetchSemanticsNodes().isNotEmpty()
            }
        }.isSuccess
        if (!connectionVisible) runCatching { shot("quick-tile-missing-connection") }
        openRow("Connection")
        val addVisible = runCatching {
            compose.waitUntil(NAVIGATION_TIMEOUT) {
                compose.onAllNodesWithText("Add the tile to quick settings").fetchSemanticsNodes().isNotEmpty()
            }
        }.isSuccess
        if (!addVisible) runCatching { shot("quick-tile-missing-add-action") }
        openRow("Add the tile to quick settings")

        val addButton = device.wait(
            Until.findObject(By.pkg(SYSTEM_UI).text("Add")),
            SYSTEM_DIALOG_TIMEOUT
        ) ?: device.wait(
            Until.findObject(By.pkg(SYSTEM_UI).res("android:id/button1")),
            SYSTEM_DIALOG_TIMEOUT
        ) ?: run {
            shot("quick-tile-missing-system-request")
            throw AssertionError("Android did not show the Quick Settings addition dialog; $componentSpec")
        }
        shot("quick-tile-system-request")
        addButton.click()

        compose.waitUntil(CALLBACK_TIMEOUT) {
            OUTCOME_TAGS.any { tag -> compose.onAllNodesWithTag(tag).fetchSemanticsNodes().isNotEmpty() }
        }
        assertTrue(compose.onAllNodesWithTag("quick-tile-added").fetchSemanticsNodes().isNotEmpty())
        assertTrue(compose.onAllNodesWithText("Android result: 2", substring = true).fetchSemanticsNodes().isNotEmpty())
        println("QUICK_TILE_RESULT=2")

        var tiles = ""
        compose.waitUntil(SETTINGS_TIMEOUT) {
            tiles = readTiles()
            tiles.contains(componentSpec)
        }
        println("QUICK_TILE_SETTINGS=$tiles")
        compose.onNodeWithText("OK").tap()
        assertTrue("Could not open Quick Settings", device.openQuickSettings())
        val visible = device.wait(
            Until.hasObject(By.pkg(SYSTEM_UI).textContains(TILE_NAME)),
            SETTINGS_TIMEOUT
        ) || device.wait(
            Until.hasObject(By.pkg(SYSTEM_UI).descContains(TILE_NAME)),
            SETTINGS_TIMEOUT
        )
        shot("quick-tile-added")
        assertTrue("The $TILE_NAME tile is not visible in Quick Settings; settings=$tiles", visible)
        device.pressBack()
    }

    private fun openRow(title: String) {
        compose.onNode(hasClickAction() and hasAnyChild(hasText(title)), true)
            .performSemanticsAction(SemanticsActions.OnClick)
        compose.waitForIdle()
    }

    private fun SemanticsNodeInteraction.tap() {
        runCatching { performScrollTo() }
        if (fetchSemanticsNode().config.contains(SemanticsActions.OnClick)) {
            performSemanticsAction(SemanticsActions.OnClick)
        } else {
            performClick()
        }
        compose.waitForIdle()
    }

    private fun readTiles(): String = shell("settings get secure sysui_qs_tiles").trim()

    private fun writeTiles(value: String?) {
        if (value == null) {
            shell("settings delete secure sysui_qs_tiles")
        } else {
            shell("settings put secure sysui_qs_tiles \"$value\"")
        }
    }

    private fun shell(command: String): String = ParcelFileDescriptor.AutoCloseInputStream(
        instrumentation.uiAutomation.executeShellCommand(command)
    ).bufferedReader().use { it.readText() }

    private fun shot(name: String) {
        val bitmap = instrumentation.uiAutomation.takeScreenshot()
            ?: throw AssertionError("Android did not provide a screenshot for $name")
        shell("mkdir -p /data/local/tmp/client-screens")
        val bytes = java.io.ByteArrayOutputStream().also {
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, it)
        }.toByteArray()
        val pipes = instrumentation.uiAutomation.executeShellCommandRw(
            "dd of=/data/local/tmp/client-screens/$name.png"
        )
        ParcelFileDescriptor.AutoCloseOutputStream(pipes[1]).use { it.write(bytes) }
        ParcelFileDescriptor.AutoCloseInputStream(pipes[0]).use { it.readBytes() }
    }

    companion object {
        private const val SYSTEM_UI = "com.android.systemui"
        private const val TILE_NAME = "Corgi VPN"
        private const val NAVIGATION_TIMEOUT = 60_000L
        private const val SYSTEM_DIALOG_TIMEOUT = 20_000L
        private const val CALLBACK_TIMEOUT = 30_000L
        private const val SETTINGS_TIMEOUT = 20_000L
        private val OUTCOME_TAGS = listOf(
            "quick-tile-added",
            "quick-tile-already_added",
            "quick-tile-not_added",
            "quick-tile-request_in_progress",
            "quick-tile-not_in_foreground",
            "quick-tile-unavailable",
            "quick-tile-error"
        )
    }
}
