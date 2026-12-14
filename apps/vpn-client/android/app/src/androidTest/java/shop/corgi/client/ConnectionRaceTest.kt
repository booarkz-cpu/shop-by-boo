package shop.corgi.client

import android.content.ComponentName
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import shop.corgi.client.data.Store
import shop.corgi.client.vpn.ClientVpnService

/** Real Android storage and main looper. Inject permission results and observe commands before service dispatch. */
@RunWith(AndroidJUnit4::class)
class ConnectionRaceTest {
    private val app = ApplicationProvider.getApplicationContext<Context>()
    private val actions = mutableListOf<String?>()
    private val context = object : ContextWrapper(app) {
        override fun startService(service: Intent): ComponentName? {
            actions.add(service.action)
            return service.component
        }

        override fun startForegroundService(service: Intent): ComponentName? = startService(service)
    }

    private fun onMain(block: () -> Unit) {
        val task = java.util.concurrent.FutureTask<Unit> { block() }
        InstrumentationRegistry.getInstrumentation().runOnMainSync(task)
        task.get()
    }

    @Before
    fun reset() {
        app.getSharedPreferences("client", 0).edit().clear().commit()
        app.getSharedPreferences("client_vpn", 0).edit().clear().commit()
    }

    @After
    fun cleanUp() {
        onMain { ClientVpnService.stop(context) }
        reset()
    }

    @Test
    fun cancelledApprovalDoesNotStartOrConsumeTheNextConnection() {
        Store(app).add("trojan://demo@one.example.invalid:443#First")
        onMain {
            repeat(10) {
                val old = ClientVpnService.beginPermission(context)
                ClientVpnService.stop(context)
                val latest = ClientVpnService.beginPermission(context)
                ClientVpnService.finishPermission(context, old, true)
                assertEquals(ClientVpnService.STATE_CONNECTING, ClientVpnService.current(context))
                ClientVpnService.finishPermission(context, latest, false)
                assertEquals(ClientVpnService.STATE_OFF, ClientVpnService.current(context))
            }
            assertTrue(actions.isEmpty())
            val approved = ClientVpnService.beginPermission(context)
            ClientVpnService.finishPermission(context, approved, true)
            ClientVpnService.finishPermission(context, approved, true)
            ClientVpnService.stop(context)
            assertEquals(listOf(ClientVpnService.ACTION_START, ClientVpnService.ACTION_STOP), actions)
        }
    }

    @Test
    fun profileAndServerChangesInvalidateApprovalAcrossStoreInstances() {
        val store = Store(app)
        val first = store.add("trojan://demo@one.example.invalid:443#First")
        val second = store.add("trojan://demo@two.example.invalid:443#Second\ntrojan://demo@three.example.invalid:443#Third")
        onMain {
            assertTrue(store.select(first, "0"))
            val priorProfile = ClientVpnService.beginPermission(context)
            assertTrue(Store(app).select(second, "0"))
            ClientVpnService.finishPermission(context, priorProfile, true)
            assertEquals(ClientVpnService.STATE_OFF, ClientVpnService.current(context))
            val priorServer = ClientVpnService.beginPermission(context)
            assertTrue(Store(app).select(second, "1"))
            ClientVpnService.finishPermission(context, priorServer, true)
            assertEquals(ClientVpnService.STATE_OFF, ClientVpnService.current(context))
            assertEquals(second.id, store.activeProfile)
            assertEquals("1", store.activeServer)
            assertTrue(actions.isEmpty())
        }
    }
}
