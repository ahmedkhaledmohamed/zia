import Foundation
import Combine
import StoreKit
import RevenueCat
import UserNotifications

// MARK: - Product Identifiers

enum SubscriptionProduct {
    static let plusMonthly = "zia_plus_monthly"
    static let plusAnnual = "zia_plus_annual"
    static let proMonthly = "zia_pro_monthly"
    static let proAnnual = "zia_pro_annual"
    // Founder lifetime removed — reintroduce when cost-per-user data is available
    // static let founderLifetime = "zia_founder_lifetime"

    static let all = [plusMonthly, plusAnnual, proMonthly, proAnnual]
}

// MARK: - Entitlement Identifiers

enum SubscriptionEntitlement {
    static let plus = "plus"
    static let pro = "pro"
    static let founder = "founder"
}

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

// MARK: - Offering Package Wrapper

struct SubscriptionPackage: Identifiable {
    let id: String
    let rcPackage: Package
    let productIdentifier: String
    let localizedPrice: String
    let period: String
    let tier: SubscriptionTier
    let isAnnual: Bool

    var savingsPercent: Int? {
        isAnnual ? 33 : nil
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

    @Published private(set) var tier: SubscriptionTier = .free
    @Published private(set) var isLoading = false

    #if DEBUG
    /// Debug override — set via Profile > Debug Tier Override picker.
    /// When non-nil, this tier is used instead of RevenueCat/backend.
    private var debugTierOverride: SubscriptionTier? {
        didSet {
            if let override = debugTierOverride {
                let old = tier
                tier = override
                if old != tier { print("[SubscriptionService] DEBUG tier override → \(tier.rawValue)") }
            }
        }
    }

    /// Set a debug tier override (nil to clear and use real tier)
    func setDebugTier(_ tier: SubscriptionTier?) {
        debugTierOverride = tier
    }
    #endif
    @Published private(set) var offerings: Offerings?
    @Published private(set) var purchaseError: String?
    @Published private(set) var preflightCache: PreflightData?

    // MARK: - Computed

    var isPlusOrAbove: Bool { tier >= .plus }
    var isProOrAbove: Bool { tier >= .pro }
    var isFounder: Bool { tier == .founder }

    // MARK: - RevenueCat API Key

    private static var revenueCatAPIKey: String {
        guard let key = Bundle.main.infoDictionary?["RevenueCatAPIKey"] as? String, !key.isEmpty else {
            fatalError("RevenueCatAPIKey not found in Info.plist — check xcconfig setup")
        }
        return key
    }

    // MARK: - Init

    private init() {}

    // MARK: - Configuration

    /// Call once on app launch, after authentication
    func configure() {
        Purchases.logLevel = .warn
        Purchases.configure(withAPIKey: Self.revenueCatAPIKey)
    }

    /// Set the authenticated user ID so RevenueCat tracks purchases per user
    func identifyUser(_ userId: Int) {
        Purchases.shared.logIn("\(userId)") { customerInfo, _, error in
            if let error = error {
                print("[SubscriptionService] Failed to identify user: \(error.localizedDescription)")
                return
            }
            Task { @MainActor in
                if let customerInfo = customerInfo {
                    self.updateTier(from: customerInfo)
                }
            }
        }
    }

    /// Clear user identity on sign out
    func logout() {
        Purchases.shared.logOut { _, _ in }
        tier = .free
    }

    // MARK: - Fetch Offerings

    func fetchOfferings() async {
        isLoading = true
        defer { isLoading = false }

        do {
            let rcOfferings = try await Purchases.shared.offerings()
            self.offerings = rcOfferings
        } catch {
            print("[SubscriptionService] Failed to fetch offerings: \(error.localizedDescription)")
        }
    }

    /// Get available packages for the paywall, grouped by tier
    func availablePackages() -> [SubscriptionPackage] {
        guard let current = offerings?.current else { return [] }

        return current.availablePackages.compactMap { pkg in
            let productId = pkg.storeProduct.productIdentifier
            let tier: SubscriptionTier
            let isAnnual: Bool

            switch productId {
            case SubscriptionProduct.plusMonthly:
                tier = .plus; isAnnual = false
            case SubscriptionProduct.plusAnnual:
                tier = .plus; isAnnual = true
            case SubscriptionProduct.proMonthly:
                tier = .pro; isAnnual = false
            case SubscriptionProduct.proAnnual:
                tier = .pro; isAnnual = true
            default:
                return nil
            }

            return SubscriptionPackage(
                id: productId,
                rcPackage: pkg,
                productIdentifier: productId,
                localizedPrice: pkg.storeProduct.localizedPriceString,
                period: isAnnual ? "/year" : (tier == .founder ? " lifetime" : "/month"),
                tier: tier,
                isAnnual: isAnnual
            )
        }
    }

    // MARK: - Purchase

    func purchase(package: SubscriptionPackage) async -> Bool {
        isLoading = true
        purchaseError = nil
        defer { isLoading = false }

        do {
            let result = try await Purchases.shared.purchase(package: package.rcPackage)

            if !result.userCancelled {
                updateTier(from: result.customerInfo)
                Analytics.capture("subscription_started", properties: [
                    "product_id": package.productIdentifier,
                    "tier": package.tier.rawValue
                ])
                return true
            }
            return false
        } catch {
            purchaseError = error.localizedDescription
            print("[SubscriptionService] Purchase failed: \(error.localizedDescription)")
            return false
        }
    }

    // MARK: - Restore

    func restore() async -> Bool {
        isLoading = true
        purchaseError = nil
        defer { isLoading = false }

        do {
            let customerInfo = try await Purchases.shared.restorePurchases()
            updateTier(from: customerInfo)
            return tier != .free
        } catch {
            purchaseError = error.localizedDescription
            print("[SubscriptionService] Restore failed: \(error.localizedDescription)")
            return false
        }
    }

    // MARK: - Sync Tier

    /// Sync tier from RevenueCat on app launch
    func syncTier() async {
        #if DEBUG
        if debugTierOverride != nil { return } // Skip sync when debug override active
        #endif
        do {
            let customerInfo = try await Purchases.shared.customerInfo()
            updateTier(from: customerInfo)
        } catch {
            print("[SubscriptionService] Failed to sync tier: \(error.localizedDescription)")
            // Fall back to backend tier
            await syncTierFromBackend()
        }
    }

    /// Fallback: fetch tier from backend API
    private func syncTierFromBackend() async {
        do {
            let usageClient = UsageClient()
            let tierResponse = try await usageClient.getTierInfo()
            let backendTier = SubscriptionTier(rawValue: tierResponse.currentTier) ?? .free
            self.tier = backendTier
        } catch {
            print("[SubscriptionService] Backend tier sync failed: \(error.localizedDescription)")
        }
    }

    // MARK: - Preflight

    /// Fetch all quotas from backend and cache locally for instant gate checks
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
            let isPremium = json["is_premium"] as? Bool ?? false
            let bannerText = json["banner_text"] as? String
            let showPaywall = json["show_paywall_prompt"] as? Bool ?? false

            var quotas: [String: PreflightQuota] = [:]
            if let quotaDict = json["quotas"] as? [String: [String: Any]] {
                for (key, val) in quotaDict {
                    quotas[key] = PreflightQuota(
                        allowed: val["allowed"] as? Bool ?? true,
                        limit: val["limit"] as? Int ?? 5,
                        used: val["used"] as? Int ?? 0,
                        remaining: val["remaining"] as? Int ?? 5
                    )
                }
            }

            // Calculate next Monday for reset date
            let calendar = Calendar.current
            let now = Date()
            let weekday = calendar.component(.weekday, from: now)
            let daysUntilMonday = (9 - weekday) % 7
            let nextMonday = calendar.date(byAdding: .day, value: daysUntilMonday == 0 ? 7 : daysUntilMonday, to: now)

            preflightCache = PreflightData(
                tier: tierStr,
                isPremium: isPremium,
                quotas: quotas,
                bannerText: bannerText,
                showPaywallPrompt: showPaywall,
                resetsAt: nextMonday
            )
        } catch {
            print("[SubscriptionService] Preflight fetch failed: \(error.localizedDescription)")
        }
    }

    // MARK: - Private

    private func updateTier(from customerInfo: CustomerInfo) {
        let oldTier = tier

        if customerInfo.entitlements[SubscriptionEntitlement.founder]?.isActive == true {
            tier = .founder
        } else if customerInfo.entitlements[SubscriptionEntitlement.pro]?.isActive == true {
            tier = .pro
        } else if customerInfo.entitlements[SubscriptionEntitlement.plus]?.isActive == true {
            tier = .plus
        } else {
            tier = .free
        }

        // M-PAY.5: Notify user of tier changes
        if oldTier != tier && oldTier != .free {
            notifyTierChange(from: oldTier, to: tier)
        }
    }

    /// Schedule a local notification when tier changes (M-PAY.5)
    private func notifyTierChange(from oldTier: SubscriptionTier, to newTier: SubscriptionTier) {
        let content = UNMutableNotificationContent()

        if newTier > oldTier {
            content.title = "Welcome to \(newTier.displayName)!"
            content.body = "Your subscription has been upgraded. Enjoy your new features."
            content.sound = .default
        } else if newTier == .free {
            content.title = "Subscription Expired"
            content.body = "Your \(oldTier.displayName) plan has ended. Upgrade anytime to restore access."
            content.sound = .default
        } else {
            content.title = "Plan Changed"
            content.body = "Your plan has been updated to \(newTier.displayName)."
            content.sound = .default
        }

        let request = UNNotificationRequest(
            identifier: "tier_change_\(UUID().uuidString)",
            content: content,
            trigger: UNTimeIntervalNotificationTrigger(timeInterval: 1, repeats: false)
        )

        UNUserNotificationCenter.current().add(request)
    }
}
