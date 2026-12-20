package shop.corgi.update

import java.io.File
import java.security.MessageDigest

internal class ApkCache(
    private val stem: String,
) {
    private val cachedApkName = Regex("${Regex.escape(stem)}-([1-9][0-9]*)\\.apk")

    /** A foreground retry and a background job share the staging file and must finish in sequence. */
    @Synchronized
    fun store(
        directory: File,
        versionCode: Int,
        installedVersion: Int,
        expectedSha256: String,
        checksumError: String,
        download: (File) -> Unit,
    ): File {
        val apk = File(directory, "$stem-$versionCode.apk")
        if (!matches(apk, expectedSha256)) {
            check(directory.isDirectory || directory.mkdirs()) { "Update cache is unavailable" }
            val partial = File(directory, "download.part")
            try {
                download(partial)
                require(matches(partial, expectedSha256)) { checksumError }
                check(partial.renameTo(apk)) { "Could not move the verified APK into the cache" }
            } finally {
                partial.delete()
            }
        }

        directory.listFiles()?.forEach { candidate ->
            val version =
                cachedApkName
                    .matchEntire(candidate.name)
                    ?.groupValues
                    ?.get(1)
                    ?.toIntOrNull()
            if (candidate != apk && version != null && version <= installedVersion) candidate.delete()
        }
        return apk
    }

    companion object {
        fun sha256(file: File): String {
            val digest = MessageDigest.getInstance("SHA-256")
            file.inputStream().use { input ->
                val buffer = ByteArray(64 * 1024)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            return digest.digest().joinToString("") { "%02x".format(it) }
        }

        fun matches(
            file: File,
            expected: String,
        ): Boolean = file.isFile && file.length() > 0 && sha256(file) == expected.lowercase()
    }
}
