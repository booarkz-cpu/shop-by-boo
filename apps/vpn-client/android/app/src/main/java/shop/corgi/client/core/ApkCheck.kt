package shop.corgi.client.core

import java.io.File
import java.security.MessageDigest

/** v1.6.1 (N11): the downloaded APK is installed only when its SHA-256 is the one of the release manifest. */
object ApkCheck {
    fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }

    fun matches(file: File, expected: String): Boolean = file.isFile && file.length() > 0 && sha256(file) == expected.lowercase()

    /**
     * The settings screen, activity and background job can request the same APK together.
     * Keep staging private until verification and retain cached packages that can still be installed.
     */
    @Synchronized
    fun cacheUpdate(directory: File, update: Update, installedVersion: Int, checksumError: String, download: (File) -> Unit): File {
        val apk = File(directory, "corgi-lusi-client-${update.versionCode}.apk")
        if (!matches(apk, update.sha256)) {
            check(directory.isDirectory || directory.mkdirs()) { "Update cache is unavailable" }
            val partial = File(directory, "download.part")
            try {
                download(partial)
                require(matches(partial, update.sha256)) { checksumError }
                check(partial.renameTo(apk)) { "Could not move the verified APK into the cache" }
            } finally {
                partial.delete()
            }
        }

        directory.listFiles()?.forEach { candidate ->
            val version = cachedApkName.matchEntire(candidate.name)?.groupValues?.get(1)?.toIntOrNull()
            if (candidate != apk && version != null && version <= installedVersion) candidate.delete()
        }
        return apk
    }

    private val cachedApkName = Regex("corgi-lusi-client-([1-9][0-9]*)\\.apk")

    /**
     * v1.9.2: whether the background job installs the downloaded update itself: from Android 12 the system can do it
     * without asking; before that it always asks, and the question cannot be shown from the background. Since v1.9.7 a
     * working VPN does not hold the update back (see [resumeAfterUpdate]).
     */
    fun installNow(sdk: Int): Boolean = sdk >= 31

    /**
     * v1.9.7 (owner, 2026-11-13: «полностью автоматическое обновление без участия пользователя»): the update is installed
     * under a working VPN too. Installing restarts the app and cuts the tunnel for a few seconds; the app remembers it
     * and starts the tunnel again as soon as the new version is in place (MY_PACKAGE_REPLACED, [shop.corgi.client.vpn.BootReceiver]).
     */
    fun resumeAfterUpdate(flagged: Boolean, tunNeedsPermission: Boolean): Boolean = flagged && !tunNeedsPermission

    /** Once a day at most, unless forced. */
    fun due(now: Long, last: Long, force: Boolean = false): Boolean = force || now - last >= DAY_MS

    /**
     * v1.9.6: whether the release manifest is asked again. Every 3 hours at most: a day-long pause hid a release that came
     * out after the morning check until the next day. A remembered update that is not newer than the installed app
     * (it has just been installed) does not count.
     */
    fun checkDue(now: Long, last: Long, force: Boolean = false): Boolean = force || last <= 0L || now - last >= CHECK_MS || now < last

    /** v1.9.6: the remembered update, only while it is still newer than the installed version. */
    fun stillNewer(cached: Update?, current: Int): Update? = cached?.takeIf { it.versionCode > current }

    const val DAY_MS = 86_400_000L
    const val CHECK_MS = 3 * 3_600_000L

    /** How often the background job runs (any network). */
    const val JOB_MS = 6 * 3_600_000L
}
