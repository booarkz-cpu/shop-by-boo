package shop.corgi.client.core

import java.io.File
import shop.corgi.update.ApkCache

/** v1.6.1 (N11): the downloaded APK is installed only when its SHA-256 is the one of the release manifest. */
object ApkCheck {
    private val cache = ApkCache("corgi-lusi-client")

    fun sha256(file: File): String = ApkCache.sha256(file)

    fun matches(file: File, expected: String): Boolean = ApkCache.matches(file, expected)

    fun cacheUpdate(directory: File, update: Update, installedVersion: Int, checksumError: String, download: (File) -> Unit): File =
        cache.store(directory, update.versionCode, installedVersion, update.sha256, checksumError, download)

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
