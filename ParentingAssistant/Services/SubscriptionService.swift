import Foundation
import Combine
import StoreKit
import RevenueCat

// MARK: - Product Identifiers

enum SubscriptionProduct {
    static let plusMonthly = "zia_plus_monthly"
    static let plusAnnual = "zia_plus_annual"
    static let proMonthly = "zia_pro_monthly"
    static let proAnnual = "zia_pro_annual"
    static let founderLifetime = "zia_founder_lifetime"

    static let all = [plusMonthly, plusAnnual, proMonthly, proAnnual, founderLifetime]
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

// MARK: - SubscriptionService

@MainActor
final class SubscriptionService: ObservableObject {
    static let shared = SubscriptionService()

    // MARK: - Published State

    @Published private(set) var tier: SubscriptionTier = .free
    @Published private(set) var isLoading = false
    @Published private(set) var offerings: Offerings?
    @Published private(set) var purchaseError: String?

    // MARK: - Computed

    var isPlusOrAbove: Bool { tier >= .plus }
    var isProOrAbove: Bool { tier >= .pro }
    var isFounder: Bool { tier == .founder }

    // MARK: - RevenueCat API Key

    // This key is safe to include in client code — it's a public API key
    // that can only be used to make purchases (not refunds or admin actions)
    private static let revenueCatAPIKey = "appl_PLACEHOLDER_REPLACE_IN_APP_STORE_CONNECT"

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
            case SubscriptionProduct.founderLifetime:
                tier = .founder; isAnnual = false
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

    // MARK: - Private

    private func updateTier(from customerInfo: CustomerInfo) {
        if customerInfo.entitlements[SubscriptionEntitlement.founder]?.isActive == true {
            tier = .founder
        } else if customerInfo.entitlements[SubscriptionEntitlement.pro]?.isActive == true {
            tier = .pro
        } else if customerInfo.entitlements[SubscriptionEntitlement.plus]?.isActive == true {
            tier = .plus
        } else {
            tier = .free
        }
    }
}
