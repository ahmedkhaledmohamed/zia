import SwiftUI

// MARK: - Server-Driven Config Models

struct PaywallFeatureRow: Codable {
    let icon: String
    let title: String
    let free: String?
    let plus: String?
    let pro: String?
}

struct PaywallTierPricing: Codable {
    let monthlyPrice: String?
    let annualPrice: String?
    let annualSavings: String?
    let lifetimePrice: String?
    let productIds: [String: String]

    enum CodingKeys: String, CodingKey {
        case monthlyPrice = "monthly_price"
        case annualPrice = "annual_price"
        case annualSavings = "annual_savings"
        case lifetimePrice = "lifetime_price"
        case productIds = "product_ids"
    }
}

struct PaywallConfig: Codable {
    let features: [PaywallFeatureRow]
    let tiers: [String: PaywallTierPricing]
    let termsUrl: String
    let privacyUrl: String
    let appleDisclosure: String
    let defaultPlan: String
    let defaultTier: String
    let ctaText: String
    let restoreText: String
    let headline: String
    let subheadline: String

    enum CodingKeys: String, CodingKey {
        case features, tiers
        case termsUrl = "terms_url"
        case privacyUrl = "privacy_url"
        case appleDisclosure = "apple_disclosure"
        case defaultPlan = "default_plan"
        case defaultTier = "default_tier"
        case ctaText = "cta_text"
        case restoreText = "restore_text"
        case headline, subheadline
    }
}

// MARK: - PaywallView

struct PaywallView: View {
    /// Why this paywall was shown (for analytics)
    var triggerReason: String = "manual_upgrade"

    @Environment(\.dismiss) private var dismiss
    @ObservedObject private var subscriptionService = SubscriptionService.shared

    @State private var selectedTier: SubscriptionTier = .plus
    @State private var isAnnual = true
    @State private var config: PaywallConfig?
    @State private var isLoadingConfig = true
    @State private var purchaseSuccess = false
    @State private var showRestoreAlert = false
    @State private var restoreMessage = ""
    @State private var purchaseErrorText: String?

    // Fallback feature rows if server config fails
    private static let fallbackFeatures: [PaywallFeatureRow] = [
        .init(icon: "fork.knife", title: "Meal plans per week", free: "5", plus: "25", pro: "Unlimited"),
        .init(icon: "bubble.left.and.bubble.right.fill", title: "Chat messages per week", free: "10", plus: "50", pro: "Unlimited"),
        .init(icon: "paintpalette.fill", title: "All 8 agents", free: "3 core", plus: "All 8", pro: "All 8"),
        .init(icon: "figure.run", title: "Routine Run Mode", free: nil, plus: "check", pro: "check"),
        .init(icon: "brain.head.profile", title: "Priority AI", free: nil, plus: nil, pro: "check"),
        .init(icon: "doc.text.fill", title: "PDF Export", free: nil, plus: nil, pro: "check"),
    ]

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: DS.Spacing.xl) {
                    headerSection
                    tierToggle
                    featureTable
                    pricingSection
                    ctaButton
                    restoreButton
                    legalSection
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button {
                        dismiss()
                    } label: {
                        Image(systemName: "xmark")
                            .font(.system(size: 14, weight: .medium))
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                }
            }
            .task {
                // M-PAY.6: Track paywall impression
                Analytics.capture("paywall_shown", properties: [
                    "trigger_reason": triggerReason,
                    "user_tier": SubscriptionService.shared.tier.rawValue
                ])
                await loadConfig()
                await subscriptionService.fetchOfferings()
            }
            .alert("Restore Purchases", isPresented: $showRestoreAlert) {
                Button("OK") {}
            } message: {
                Text(restoreMessage)
            }
            .onChange(of: purchaseSuccess) { _, success in
                if success {
                    dismiss()
                }
            }
        }
    }

    // MARK: - Header

    private var headerSection: some View {
        VStack(spacing: DS.Spacing.sm) {
            Image(systemName: "sparkles")
                .font(.system(size: 40))
                .foregroundColor(Color(hex: "#F59E0B"))
                .padding(.top, DS.Spacing.lg)

            Text(config?.headline ?? "Unlock Zia")
                .font(DS.Typography.title.font)
                .foregroundColor(DS.Colors.textPrimary)
                .multilineTextAlignment(.center)

            Text(config?.subheadline ?? "All 8 agents, unlimited plans, and more")
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
                .multilineTextAlignment(.center)
        }
    }

    // MARK: - Tier Toggle (Plus / Pro)

    private var tierToggle: some View {
        HStack(spacing: 0) {
            tierTab("Plus", tier: .plus)
            tierTab("Pro", tier: .pro)
        }
        .background(DS.Colors.surfaceElevated)
        .cornerRadius(DS.Radius.sm)
        .padding(.horizontal, DS.Spacing.xl)
    }

    private func tierTab(_ label: String, tier: SubscriptionTier) -> some View {
        Button {
            withAnimation(.easeInOut(duration: 0.2)) {
                selectedTier = tier
            }
        } label: {
            Text(label)
                .font(DS.Typography.labelLarge)
                .foregroundColor(selectedTier == tier ? .white : DS.Colors.textSecondary)
                .frame(maxWidth: .infinity)
                .padding(.vertical, DS.Spacing.sm)
                .background(selectedTier == tier ? DS.Colors.primaryButton : Color.clear)
                .cornerRadius(DS.Radius.sm)
        }
        .buttonStyle(.plain)
    }

    // MARK: - Feature Comparison Table

    private var featureTable: some View {
        let features = config?.features ?? Self.fallbackFeatures
        let tierKey = selectedTier == .pro ? "pro" : "plus"

        return VStack(spacing: 0) {
            ForEach(Array(features.enumerated()), id: \.offset) { _, feature in
                HStack {
                    Image(systemName: feature.icon)
                        .font(.system(size: 14))
                        .foregroundColor(DS.Colors.textSecondary)
                        .frame(width: 24)

                    Text(feature.title)
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textPrimary)

                    Spacer()

                    let value = tierKey == "pro" ? feature.pro : feature.plus
                    featureBadge(value)
                }
                .padding(.vertical, DS.Spacing.sm)

                if features.last?.title != feature.title {
                    Divider()
                        .background(DS.Colors.divider)
                }
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }

    @ViewBuilder
    private func featureBadge(_ value: String?) -> some View {
        if let value = value {
            if value == "check" {
                Image(systemName: "checkmark.circle.fill")
                    .font(.system(size: 16))
                    .foregroundColor(DS.Colors.success)
            } else {
                Text(value)
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(DS.Colors.textPrimary)
            }
        } else {
            Image(systemName: "minus")
                .font(.system(size: 12))
                .foregroundColor(DS.Colors.textTertiary)
        }
    }

    // MARK: - Pricing Toggle (Monthly / Annual)

    private var pricingSection: some View {
        VStack(spacing: DS.Spacing.md) {
            // Annual / Monthly toggle
            HStack(spacing: DS.Spacing.md) {
                pricingOption(annual: true)
                pricingOption(annual: false)
            }
        }
    }

    private func pricingOption(annual: Bool) -> some View {
        let tierKey = selectedTier == .pro ? "pro" : "plus"
        let pricing = config?.tiers[tierKey]
        let price = annual ? (pricing?.annualPrice ?? (selectedTier == .pro ? "$79.99" : "$39.99"))
                           : (pricing?.monthlyPrice ?? (selectedTier == .pro ? "$9.99" : "$4.99"))
        let period = annual ? "/year" : "/month"

        return Button {
            isAnnual = annual
        } label: {
            VStack(spacing: DS.Spacing.xs) {
                if annual {
                    let savings = pricing?.annualSavings ?? "33%"
                    Text("Save \(savings)")
                        .font(DS.Typography.labelSmall)
                        .foregroundColor(.white)
                        .padding(.horizontal, DS.Spacing.sm)
                        .padding(.vertical, 2)
                        .background(DS.Colors.success)
                        .cornerRadius(DS.Radius.pill)
                }

                Text(price)
                    .font(DS.Typography.subtitle.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text(period)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }
            .frame(maxWidth: .infinity)
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .overlay(
                RoundedRectangle(cornerRadius: DS.Radius.md)
                    .stroke(isAnnual == annual ? DS.Colors.primary : DS.Colors.border, lineWidth: isAnnual == annual ? 2 : 1)
            )
        }
        .buttonStyle(.plain)
    }

    // MARK: - CTA Button

    private var ctaButton: some View {
        Button {
            Task {
                await handlePurchase()
            }
        } label: {
            HStack {
                if subscriptionService.isLoading {
                    ProgressView()
                        .tint(.white)
                } else {
                    Text(config?.ctaText ?? "Continue")
                        .font(DS.Typography.labelLarge)
                }
            }
            .foregroundColor(.white)
            .frame(maxWidth: .infinity)
            .padding(.vertical, DS.Spacing.md)
            .background(DS.Colors.primaryButton)
            .cornerRadius(DS.Radius.md)
        }
        .disabled(subscriptionService.isLoading)

        // Show error if any
        .overlay(alignment: .bottom) {
            if let error = subscriptionService.purchaseError ?? purchaseErrorText {
                Text(error)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.danger)
                    .padding(.top, DS.Spacing.xs)
                    .offset(y: 24)
            }
        }
    }

    // MARK: - Restore

    private var restoreButton: some View {
        Button {
            Task {
                let restored = await subscriptionService.restore()
                if restored {
                    restoreMessage = "Your purchases have been restored!"
                    Analytics.capture("purchases_restored", properties: [
                        "tier": subscriptionService.tier.rawValue
                    ])
                    purchaseSuccess = true
                } else {
                    restoreMessage = "No previous purchases found."
                }
                showRestoreAlert = true
            }
        } label: {
            Text(config?.restoreText ?? "Restore Purchases")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textSecondary)
        }
    }

    // MARK: - Legal

    private var legalSection: some View {
        VStack(spacing: DS.Spacing.xs) {
            Text(config?.appleDisclosure ?? "")
                .font(.system(size: 10))
                .foregroundColor(DS.Colors.textTertiary)
                .multilineTextAlignment(.center)

            HStack(spacing: DS.Spacing.md) {
                if let termsURL = URL(string: config?.termsUrl ?? "") {
                    Link("Terms of Use", destination: termsURL)
                        .font(.system(size: 10))
                        .foregroundColor(DS.Colors.textTertiary)
                }
                if let privacyURL = URL(string: config?.privacyUrl ?? "") {
                    Link("Privacy Policy", destination: privacyURL)
                        .font(.system(size: 10))
                        .foregroundColor(DS.Colors.textTertiary)
                }
            }
        }
        .padding(.bottom, DS.Spacing.lg)
    }

    // MARK: - Actions

    private func handlePurchase() async {
        let packages = subscriptionService.availablePackages()
        let targetTier = selectedTier

        // Find matching package
        let match = packages.first { pkg in
            pkg.tier == targetTier && pkg.isAnnual == isAnnual
        }

        guard let package = match else {
            #if DEBUG
            // In debug builds without RevenueCat, use debug tier override
            subscriptionService.setDebugTier(targetTier)
            Analytics.capture("subscription_started", properties: [
                "product_id": "debug_\(targetTier.rawValue)_\(isAnnual ? "annual" : "monthly")",
                "tier": targetTier.rawValue,
                "billing_period": isAnnual ? "annual" : "monthly",
                "trigger_reason": triggerReason
            ])
            purchaseSuccess = true
            #else
            purchaseErrorText = "Unable to load products. Please try again later."
            #endif
            return
        }

        let success = await subscriptionService.purchase(package: package)
        if success {
            // M-PAY.6: Track conversion
            Analytics.capture("subscription_started", properties: [
                "product_id": package.productIdentifier,
                "tier": package.tier.rawValue,
                "billing_period": package.isAnnual ? "annual" : "monthly",
                "trigger_reason": triggerReason
            ])
            purchaseSuccess = true
        }
    }

    private func loadConfig() async {
        defer { isLoadingConfig = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/subscription/config")
        var request = URLRequest(url: url)
        request.httpMethod = "GET"

        do {
            let (data, _) = try await URLSession.shared.data(for: request)
            config = try JSONDecoder().decode(PaywallConfig.self, from: data)
        } catch {
            // Use fallback — config is nil, fallback features are used
            print("[PaywallView] Failed to load config: \(error.localizedDescription)")
        }
    }
}
