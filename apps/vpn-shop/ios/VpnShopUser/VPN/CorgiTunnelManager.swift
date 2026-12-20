import Foundation
import NetworkExtension

/// «Подключить» inside the app (iOS): starts the CorgiTunnel packet tunnel extension.
///
/// Used only when the build embeds the extension (CORGI_TUNNEL = YES, set by
/// scripts/ios/enable-extensions.py for a team with the Network Extension entitlement). Otherwise
/// `available` is false and the app keeps handing the subscription to Happ / v2RayTun.
@MainActor
final class CorgiTunnelManager {
    static let shared = CorgiTunnelManager()
    nonisolated static var available: Bool { (Bundle.main.object(forInfoDictionaryKey: "CorgiTunnelEnabled") as? String) == "YES" }
    nonisolated static var providerBundleId: String { (Bundle.main.bundleIdentifier ?? "shop.remnawave.user") + ".tunnel" }

    private var manager: NETunnelProviderManager?
    private var observer: NSObjectProtocol?
    // Saving a VPN profile may wait for system permission. A late reply must not
    // restart a cancelled tunnel or overwrite a newer connection.
    private var pendingConnection: UUID?
    private var latestLoad: UUID?
    var onStatus: ((NEVPNStatus) -> Void)?

    private var shared: UserDefaults? { UserDefaults(suiteName: CorgiXray.appGroup) }

    var status: NEVPNStatus {
        if pendingConnection != nil { return .connecting }
        return manager?.connection.status ?? .invalid
    }
    var lastError: String? { shared?.string(forKey: CorgiXray.keyError) }
    var servers: [String] { shared?.stringArray(forKey: CorgiXray.keyServers) ?? [] }
    var server: String {
        get { shared?.string(forKey: CorgiXray.keyServer) ?? "" }
        set { shared?.set(newValue, forKey: CorgiXray.keyServer); reload() }
    }
    var bypassRussian: Bool {
        get { shared?.bool(forKey: CorgiXray.keyBypassRu) ?? false }
        set { shared?.set(newValue, forKey: CorgiXray.keyBypassRu); reload() }
    }

    func load() {
        guard pendingConnection == nil else { return }
        loadProfile {}
    }

    private func loadProfile(_ done: @escaping @MainActor @Sendable () -> Void) {
        guard Self.available else { return done() }
        let request = UUID()
        latestLoad = request
        NETunnelProviderManager.loadAllFromPreferences { managers, _ in
            let found = managers?.first { ($0.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == Self.providerBundleId }
            let handoff = Handoff(found)
            Task { @MainActor [weak self] in
                guard let self, self.latestLoad == request else { return }
                self.manager = handoff.value
                self.watch()
                self.onStatus?(self.status)
                done()
            }
        }
    }

    func connect(subscription: String, _ completion: @escaping @MainActor @Sendable (Error?) -> Void) {
        guard Self.available, subscription.hasPrefix("https://") else {
            return completion(NSError(domain: "CorgiTunnel", code: 2, userInfo: [NSLocalizedDescriptionKey: "Нет подписки"]))
        }
        let request = UUID()
        pendingConnection = request
        loadProfile { [weak self] in
            guard let self, self.pendingConnection == request else { return }
            let manager = self.manager ?? NETunnelProviderManager()
            let proto = (manager.protocolConfiguration as? NETunnelProviderProtocol) ?? NETunnelProviderProtocol()
            proto.providerBundleIdentifier = Self.providerBundleId
            proto.serverAddress = "Corgi Lusi"
            proto.providerConfiguration = ["subscription": subscription]
            proto.disconnectOnSleep = false
            manager.protocolConfiguration = proto
            manager.localizedDescription = "Corgi Lusi"
            manager.isEnabled = true
            let handoff = Handoff(manager)
            manager.saveToPreferences { error in
                if let error {
                    Task { @MainActor in
                        guard self.pendingConnection == request else { return }
                        self.pendingConnection = nil
                        completion(error)
                    }
                    return
                }
                // A saved configuration must be loaded again before it can start.
                handoff.value.loadFromPreferences { error in
                    Task { @MainActor [weak self] in
                        guard let self, self.pendingConnection == request else { return }
                        self.pendingConnection = nil
                        if let error { return completion(error) }
                        let manager = handoff.value
                        self.manager = manager
                        self.watch()
                        do {
                            try manager.connection.startVPNTunnel()
                            completion(nil)
                        } catch {
                            completion(error)
                        }
                    }
                }
            }
        }
    }

    func disconnect() {
        pendingConnection = nil
        latestLoad = nil
        manager?.connection.stopVPNTunnel()
    }

    /// After «Сервер VPN» or «Что работает без VPN» changed: the running tunnel rebuilds its config.
    func reload() {
        guard let session = manager?.connection as? NETunnelProviderSession, session.status == .connected else { return }
        try? session.sendProviderMessage(Data("reload".utf8)) { _ in }
    }

    private func watch() {
        if let observer { NotificationCenter.default.removeObserver(observer) }
        observer = nil
        guard let connection = manager?.connection else { return }
        observer = NotificationCenter.default.addObserver(forName: .NEVPNStatusDidChange, object: connection, queue: .main) { [weak self] _ in
            // Delivered on the main queue (queue: .main).
            MainActor.assumeIsolated {
                guard let self else { return }
                self.onStatus?(self.status)
            }
        }
    }
}
