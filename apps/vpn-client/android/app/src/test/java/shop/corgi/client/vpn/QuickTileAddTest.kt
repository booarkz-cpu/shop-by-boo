package shop.corgi.client.vpn

import android.app.StatusBarManager
import org.junit.Assert.assertEquals
import org.junit.Test

class QuickTileAddTest {
    @Test
    fun successfulResultsAreDistinct() {
        assertEquals(
            QuickTileAddOutcome.ADDED,
            QuickTileAdd.outcome(StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED)
        )
        assertEquals(
            QuickTileAddOutcome.ALREADY_ADDED,
            QuickTileAdd.outcome(StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED)
        )
        assertEquals(
            QuickTileAddOutcome.NOT_ADDED,
            QuickTileAdd.outcome(StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_NOT_ADDED)
        )
    }

    @Test
    fun actionableErrorsAreDistinct() {
        assertEquals(
            QuickTileAddOutcome.REQUEST_IN_PROGRESS,
            QuickTileAdd.outcome(StatusBarManager.TILE_ADD_REQUEST_ERROR_REQUEST_IN_PROGRESS)
        )
        assertEquals(
            QuickTileAddOutcome.NOT_IN_FOREGROUND,
            QuickTileAdd.outcome(StatusBarManager.TILE_ADD_REQUEST_ERROR_APP_NOT_IN_FOREGROUND)
        )
        assertEquals(
            QuickTileAddOutcome.UNAVAILABLE,
            QuickTileAdd.outcome(StatusBarManager.TILE_ADD_REQUEST_ERROR_NO_STATUS_BAR_SERVICE)
        )
    }

    @Test
    fun otherSystemErrorsAndUnknownValuesAreNotReportedAsSuccess() {
        for (
        result in listOf(
            QuickTileAdd.ERROR,
            StatusBarManager.TILE_ADD_REQUEST_ERROR_MISMATCHED_PACKAGE,
            StatusBarManager.TILE_ADD_REQUEST_ERROR_BAD_COMPONENT,
            StatusBarManager.TILE_ADD_REQUEST_ERROR_NOT_CURRENT_USER,
            Int.MIN_VALUE,
            Int.MAX_VALUE
        )
        ) {
            assertEquals("result=$result", QuickTileAddOutcome.ERROR, QuickTileAdd.outcome(result))
        }
    }
}
