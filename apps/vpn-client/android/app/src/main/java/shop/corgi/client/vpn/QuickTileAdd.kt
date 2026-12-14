package shop.corgi.client.vpn

import android.app.StatusBarManager
import android.content.ComponentName
import android.content.Context
import android.graphics.drawable.Icon
import android.util.Log
import androidx.annotation.RequiresApi
import shop.corgi.client.R

/** Android's actual answer to the Quick Settings addition request. */
internal enum class QuickTileAddOutcome {
    ADDED,
    ALREADY_ADDED,
    NOT_ADDED,
    REQUEST_IN_PROGRESS,
    NOT_IN_FOREGROUND,
    UNAVAILABLE,
    ERROR
}

/** The API 33 system request is kept separate so every result can be shown and regression-tested. */
internal object QuickTileAdd {
    const val ERROR = -1

    fun outcome(result: Int): QuickTileAddOutcome = when (result) {
        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED -> QuickTileAddOutcome.ADDED
        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED -> QuickTileAddOutcome.ALREADY_ADDED
        StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_NOT_ADDED -> QuickTileAddOutcome.NOT_ADDED
        StatusBarManager.TILE_ADD_REQUEST_ERROR_REQUEST_IN_PROGRESS -> QuickTileAddOutcome.REQUEST_IN_PROGRESS
        StatusBarManager.TILE_ADD_REQUEST_ERROR_APP_NOT_IN_FOREGROUND -> QuickTileAddOutcome.NOT_IN_FOREGROUND
        StatusBarManager.TILE_ADD_REQUEST_ERROR_NO_STATUS_BAR_SERVICE -> QuickTileAddOutcome.UNAVAILABLE
        else -> QuickTileAddOutcome.ERROR
    }

    @RequiresApi(33)
    fun request(context: Context, tileName: String, onResult: (Int) -> Unit) {
        val callback = { result: Int ->
            Log.i(TAG, "Quick Settings add result=$result")
            onResult(result)
        }
        try {
            val manager = context.getSystemService(StatusBarManager::class.java)
            if (manager == null) {
                callback(StatusBarManager.TILE_ADD_REQUEST_ERROR_NO_STATUS_BAR_SERVICE)
                return
            }
            manager.requestAddTileService(
                ComponentName(context, QuickTile::class.java),
                tileName,
                Icon.createWithResource(context, R.drawable.corgi_logo),
                context.mainExecutor,
                callback
            )
        } catch (error: Exception) {
            Log.w(TAG, "Quick Settings add request failed: ${error.javaClass.simpleName}")
            callback(ERROR)
        }
    }

    private const val TAG = "QuickTileAdd"
}
