package shop.corgi.update

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.io.IOException
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class ApkCacheTest {
    @get:Rule val folder = TemporaryFolder()

    private val cache = ApkCache("corgi-lusi-android")
    private val sha = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

    private fun store(download: (File) -> Unit): File = cache.store(folder.root, 3952, 3950, sha, "checksum", download)

    @Test fun interruptedDownloadKeepsThePreviousApk() {
        val installed = folder.newFile("corgi-lusi-android-3950.apk")
        val previous = folder.newFile("corgi-lusi-android-3951.apk").apply { writeText("verified") }
        assertThrows(IOException::class.java) {
            store { partial ->
                partial.writeText("interrupted")
                throw IOException("network disconnected")
            }
        }
        assertTrue(installed.exists())
        assertEquals("verified", previous.readText())
        assertFalse(folder.root.resolve("download.part").exists())
        assertFalse(folder.root.resolve("corgi-lusi-android-3952.apk").exists())
    }

    @Test fun rejectsBadPayloadAndRetainsLastVerifiedApk() {
        val previous = folder.newFile("corgi-lusi-android-3951.apk").apply { writeText("verified") }
        assertThrows(IllegalArgumentException::class.java) { store { it.writeText("wrong") } }
        assertEquals("verified", previous.readText())
        assertFalse(folder.root.resolve("download.part").exists())
        assertFalse(folder.root.resolve("corgi-lusi-android-3952.apk").exists())
    }

    @Test fun reportsFailureIfVerifiedPackageCannotBeMoved() {
        val destination = folder.newFolder("corgi-lusi-android-3952.apk")
        destination.resolve("occupied").writeText("keep")
        assertThrows(IllegalStateException::class.java) { store { it.writeText("abc") } }
        assertTrue(destination.isDirectory)
        assertFalse(folder.root.resolve("download.part").exists())
    }

    @Test fun prunesInstalledVersionsAfterVerificationAndKeepsOtherProducts() {
        val expired = folder.newFile("corgi-lusi-android-3950.apk")
        val previous = folder.newFile("corgi-lusi-android-3951.apk")
        val otherProduct = folder.newFile("corgi-lusi-android-admin-3950.apk")
        val apk = store { it.writeText("abc") }
        assertTrue(ApkCache.matches(apk, sha))
        assertFalse(expired.exists())
        assertTrue(previous.exists())
        assertTrue(otherProduct.exists())
    }

    @Test fun concurrentRequestsShareOneVerifiedDownload() {
        val transfers = AtomicInteger()
        val writing = CountDownLatch(1)
        val beginSecond = CountDownLatch(1)
        val release = CountDownLatch(1)
        val executor = Executors.newFixedThreadPool(2)
        try {
            val first =
                executor.submit<File> {
                    store {
                        transfers.incrementAndGet()
                        it.writeText("abc")
                        writing.countDown()
                        check(release.await(5, TimeUnit.SECONDS))
                    }
                }
            assertTrue(writing.await(5, TimeUnit.SECONDS))
            val second =
                executor.submit<File> {
                    beginSecond.countDown()
                    store {
                        transfers.incrementAndGet()
                        it.writeText("abc")
                    }
                }
            assertTrue(beginSecond.await(5, TimeUnit.SECONDS))
            assertFalse(folder.root.resolve("corgi-lusi-android-3952.apk").exists())
            release.countDown()
            val apk = first.get(5, TimeUnit.SECONDS)
            assertEquals(apk, second.get(5, TimeUnit.SECONDS))
            assertEquals(1, transfers.get())
            assertTrue(ApkCache.matches(apk, sha))
            assertFalse(folder.root.resolve("download.part").exists())
        } finally {
            release.countDown()
            executor.shutdownNow()
        }
    }
}
