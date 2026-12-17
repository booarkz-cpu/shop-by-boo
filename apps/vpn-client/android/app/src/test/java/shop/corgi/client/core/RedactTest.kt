package shop.corgi.client.core

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.file.Files
import java.util.zip.ZipInputStream
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** v1.10.1: the log archive carries no keys, server links or addresses (REQ-CLIENT-0026). */
class RedactTest {
    private val key = "b831381d-6324-4d53-ad4f-8cda48b30811"
    private val m = Redact.MASK

    @Test fun theCoreLogKeepsItsShapeButNotTheServersAndSites() {
        assertEquals(
            "2026/11/15 10:00:01.123 [Info] [123] proxy/vless/outbound: tunneling request to tcp:$m:443 via $m:443",
            Redact.line(
                "2026/11/15 10:00:01.123 [Info] [123] proxy/vless/outbound: tunneling request to tcp:www.youtube.com:443 via 203.0.113.9:443"
            )
        )
        assertEquals(
            "2026/11/15 10:00:01 from 127.0.0.1:50123 accepted tcp:$m:443 [proxy]",
            Redact.line("2026/11/15 10:00:01 from 127.0.0.1:50123 accepted tcp:142.250.74.46:443 [proxy]")
        )
    }

    @Test fun linksAndKeysOfTheSubscriptionAreMasked() {
        assertEquals(
            "import vless://$m done",
            Redact.line("import vless://$key@de1.example.net:443?security=reality&pbk=AbC#Германия done")
        )
        for (scheme in listOf("vmess", "trojan", "ss", "hysteria2", "hy2", "tuic", "masque")) {
            assertEquals("$scheme://$m", Redact.line("$scheme://secret@host.example:443"))
        }
        assertEquals("user b831$m connected", Redact.line("user $key connected"))
        assertEquals(
            "subscription https://$m/$m answered 200",
            Redact.line("subscription https://sub.example.net/api/sub/AbCdEf123?x=1 answered 200")
        )
        assertEquals("""{"id":"b831$m","password":"$m","port":443}""", Redact.line("""{"id":"$key","password":"hunter2","port":443}"""))
        assertEquals("socks pass=$m user=ip12345 pid=4321 key: $m", Redact.line("socks pass=Zk3jd9 user=ip12345 pid=4321 key: s3cr3t"))
    }

    @Test fun localAddressesTimesAndVersionsStay() {
        val line = "Corgi Lusi client 1.10.1 (1101) Android 14 error: timeout after 15000 ms at 12:34:56"
        assertEquals(line, Redact.line(line))
        assertEquals(
            "dns udp:$m:53 and $m and ::1 and 192.168.1.10 and 10.0.0.1",
            Redact.line("dns udp:[2001:db8::1]:53 and 2a00:1450:4001:82b::200e and ::1 and 192.168.1.10 and 10.0.0.1")
        )
        assertEquals(
            "ping http://10.0.2.2:8080/$m and https://$m/$m",
            Redact.line("ping http://10.0.2.2:8080/health and https://www.gstatic.com/generate_204")
        )
        assertTrue(Redact.local("127.0.0.1") && Redact.local("172.20.1.1") && Redact.local("198.18.0.1"))
        assertFalse(Redact.local("8.8.8.8") || Redact.local("172.32.0.1") || Redact.local("300.1.1.1") || Redact.local("host"))
    }

    @Test fun quotedCredentialsAreMaskedIncludingSpacesAndEscapedQuotes() {
        assertEquals(
            """{"password":"$m","Secret":"$m","token":"$m","id":"b831$m"}""",
            Redact.line("""{"password":"two words \"quoted\"","Secret":"three private words","token":"synthetic$m","id":"$key"}""")
        )
        assertEquals("warning password=\"$m\"", Redact.line("warning password=\"unfinished secret with spaces"))
    }

    @Test fun theArchiveIsMaskedLineByLine() {
        val dir = Files.createTempDirectory("logs").toFile()
        try {
            val file = File(dir, "xray.log")
            file.writeText("accepted tcp:example.org:443\nuuid $key\n")
            val log = exportedLog(file)
            assertEquals("accepted tcp:$m:443\nuuid b831$m\n", log)
            assertFalse(log.contains("example.org") || log.contains(key))
        } finally {
            dir.deleteRecursively()
        }
    }

    @Test fun theArchiveOmitsTheIncompleteRecordAtTheBeginningOfATail() {
        val dir = Files.createTempDirectory("logs-tail").toFile()
        try {
            val file = File(dir, "xray.log")
            val body = "diagnostic\n".repeat((LogZip.MAX_FILE.toInt() - 300) / 11)
            file.writeText("password=" + "d".repeat(2000) + " synthetic-secret-tail\n" + body + "complete record\n")
            assertEquals(body + "complete record\n", exportedLog(file))
        } finally {
            dir.deleteRecursively()
        }
    }

    @Test fun theArchiveKeepsACompleteRecordAtTheBeginningOfATail() {
        val dir = Files.createTempDirectory("logs-aligned-tail").toFile()
        try {
            val file = File(dir, "xray.log")
            val line = "diagnostic\n"
            val exactSize = LogZip.MAX_FILE.toInt()
            val body = line.repeat((exactSize - 1) / line.length)
            val finalRecord = "x".repeat(exactSize - body.length - 1) + "\n"
            file.writeText("password=synthetic-old-record\n" + body + finalRecord)
            assertEquals(body + finalRecord, exportedLog(file))
        } finally {
            dir.deleteRecursively()
        }
    }

    @Test fun textExportSkipsClippedSecretsAndKeepsCompleteRecords() {
        val dir = Files.createTempDirectory("logs-share").toFile()
        try {
            val file = File(dir, "app.log")
            val files = listOf(file)
            val header = "=== app.log ===\n"
            val last = "warning token=synthetic\r\nошибка\n"
            file.writeText("password=" + "я".repeat(100_000) + " synthetic-tail\r\n" + last)
            assertEquals(header + "warning token=$m\nошибка", LogZip.shareText(files))
            file.writeText("password=" + "x".repeat(100_001))
            assertEquals(header, LogZip.shareText(files))
            val aligned = "ok\n".repeat(33_332) + "end\n"
            file.writeText("discard\n" + aligned)
            assertEquals(header + aligned.trimEnd(), LogZip.shareText(files))
            file.writeText(last)
            assertEquals(header + "warning token=$m\nошибка", LogZip.shareText(files))
        } finally {
            dir.deleteRecursively()
        }
    }

    @Test fun textExportMasksEveryFileAndLimitsTheCombinedMessage() {
        val dir = Files.createTempDirectory("logs-limit").toFile()
        try {
            val files = List(5) { index ->
                File(dir, "app$index.log").apply {
                    writeText("Authorization: Bearer synthetic$index\n" + "x".repeat(99_960))
                }
            }
            val text = LogZip.shareText(files)
            assertEquals(400_000, text.length)
            assertTrue(text.startsWith("=== app0.log ===\nAuthorization: $m\n"))
            assertTrue(text.contains("=== app3.log ===\nAuthorization: $m\n"))
            assertFalse(text.contains("synthetic"))
        } finally {
            dir.deleteRecursively()
        }
    }

    @Test fun singleQuotedValuesAndAuthorizationHeadersAreMasked() {
        assertEquals("password='$m' info", Redact.line("""password='two \'private words' info"""))
        assertEquals("{'token':'$m'}", Redact.line("{'token':'two private words'}"))
        assertEquals("password=$m", Redact.line("password=abc'def"))
        assertEquals("pass='$m'", Redact.line("pass='unfinished secret"))
        assertEquals("Authorization: $m", Redact.line("Authorization: Bearer synthetic.secret"))
        assertEquals("proxy-authorization: $m", Redact.line("proxy-authorization: Basic dGVzdA=="))
        assertEquals("auth=$m status=200", Redact.line("auth=Bearer synthetic status=200"))
        assertEquals("access_token=$m&refresh_token=$m", Redact.line("access_token=value&refresh_token=other"))
    }

    private fun exportedLog(file: File): String {
        val out = ByteArrayOutputStream()
        LogZip.write(listOf(file), "about", out)
        ZipInputStream(ByteArrayInputStream(out.toByteArray())).use { zip ->
            while (true) {
                val entry = zip.nextEntry ?: error("Log entry is missing")
                if (entry.name == "logs/xray.log") return zip.readBytes().decodeToString()
            }
        }
    }
}
