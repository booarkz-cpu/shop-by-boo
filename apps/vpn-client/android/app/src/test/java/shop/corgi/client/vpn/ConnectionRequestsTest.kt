package shop.corgi.client.vpn

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ConnectionRequestsTest {
    @Test fun cancellingPermissionRejectsLateApproval() {
        val requests = ConnectionRequests()
        val first = requests.begin()
        requests.cancel()
        assertFalse(requests.isCurrent(first))
        assertFalse(requests.complete(first))
    }

    @Test fun oldStopAndWorkerCannotEndANewerRequest() {
        val requests = ConnectionRequests()
        val first = requests.begin()
        val second = requests.begin()
        assertTrue(second > first)
        assertFalse(requests.complete(first))
        assertTrue(requests.isCurrent(second))
        assertTrue(requests.complete(second))
        assertFalse(requests.complete(second))
    }

    @Test fun cancelledWorkerCannotPublishTheResultAfterRestart() {
        val requests = ConnectionRequests()
        val first = requests.begin()
        val resume = java.util.concurrent.CountDownLatch(1)
        val worker = java.util.concurrent.FutureTask {
            resume.await()
            requests.complete(first)
        }
        val thread = Thread(worker)
        thread.start()
        requests.cancel()
        val current = requests.begin()
        resume.countDown()
        assertFalse(worker.get(5, java.util.concurrent.TimeUnit.SECONDS))
        assertTrue(requests.isCurrent(current))
    }

    @Test fun repeatedStartStopNeverReusesAnOldRequest() {
        val requests = ConnectionRequests()
        val retired = List(100) {
            val request = requests.begin()
            requests.cancel()
            request
        }
        val current = requests.begin()
        assertTrue(retired.all { it < current && !requests.isCurrent(it) })
        assertTrue(requests.isCurrent(current))
        assertFalse(requests.isCurrent(0L))
    }
}
