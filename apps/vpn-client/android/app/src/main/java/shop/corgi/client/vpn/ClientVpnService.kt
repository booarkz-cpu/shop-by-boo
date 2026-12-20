package shop.corgi.client.vpn

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.net.VpnService
import android.os.Build
import android.os.ParcelFileDescriptor
import shop.corgi.client.R
import android.os.PowerManager
import shop.corgi.client.core.ConfigBuilder
import shop.corgi.client.core.Logs
import shop.corgi.client.core.Settings
import shop.corgi.client.core.SubInfo
import shop.corgi.client.core.tr
import shop.corgi.client.data.Store
import shop.corgi.client.data.VaultUnavailable
import shop.corgi.client.engine.Xray
import shop.corgi.client.ui.MainActivity
import kotlin.concurrent.thread

/** The tunnel: VpnService + Xray-core with the active profile's config; apps included or left out as the user chose. */
class ClientVpnService : VpnService() {
    // Native start/stop and TUN ownership are confined to coreWorker. UI state belongs to the main looper.
    private val requests = ConnectionRequests()
    private val main by lazy { android.os.Handler(mainLooper) }
    private var tun: ParcelFileDescriptor? = null
    private var wake: PowerManager.WakeLock? = null
    @Volatile private var speedThread: Thread? = null
    @Volatile private var failoverThread: Thread? = null
    @Volatile private var verifyThread: Thread? = null

    private var latestStartId = 0

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        latestStartId = startId
        if (shutdownInProgress) return START_NOT_STICKY
        if (intent?.action == ACTION_STOP) { shutdown(); return START_NOT_STICKY }
        // Repeated service starts must not create another core or replace a working tunnel.
        if (requests.hasCurrent()) return START_STICKY
        return startConnection(startId, STATE_CONNECTING)
    }

    private fun startConnection(startId: Int, startingState: String): Int {
        if (!Xray.available()) { error(this, tr("В этой сборке нет движка Xray", "This build has no Xray engine", "У цій збірці немає рушія Xray")); state(this, STATE_OFF); stopSelf(startId); return START_NOT_STICKY }
        try { foreground() } catch (exc: Exception) {
            // Android refuses a foreground service it does not allow (e.g. a type the system rejects): say why instead of crashing.
            error(this, exc.message ?: exc.javaClass.simpleName); Logs(filesDir).app("[VPN] foreground refused: $exc"); state(this, STATE_OFF); stopSelf(startId)
            return START_NOT_STICKY
        }
        val ticket = requests.begin()
        state(this, startingState)
        coreWorker.execute {
            if (!requests.isCurrent(ticket)) return@execute
            try {
                val store = Store(this)
                val s = store.settings
                val selection = store.connectionSelection()
                val profile = selection.profile
                if (store.profilesLocked || store.settingsLocked) {
                    throw VaultUnavailable(tr(
                        "Хранилище недоступно, профили не изменены",
                        "Storage is unavailable, profiles were not changed",
                        "Сховище недоступне, профілі не змінено",
                    ))
                }
                if (profile == null) throw IllegalStateException(tr("Добавьте подписку или сервер", "Add a subscription or a server", "Додайте підписку або сервер"))
                check(!selection.mustChoose) { tr("Выберите сервер", "Choose a server", "Виберіть сервер") }
                val logs = Logs(filesDir)
                logs.rotate(s.logHours)
                // v1.8.1 (N12): Geek Mode — the hand-edited JSON, only when it still passes the checks.
                val geek = store.geekConfig.takeIf { s.geekMode && shop.corgi.client.core.GeekConfig.problem(it) == null }
                if (s.geekMode && geek == null) logs.app("[VPN] Geek Mode: the edited config is not valid — the generated one is used")
                val raw = when {
                    geek != null -> ConfigBuilder.fromJson(geek, s, store.geoReady())
                    profile.kind == "json" -> ConfigBuilder.fromJson(profile.json, s, store.geoReady())
                    profile.configs.isNotEmpty() -> ConfigBuilder.fromJson(profile.configFor(selection.server)!!, s, store.geoReady())
                    else -> ConfigBuilder.build(profile.servers(), selection.server, s, store.geoReady())
                }
                // v1.6.0 (N10): a SOCKS inbound of this connection only, for the external address on the main screen.
                val check = shop.corgi.client.core.IpCheck.random(java.net.ServerSocket(0).use { it.localPort })
                val config = org.json.JSONObject(raw).also {
                    ConfigBuilder.extras(it, s, logs.xray.absolutePath, logs.access.absolutePath)
                    (it.optJSONArray("inbounds") ?: org.json.JSONArray().also { a -> it.put("inbounds", a) }).put(check.inbound())
                }.toString()
                val tags = org.json.JSONObject(config).optJSONArray("outbounds")?.let { a -> (0 until a.length()).map { a.getJSONObject(it) } }
                    ?.filter { it.optString("protocol") !in listOf("freedom", "blackhole", "dns") }?.map { it.optString("tag") }?.filter { it.isNotBlank() } ?: emptyList()
                if (!requests.isCurrent(ticket)) return@execute
                logs.app("[VPN] connect ${profile.title} / ${selection.server} mode=${s.tunnelMode}")
                fun startCore(fd: Int) {
                    if (!requests.isCurrent(ticket)) return
                    requireSelection(store, selection)
                    Xray.start(this, config, fd) {
                        main.post { if (requests.isCurrent(ticket)) shutdown() }
                    }
                    // Stop or a profile switch can arrive while the native start is running.
                    if (!requests.isCurrent(ticket)) return
                    requireSelection(store, selection)
                    main.post {
                        if (requests.isCurrent(ticket)) {
                            try {
                                ipCheck = check
                                afterStart(s, tags, check, ticket, selection)
                            } catch (exc: Exception) {
                                error(this, exc.message ?: exc.javaClass.simpleName)
                                shutdown()
                            }
                        }
                    }
                }
                if (s.tunnelMode == "proxy") {
                    // «Только прокси»: no VPN interface and no key icon — apps that support a proxy use 127.0.0.1 (or this phone's address).
                    startCore(0)
                    return@execute
                }
                if (ConfigBuilder.needsGeo(config) && !store.geoReady()) throw IllegalStateException(tr("Нужны geo-файлы: «Маршруты → Скачать geo-файлы»", "Geo files needed: «Routing → Download geo files»", "Потрібні geo-файли: «Маршрути → Завантажити geo-файли»"))
                val builder = Builder().setSession(getString(R.string.app_name)).setMtu(s.mtu)
                    .addAddress("172.19.0.1", 30).addRoute("0.0.0.0", 0).addDnsServer(s.dns.firstOrNull { !it.contains("/") } ?: "1.1.1.1")
                if (s.ipv6) builder.addAddress("fdfe:dcba:9876::1", 126).addRoute("::", 0)
                when (if (s.appsMode == "only" && s.apps.none { it != packageName }) "all" else s.appsMode) {
                    // Only the chosen apps go through the tunnel (this app is never one of them).
                    "only" -> s.apps.filter { it != packageName }.forEach { app -> runCatching { builder.addAllowedApplication(app) } }
                    // Xray's own sockets must not loop into the tunnel: the app itself always goes direct.
                    else -> {
                        builder.addDisallowedApplication(packageName)
                        if (s.appsMode == "except") s.apps.forEach { app -> runCatching { builder.addDisallowedApplication(app) } }
                    }
                }
                if (Build.VERSION.SDK_INT >= 29) builder.setMetered(false)
                if (!requests.isCurrent(ticket)) return@execute
                requireSelection(store, selection)
                val fd = builder.establish() ?: throw IllegalStateException(tr("Нет разрешения на VPN", "No VPN permission", "Немає дозволу на VPN"))
                tun = fd
                startCore(fd.fd)
            } catch (exc: Exception) {
                main.post {
                    if (!requests.isCurrent(ticket)) return@post
                    error(this, exc.message ?: exc.javaClass.simpleName)
                    Logs(filesDir).app("[VPN] error ${exc.message ?: exc.javaClass.simpleName}")
                    shutdown()
                }
            }
        }
        return START_STICKY
    }

    private fun requireSelection(store: Store, expected: Store.ConnectionSelection) {
        check(store.connectionSelection() == expected && !store.profilesLocked) {
            tr("Выбор сервера изменился. Подключитесь снова", "Server selection changed. Connect again", "Вибір сервера змінився. Підключіться знову")
        }
    }

    private fun afterStart(s: Settings, tags: List<String>, check: shop.corgi.client.core.IpCheck, ticket: Long, selection: Store.ConnectionSelection) {
        session = Session(System.currentTimeMillis())
        // v1.10.0: «подключён» only after a page answered through the tunnel; a silent server gives a warning after
        // Verify.WARN_MS, the VPN stays up and the check goes on (owner's decision № 22).
        state(this, STATE_CHECKING)
        QuickTile.refresh(this)
        val verifyWorker = thread(start = false) {
            val started = System.currentTimeMillis()
            var shown = STATE_CHECKING
            while (Xray.running && verifyThread == Thread.currentThread()) {
                val answered = shop.corgi.client.core.ExternalIp.probe(check, s.pingUrl)
                if (!Xray.running || verifyThread != Thread.currentThread()) break
                val since = System.currentTimeMillis() - started
                val next = shop.corgi.client.core.Verify.state(answered, since)
                if (next != shown) {
                    shown = next
                    main.post {
                        if (requests.isCurrent(ticket)) {
                            state(this, next)
                            QuickTile.refresh(this)
                        }
                    }
                    if (next == STATE_NO_ANSWER) Logs(filesDir).app("[VPN] the server does not answer through the tunnel (${s.pingUrl})")
                }
                if (answered) break
                try { Thread.sleep(shop.corgi.client.core.Verify.pause(since)) } catch (_: InterruptedException) { break }
            }
        }
        verifyThread = verifyWorker
        verifyWorker.start()
        if (s.wakelock) wake = getSystemService(PowerManager::class.java)?.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "corgi:vpn")?.apply { acquire() }
        val speedWorker = thread(start = false) {
            // Once a second: bytes through the proxy outbounds since the previous second — for the main screen
            // (v1.5.0) and, when chosen, the notification. Xray's counters reset on reading: this is the only reader.
            // v1.7.3 (N12): the traffic by day — through the VPN and direct — saved every 10 seconds.
            val store = Store(this)
            var vpn = 0L
            var direct = 0L
            var tick = 0
            while (Xray.running && speedThread == Thread.currentThread()) {
                val up = tags.sumOf { Xray.traffic(it, "uplink") }
                val down = tags.sumOf { Xray.traffic(it, "downlink") }
                if (!requests.isCurrent(ticket)) break
                session = session.add(up, down)
                vpn += up + down
                direct += Xray.traffic("direct", "uplink") + Xray.traffic("direct", "downlink")
                // v1.8.2 (N12): the widget's speed every 3 seconds, only when a widget is on the home screen.
                if (tick % 3 == 2 && runCatching { ClientWidget.present(this) }.getOrDefault(false)) runCatching { ClientWidget.refresh(this) }
                if (++tick % 10 == 0 && (vpn > 0 || direct > 0)) {
                    runCatching { store.addTraffic(vpn, direct) }
                    vpn = 0
                    direct = 0
                }
                if (s.speedNotification) {
                    runCatching { getSystemService(NotificationManager::class.java)?.notify(7, notification("↑ ${SubInfo.bytes(up)}/s  ↓ ${SubInfo.bytes(down)}/s")) }
                }
                try { Thread.sleep(1000) } catch (_: InterruptedException) { break }
            }
        }
        speedThread = speedWorker
        speedWorker.start()
        if (s.smartFailover) watch(s, check, ticket, selection)
    }

    /**
     * v1.7.1 (N12): Smart Failover — the page of «URL проверки» through the tunnel every 10 s; no answer for the chosen
     * time → the fastest other server of the provider, and the tunnel comes back up on it.
     */
    private fun watch(s: Settings, check: shop.corgi.client.core.IpCheck, ticket: Long, selection: Store.ConnectionSelection) {
        val failoverWorker = thread(start = false) {
            val failover = shop.corgi.client.core.Failover(s.failoverSeconds * 1000L)
            while (Xray.running && failoverThread == Thread.currentThread()) {
                try { Thread.sleep(shop.corgi.client.core.Failover.PROBE_MS) } catch (_: InterruptedException) { break }
                if (!Xray.running || failoverThread != Thread.currentThread()) break
                val ok = shop.corgi.client.core.ExternalIp.probe(check, s.pingUrl)
                if (!failover.record(ok, System.currentTimeMillis())) continue
                val store = Store(this)
                if (!requests.isCurrent(ticket) || store.connectionSelection() != selection) break
                val profile = selection.profile
                // Unreadable profiles are not "no profiles": keep this server and do not stop the tunnel.
                if (store.profilesLocked) continue
                if (profile == null || profile.kind == "json" || profile.configs.isNotEmpty()) break
                val keys = profile.servers().map { shop.corgi.client.core.Ping.key(it) }
                val next = shop.corgi.client.core.Failover.next(keys, selection.server, store.pings) ?: break
                main.post {
                    if (requests.isCurrent(ticket) && store.selectIfCurrent(selection, next)) {
                        Logs(filesDir).app("[VPN] failover ${selection.server} -> $next: no answer for ${s.failoverSeconds} s")
                        restart()
                    }
                }
                break
            }
        }
        failoverThread = failoverWorker
        failoverWorker.start()
    }

    /** The tunnel again with the server now chosen, without leaving the foreground. */
    private fun restart() {
        releaseSession()
        runCatching {
            prepareStart(this)
            // Startup follows cleanup on the same worker. Avoid queuing a service intent after cancellation.
            startConnection(latestStartId, STATE_RECONNECTING)
        }.onFailure { shutdown() }
    }

    override fun onRevoke() {
        main.post { shutdown() }
    }

    override fun onDestroy() {
        if (requests.hasCurrent()) {
            releaseSession()
            state(this, STATE_OFF)
        }
        super.onDestroy()
    }

    private fun releaseSession(onReleased: () -> Unit = {}) {
        requests.cancel()
        speedThread = null
        failoverThread = null
        verifyThread = null
        ipCheck = null
        session = Session()
        runCatching { wake?.takeIf { it.isHeld }?.release() }
        wake = null
        coreWorker.execute {
            Xray.stop()
            try { tun?.close() } catch (_: Exception) { }
            tun = null
            onReleased()
        }
    }

    private fun shutdown() {
        if (shutdownInProgress) return
        shutdownInProgress = true
        // Cancel callbacks immediately. Show off only after the worker stops Xray and closes the tunnel.
        releaseSession {
            main.post {
                if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE)
                else @Suppress("DEPRECATION") stopForeground(true)
                stopSelf()
                Logs(filesDir).app("[VPN] stopped")
                shutdownInProgress = false
                state(this, STATE_OFF)
                QuickTile.refresh(this)
            }
        }
        state(this, STATE_STOPPING)
        QuickTile.refresh(this)
        Logs(filesDir).app("[VPN] stopping")
    }

    private fun foreground() {
        val manager = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26 && manager?.getNotificationChannel(CHANNEL) == null)
            manager?.createNotificationChannel(NotificationChannel(CHANNEL, "VPN", NotificationManager.IMPORTANCE_LOW))
        val notification = notification(getString(R.string.connected))
        // «Только прокси» runs without the VPN permission: a «special use» foreground service (declared in the manifest).
        val type = if (Store(this).settings.tunnelMode == "proxy") ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else ServiceInfo.FOREGROUND_SERVICE_TYPE_SYSTEM_EXEMPTED
        if (Build.VERSION.SDK_INT >= 34) startForeground(7, notification, type)
        else startForeground(7, notification)
    }

    private fun notification(text: String): Notification {
        val open = PendingIntent.getActivity(this, 1, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val stop = PendingIntent.getService(this, 2, Intent(this, ClientVpnService::class.java).setAction(ACTION_STOP), PendingIntent.FLAG_IMMUTABLE)
        val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CHANNEL) else @Suppress("DEPRECATION") Notification.Builder(this)
        return builder.setSmallIcon(R.drawable.corgi_logo).setContentTitle(getString(R.string.app_name))
            .setContentText(text).setOngoing(true).setOnlyAlertOnce(true).setContentIntent(open)
            .addAction(Notification.Action.Builder(null, getString(R.string.disconnect), stop).build()).build()
    }

    companion object {
        const val ACTION_START = "shop.corgi.client.START"
        /** v1.6.0 (N10): the SOCKS inbound of the running connection for the external address (null when off). */
        @Volatile var ipCheck: shop.corgi.client.core.IpCheck? = null

        const val ACTION_STOP = "shop.corgi.client.STOP"
        const val CHANNEL = "corgi_client_vpn"
        const val STATE_OFF = "off"
        const val STATE_CONNECTING = "connecting"
        const val STATE_RECONNECTING = "reconnecting"
        const val STATE_STOPPING = "stopping"
        const val STATE_ON = "on"

        /** v1.10.0: the core runs, the tunnel has not answered yet / has not answered for Verify.WARN_MS. */
        const val STATE_CHECKING = "checking"
        const val STATE_NO_ANSWER = "no_answer"
        private val coreWorker = java.util.concurrent.Executors.newSingleThreadExecutor()
        @Volatile private var shutdownInProgress = false
        private val permissions = ConnectionRequests()
        private var pendingSelection: Store.ConnectionSelection? = null
        val listeners = java.util.concurrent.CopyOnWriteArrayList<(String) -> Unit>()

        /** v1.5.0: the running session for the main screen — when it began and the traffic of its last second and in all. */
        @Volatile var session: Session = Session()
            private set

        private fun prefs(context: Context) = context.getSharedPreferences("client_vpn", 0)

        private fun state(context: Context, value: String) {
            prefs(context).edit().putString("state", value).apply()
            listeners.toList().forEach { it(value) }
            ClientWidget.refresh(context)
        }

        private fun error(context: Context, value: String) { prefs(context).edit().putString("error", value).apply() }

        fun current(context: Context): String = when {
            shutdownInProgress -> STATE_STOPPING
            permissions.hasCurrent() -> STATE_CONNECTING
            // A process killed during cleanup cannot still be stopping when it starts again.
            else -> prefs(context).getString("state", STATE_OFF)?.takeUnless { it == STATE_STOPPING } ?: STATE_OFF
        }

        internal fun beginPermission(context: Context): Long {
            pendingSelection = Store(context).connectionSelection()
            val ticket = permissions.begin()
            listeners.forEach { it(current(context)) }
            return ticket
        }

        internal fun finishPermission(context: Context, ticket: Long, granted: Boolean) {
            if (!permissions.complete(ticket)) return
            val original = pendingSelection
            pendingSelection = null
            if (granted && original?.profile != null && !original.mustChoose && Store(context).connectionSelection() == original) {
                runCatching { start(context) }.onFailure {
                    error(context, tr("Не удалось запустить VPN", "Could not start VPN", "Не вдалося запустити VPN"))
                    state(context, STATE_OFF)
                }
            } else {
                if (granted) error(context, tr("Выберите сервер заново", "Select the server again", "Виберіть сервер знову"))
                listeners.forEach { it(current(context)) }
            }
        }

        fun lastError(context: Context): String = prefs(context).getString("error", "").orEmpty()

        private fun prepareStart(context: Context) {
            permissions.cancel()
            pendingSelection = null
            // A start (by the user, or after a trusted Wi-Fi) ends a pause of «Доверенные Wi-Fi».
            prefs(context).edit().remove("error").remove("paused_trusted").apply()
        }

        fun start(context: Context) {
            if (shutdownInProgress) return
            prepareStart(context)
            val intent = Intent(context, ClientVpnService::class.java).setAction(ACTION_START)
            if (Build.VERSION.SDK_INT >= 26) context.startForegroundService(intent) else context.startService(intent)
            if (current(context) == STATE_OFF) state(context, STATE_CONNECTING)
        }

        fun stop(context: Context) {
            if (shutdownInProgress) return
            permissions.cancel()
            pendingSelection = null
            if (current(context) == STATE_OFF) {
                listeners.forEach { it(STATE_OFF) }
                return
            }
            context.startService(Intent(context, ClientVpnService::class.java).setAction(ACTION_STOP))
        }
    }
}
