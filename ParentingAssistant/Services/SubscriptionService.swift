import Foundation
import Combine
import UserNotifications

// MARK: - Subscription Tier

enum SubscriptionTier: String, Comparable {
    case free
    case plus
    case pro
    case founder

    var displayName: String {
        switch self {
        case .free: return "Free"
        case .plus: return "Plus"
        case .pro: return "Pro"
        case .founder: return "Founder"
        }
    }

    var sortOrder: Int {
        switch self {
        case .free: return 0
        case .plus: return 1
        case .pro: return 2
        case .founder: return 3
        }
    }

    static func < (lhs: SubscriptionTier, rhs: SubscriptionTier) -> Bool {
        lhs.sortOrder < rhs.sortOrder
    }
}

// MARK: - Preflight Cache

struct PreflightQuota {
    let allowed: Bool
    let limit: Int
    let used: Int
    let remaining: Int
}

struct PreflightData {
    let tier: String
    let isPremium: Bool
    let quotas: [String: PreflightQuota]
    let bannerText: String?
    let showPaywallPrompt: Bool
    let resetsAt: Date?
}

// MARK: - SubscriptionService

@MainActor
final class SubscriptionService: ObservableObject {
    static let shared = SubscriptionService()

    // MARK: - Published State

    /// Tier is always .free — all features are unlocked server-side.
    @Published private(set) var tier: SubscriptionTier = .free
    @Published private(set) var isLoading = false
    @Published private(set) var purchaseError: String?
    @Published private(set) var preflightCache: PreflightData?

    // MARK: - Computed (always true — everything is free)

    var isPlusOrAbove: Bool { true }
    var isProOrAbove: Bool { true }
    var isFounder: Bool { true }

    // MARK: - Init

    private init() {}

    // MARK: - Configuration (no-op, RevenueCat removed)

    func configure() {}

    func identifyUser(_ userId: Int) {}

    func logout() {
        tier = .free
    }

    // MARK: - Preflight

    /// Fetch all quotas from backend and cache locally for instant gate checks.
    /// Backend now returns is_premium: true and unlimited quotas for everyone.
    func fetchPreflight() async {
        guard let jwt = AppSession.shared.jwt else { return }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/subscription/preflight")
        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        do {
            let (data, _) = try await URLSession.shared.data(for: request)
            let json = try JSONSerialization.jsonObject(with: data) as? [String: Any] ?? [:]

            let tierStr = json["tier"] as? String ?? "free"
            let isPremium = json["is_premium"] as? Bool ?? true
            let bannerText = json["banner_text"] as? String

            var quotas: [String: PreflightQuota] = [:]
            if let quotaDict = json["quotas"] as? [String: [String: Any]] {
                for (key, val) in quotaDict {
                    quotas[key] = PreflightQuota(
                        allowed: val["allowed"] as? Bool ?? true,
                        limit: val["limit"] as? Int ?? 999,
                        used: val["used"] as? Int ?? 0,
                        remaining: val["remaining"] as? Int ?? 999
                    )
                }
            }

            preflightCache = PreflightData(
                tier: tierStr,
                isPremium: isPremium,
                quotas: quotas,
                bannerText: bannerText,
                showPaywallPrompt: false,
                resetsAt: nil
            )
        } catch {
            print("[SubscriptionService] Preflight fetch failed: \(error.localizedDescription)")
        }
    }

    // MARK: - Sync (no-op, everything is free)

    func syncTier() async {}

    // MARK: - Restore (no-op)

    func restore() async -> Bool {
        return true
    }

    #if DEBUG
    func setDebugTier(_ tier: SubscriptionTier?) {
        // No-op — kept for compile compatibility with ProfileView debug section
    }
    #endif
}
