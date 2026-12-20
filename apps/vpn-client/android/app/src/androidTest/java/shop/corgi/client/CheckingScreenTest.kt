package shop.corgi.client

import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.assertContentDescriptionEquals
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.test.ext.junit.runners.AndroidJUnit4
import java.util.Locale
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import shop.corgi.client.ui.home.HomeContent
import shop.corgi.client.ui.home.VpnStatus
import shop.corgi.client.ui.home.VpnUiState

@RunWith(AndroidJUnit4::class)
class CheckingScreenTest {
    @get:Rule val compose = createComposeRule()

    @Test fun reconnectingHasItsOwnStatusAndCancelActionInBothLayouts() {
        val original = Locale.getDefault()
        val compact = mutableStateOf(false)
        var taps = 0
        try {
            Locale.setDefault(Locale.ENGLISH)
            compose.setContent {
                val state = VpnUiState(status = VpnStatus.Reconnecting, hasProfile = true)
                HomeContent(state, "test", compact = compact.value, mascot = true, onToggle = { taps++ })
            }
            for (small in listOf(false, true)) {
                compose.runOnIdle { compact.value = small }
                val badge = compose.onNodeWithTag("status").assertTextEquals("Reconnecting…")
                assertEquals(LiveRegionMode.Polite, badge.fetchSemanticsNode().config[SemanticsProperties.LiveRegion])
                compose.onNodeWithTag("connect").assertIsEnabled()
                    .assertContentDescriptionEquals("Cancel reconnection").performScrollTo().performClick()
                compose.runOnIdle { assertEquals(if (small) 2 else 1, taps) }
            }
        } finally {
            Locale.setDefault(original)
        }
    }

    @Test fun stoppingIsAnnouncedAndDisablesBothControlsUntilTheTunnelIsOff() {
        val original = Locale.getDefault()
        val compact = mutableStateOf(false)
        val state = mutableStateOf(VpnUiState(status = VpnStatus.Stopping, hasProfile = true))
        try {
            Locale.setDefault(Locale.ENGLISH)
            compose.setContent {
                HomeContent(state.value, "test", compact = compact.value, mascot = true)
            }
            for (small in listOf(false, true)) {
                compose.runOnIdle { compact.value = small }
                val badge = compose.onNodeWithTag("status").assertTextEquals("Disconnecting VPN…")
                assertEquals(LiveRegionMode.Polite, badge.fetchSemanticsNode().config[SemanticsProperties.LiveRegion])
                compose.onNodeWithTag("connect").assertIsNotEnabled()
                    .assertContentDescriptionEquals("Disconnecting VPN…")
            }
            compose.runOnIdle { state.value = state.value.copy(status = VpnStatus.Idle) }
            compose.onNodeWithTag("status").assertTextEquals("Disconnected")
            compose.onNodeWithTag("connect").assertIsEnabled().assertContentDescriptionEquals("Connect VPN")
        } finally {
            Locale.setDefault(original)
        }
    }

    @Test fun checkingHasAnAccessibleCancelActionInBothLayouts() {
        val original = Locale.getDefault()
        val compact = mutableStateOf(false)
        val state = mutableStateOf(VpnUiState(status = VpnStatus.Connecting, hasProfile = true))
        var taps = 0
        try {
            Locale.setDefault(Locale.ENGLISH)
            compose.setContent {
                HomeContent(state.value, "test", compact = compact.value, mascot = true, onToggle = { taps++ })
            }
            val badge = compose.onNodeWithTag("status")
            badge.assertTextEquals("Connecting…")
            compose.runOnIdle { state.value = state.value.copy(status = VpnStatus.Checking) }
            for (small in listOf(false, true)) {
                compose.runOnIdle { compact.value = small }
                badge.assertTextEquals("Checking connection…")
                assertEquals(LiveRegionMode.Polite, badge.fetchSemanticsNode().config[SemanticsProperties.LiveRegion])
                compose.onNodeWithTag("globe-glowing").assertExists()
                compose.onNodeWithTag("no-answer").assertDoesNotExist()
                compose.onNodeWithTag("connect").assertIsEnabled()
                    .assertContentDescriptionEquals("Cancel check and disconnect VPN").performScrollTo().performClick()
                compose.runOnIdle { assertEquals(if (small) 2 else 1, taps) }
            }
        } finally {
            Locale.setDefault(original)
        }
    }
}
