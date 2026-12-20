package shop.corgi.client.core

import java.io.File
import java.io.IOException
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class ApkCheckTest {
    @get:Rule val folder = TemporaryFolder()

    private val update = Update(
        1108,
        "fixture",
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        "https://github.com/booarkz-cpu/shop-by-boo/releases/download/fixture/corgi-lusi-client.apk"
    )

    @Test fun interruptedDownloadKeepsThePreviousApkAndCleansThePartialFile() {
        val previous = folder.newFile("corgi-lusi-client-1107.apk").apply { writeText("verified") }
        val error = assertThrows(IOException::class.java) {
            ApkCheck.cacheUpdate(folder.root, update, 1106, "Checksum mismatch") {
                it.writeText("a")
                throw IOException("connection interrupted")
            }
        }
        assertEquals("connection interrupted", error.message)
        assertEquals("verified", previous.readText())
        assertFalse(folder.root.resolve("download.part").exists())
        assertFalse(folder.root.resolve("corgi-lusi-client-1108.apk").exists())
    }

    @Test fun rejectsBadChecksumAndKeepsThePreviouslyDownloadedApk() {
        val previous = folder.newFile("corgi-lusi-client-1107.apk").apply { writeText("verified") }
        val error = assertThrows(IllegalArgumentException::class.java) {
            ApkCheck.cacheUpdate(folder.root, update, 1106, "Checksum mismatch") { it.writeText("invalid") }
        }
        assertEquals("Checksum mismatch", error.message)
        assertEquals("verified", previous.readText())
        assertFalse(folder.root.resolve("download.part").exists())
        assertFalse(folder.root.resolve("corgi-lusi-client-1108.apk").exists())
    }

    @Test fun failsIfTheVerifiedPackageCannotBeMovedIntoTheCache() {
        val target = folder.newFolder("corgi-lusi-client-1108.apk")
        target.resolve("entry").writeText("fixture")
        assertThrows(IllegalStateException::class.java) {
            ApkCheck.cacheUpdate(folder.root, update, 1106, "Checksum mismatch") { it.writeText("abc") }
        }
        assertTrue(target.isDirectory)
        assertFalse(folder.root.resolve("download.part").exists())
    }

    @Test fun overlappingDownloadsReuseTheSameCompleteVerifiedApk() {
        val executor = Executors.newFixedThreadPool(2)
        val active = CountDownLatch(1)
        val release = CountDownLatch(1)
        val secondStarted = CountDownLatch(1)
        val secondDownload = CountDownLatch(1)
        val transfers = AtomicInteger()
        try {
            val first = executor.submit<File> {
                ApkCheck.cacheUpdate(folder.root, update, 1106, "Checksum mismatch") { temp ->
                    transfers.incrementAndGet()
                    temp.writeText("a")
                    active.countDown()
                    check(release.await(5, TimeUnit.SECONDS))
                    temp.appendText("bc")
                }
            }
            assertTrue(active.await(5, TimeUnit.SECONDS))
            val second = executor.submit<File> {
                secondStarted.countDown()
                ApkCheck.cacheUpdate(folder.root, update, 1106, "Checksum mismatch") {
                    transfers.incrementAndGet()
                    secondDownload.countDown()
                    it.writeText("abc")
                }
            }
            assertTrue(secondStarted.await(5, TimeUnit.SECONDS))
            assertFalse(folder.root.resolve("corgi-lusi-client-1108.apk").exists())
            assertFalse(secondDownload.await(200, TimeUnit.MILLISECONDS))
            release.countDown()
            val apk = first.get(5, TimeUnit.SECONDS)
            assertEquals(apk, second.get(5, TimeUnit.SECONDS))
            assertTrue(ApkCheck.matches(apk, update.sha256))
            assertEquals(1, transfers.get())
            assertFalse(folder.root.resolve("download.part").exists())
        } finally {
            release.countDown()
            executor.shutdownNow()
        }
    }

    @Test fun removesInstalledPackagesOnlyAfterTheNextDownloadIsVerified() {
        val installed = folder.newFile("corgi-lusi-client-1106.apk")
        val previous = folder.newFile("corgi-lusi-client-1107.apk").apply { writeText("verified") }
        val apk = ApkCheck.cacheUpdate(folder.root, update, 1106, "Checksum mismatch") { it.writeText("abc") }
        assertTrue(ApkCheck.matches(apk, update.sha256))
        assertFalse(installed.exists())
        assertEquals("verified", previous.readText())
    }

    @Test fun onlyTheExactFileIsInstalledAndOnceADay() {
        val file = File.createTempFile("client", ".apk").apply { writeText("abc") }
        val sum = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        assertEquals(sum, ApkCheck.sha256(file))
        assertTrue(ApkCheck.matches(file, sum.uppercase()))
        assertFalse(ApkCheck.matches(file, "0".repeat(64)))
        assertFalse("an empty file never matches", ApkCheck.matches(File.createTempFile("empty", ".apk"), sum))
        assertFalse(ApkCheck.matches(File("/nonexistent.apk"), sum))
        assertFalse(ApkCheck.due(now = ApkCheck.DAY_MS, last = 1))
        assertTrue(ApkCheck.due(now = ApkCheck.DAY_MS + 1, last = 1))
        assertTrue(ApkCheck.due(now = 5, last = 4, force = true))
    }

    /** v1.9.7: the background job installs by itself wherever the system can do it silently, a working VPN included. */
    @Test fun installsItselfAlsoUnderAWorkingVpn() {
        assertTrue(ApkCheck.installNow(sdk = 31))
        assertTrue(ApkCheck.installNow(sdk = 36))
        assertFalse("before Android 12 the system always asks", ApkCheck.installNow(sdk = 30))
        assertTrue("the tunnel comes back after the update", ApkCheck.resumeAfterUpdate(flagged = true, tunNeedsPermission = false))
        assertFalse(ApkCheck.resumeAfterUpdate(flagged = false, tunNeedsPermission = false))
        val withoutPermission = ApkCheck.resumeAfterUpdate(flagged = true, tunNeedsPermission = true)
        assertFalse("without the VPN permission nothing starts silently", withoutPermission)
    }
}
