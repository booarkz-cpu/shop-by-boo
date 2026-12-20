package shop.corgi.client.core

import com.sun.net.httpserver.HttpExchange
import com.sun.net.httpserver.HttpServer
import org.json.JSONException
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Before
import org.junit.Test
import java.io.FileNotFoundException
import java.net.HttpURLConnection
import java.net.InetSocketAddress
import java.net.URI

class UpdateManifestTest {
    private val requests = mutableListOf<String>()
    private val server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)
    @Volatile private var primaryStatus = 200
    @Volatile private var primaryBody = manifest(1107)
    @Volatile private var distributionStatus = 200

    @Before fun start() {
        server.createContext("/mobile") { reply(it, primaryStatus, primaryBody) }
        server.createContext("/distribution") { reply(it, distributionStatus, manifest(1106)) }
        server.start()
    }

    @After fun stop() = server.stop(0)

    @Test fun primaryManifestTakesPrecedence() {
        assertEquals(1107, Update.parse(fetch()).versionCode)
        assertEquals(listOf(Update.MANIFEST), requests)
    }

    @Test fun missingPrimaryManifestUsesDistribution() {
        primaryStatus = 404
        assertEquals(1106, Update.parse(fetch()).versionCode)
        assertEquals(listOf(Update.MANIFEST, Update.DISTRIBUTION_MANIFEST), requests)
    }

    @Test fun temporaryPrimaryErrorDoesNotUseAnOlderSource() {
        primaryStatus = 503
        val error = assertThrows(IllegalStateException::class.java) { fetch() }
        assertEquals("HTTP 503", error.message)
        assertEquals(listOf(Update.MANIFEST), requests)
    }

    @Test fun malformedPrimaryManifestDoesNotUseAnOlderSource() {
        primaryBody = "{}"
        assertThrows(JSONException::class.java) { Update.parse(fetch()) }
        assertEquals(listOf(Update.MANIFEST), requests)
    }

    @Test fun oversizedPrimaryManifestDoesNotUseAnOlderSource() {
        primaryBody = "0".repeat(8193)
        assertThrows(Capped.TooLarge::class.java) { fetch() }
        assertEquals(listOf(Update.MANIFEST), requests)
    }

    @Test fun missingDistributionManifestRemainsAnError() {
        primaryStatus = 404
        distributionStatus = 404
        assertThrows(FileNotFoundException::class.java) { fetch() }
        assertEquals(listOf(Update.MANIFEST, Update.DISTRIBUTION_MANIFEST), requests)
    }

    private fun fetch(): String = Update.fetchManifest { url ->
        requests += url
        val path = when (url) {
            Update.MANIFEST -> "/mobile"
            Update.DISTRIBUTION_MANIFEST -> "/distribution"
            else -> error("Unexpected update source")
        }
        (URI("http://127.0.0.1:${server.address.port}$path").toURL().openConnection() as HttpURLConnection).apply {
            connectTimeout = 3000
            readTimeout = 3000
        }
    }

    private fun reply(exchange: HttpExchange, status: Int, text: String) {
        try {
            val body = text.toByteArray(Charsets.UTF_8)
            exchange.sendResponseHeaders(status, body.size.toLong())
            exchange.responseBody.write(body)
        } finally {
            exchange.close()
        }
    }

    private fun manifest(code: Int): String =
        """{"versionCode":$code,"versionName":"1.10.6","sha256":"${"a".repeat(64)}",
          "apk":"https://github.com/booarkz-cpu/shop-by-boo/releases/latest/download/corgi-lusi-client.apk"}"""
}
