package shop.corgi.client.core

import java.io.File
import java.io.OutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

/**
 * v1.8.0 (N12, phase 3): «Экспорт логов» — the app's and the core's logs (and the network log) in one .zip for the
 * support, with a short note about the app and the device. The user picks where to save it; nothing is sent by itself.
 * v1.10.1: every line goes through [Redact], so the archive carries no keys, server links or addresses.
 */
object LogZip {
    /** Every log file at most [MAX_FILE] bytes from its end, so a huge log does not make a huge archive. */
    const val MAX_FILE = 2_000_000L

    fun write(files: List<File>, about: String, out: OutputStream) {
        ZipOutputStream(out).use { zip ->
            zip.putNextEntry(ZipEntry("about.txt"))
            zip.write(about.toByteArray())
            zip.closeEntry()
            files.filter { it.isFile && it.name.endsWith(".log") }.distinctBy { it.name }.forEach { file ->
                zip.putNextEntry(ZipEntry("logs/" + file.name))
                forEachMaskedLine(file, MAX_FILE) { line ->
                    zip.write((line + "\n").toByteArray())
                }
                zip.closeEntry()
            }
        }
    }

    /** Bound reads before sharing, but only truncate the combined text after masking. */
    fun shareText(files: List<File>): String = buildString {
        for (file in files) {
            if (length >= MAX_SHARED_CHARS) break
            if (isNotEmpty()) append("\n\n")
            append("=== " + file.name + " ===\n")
            var first = true
            forEachMaskedLine(file, 100_000L) { line ->
                if (!first) append('\n')
                append(line)
                first = false
            }
        }
    }.take(MAX_SHARED_CHARS)

    private const val MAX_SHARED_CHARS = 400_000

    private fun forEachMaskedLine(file: File, maxBytes: Long, consume: (String) -> Unit) {
        file.inputStream().use { input ->
            val skip = (input.channel.size() - maxBytes).coerceAtLeast(0)
            if (skip > 0) input.channel.position(skip - 1)
            val reader = input.bufferedReader()
            // The clipped prefix may have contained the label that identifies a secret.
            if (skip > 0 && reader.read() != '\n'.code) reader.readLine()
            reader.lineSequence().forEach { consume(Redact.line(it)) }
        }
    }

    /** «corgi-lusi-logs-2026-11-08-1205.zip» — the name offered in the save dialog. */
    fun name(millis: Long): String =
        "corgi-lusi-logs-" + java.text.SimpleDateFormat("yyyy-MM-dd-HHmm", java.util.Locale.ROOT).format(java.util.Date(millis)) + ".zip"
}
