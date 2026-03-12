import SwiftUI

/// Profile and settings view (consolidated from old ProfileView + AboutView)
struct ProfileView: View {
    @StateObject private var session = AppSession.shared
    @StateObject private var onboardingState = OnboardingStateManager.shared
    @StateObject private var accountClient = AccountClient()
    @State private var showSignOutAlert = false
    @State private var showOnboarding = false
    @State private var aiOn = FeatureFlags.aiAssistEnabled
    @State private var apiHost: String = AppConfig.baseURL.absoluteString
    @State private var showSaved = false

    // Account deletion state
    @State private var showDeleteConfirmation = false
    @State private var showDeleteFinalConfirmation = false
    @State private var isDeleting = false
    @State private var deleteError: String?
    @State private var showPaywall = false  // M-PAY.5: Upgrade from profile

    #if DEBUG
    @State private var debugTier: String = "real"
    #endif

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // User Info Section
                    DSCard(title: "Account", subtitle: "Signed in with Apple") {
                        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                            if let userId = session.userId {
                                HStack {
                                    Image(systemName: "person.circle.fill")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 20))
                                    Text("User ID: \(userId)")
                                        .font(DS.Typography.bodyMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Spacer()
                                }
                            }
                        }
                    }

                    // Onboarding Status Section (Step 40)
                    if onboardingState.hasCompletedOnboarding {
                        DSCard(title: "Setup Status") {
                            HStack {
                                Image(systemName: "checkmark.circle.fill")
                                    .foregroundColor(DS.Colors.success)
                                    .font(.system(size: 20))
                                Text("Setup complete")
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                Spacer()
                                Button("Update") {
                                    showOnboarding = true
                                }
                                .font(DS.Typography.labelMedium)
                                .foregroundColor(DS.Colors.primary)
                            }
                        }
                    } else {
                        DSCard(title: "Setup Status") {
                            Button {
                                showOnboarding = true
                            } label: {
                                HStack {
                                    Image(systemName: "exclamationmark.circle.fill")
                                        .foregroundColor(DS.Colors.accent)
                                        .font(.system(size: 20))
                                    VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                        Text("Finish setup")
                                            .font(DS.Typography.bodyMedium)
                                            .foregroundColor(DS.Colors.textPrimary)
                                        Text("Add your kids and preferences for personalized plans")
                                            .font(DS.Typography.bodySmall)
                                            .foregroundColor(DS.Colors.textSecondary)
                                    }
                                    Spacer()
                                    Image(systemName: "chevron.right")
                                        .foregroundColor(DS.Colors.textTertiary)
                                }
                            }
                        }
                    }

                    // Subscription Status (M-PAY.5)
                    subscriptionCard

                    // Settings Section (merged from AboutView)
                    DSCard(title: "Settings", subtitle: "Customize your experience") {
                        VStack(alignment: .leading, spacing: 0) {
                            #if DEBUG
                            // AI Assist Toggle (DEBUG only)
                            DSSettingsRow(
                                icon: "sparkles",
                                title: "AI Assist",
                                subtitle: "Enable AI-powered meal planning and routines"
                            ) {
                                Toggle("", isOn: Binding(
                                    get: { aiOn },
                                    set: { aiOn = $0; FeatureFlags.aiAssistEnabled = $0 }
                                ))
                                .labelsHidden()
                            }

                            Divider()
                                .background(DS.Colors.divider)
                            #endif

                            // Notifications
                            NavigationLink(destination: NotificationSettingsView()) {
                                DSSettingsRow(icon: "bell", title: "Notifications") {
                                    DSSettingsRowChevron()
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Household Profile
                            NavigationLink(destination: HouseholdProfileView()) {
                                DSSettingsRow(icon: "house", title: "Household Profile") {
                                    DSSettingsRowChevron()
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Pantry
                            NavigationLink(destination: PantryView()) {
                                DSSettingsRow(icon: "refrigerator", title: "Pantry & Kitchen") {
                                    DSSettingsRowChevron()
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Usage & Account (Step 39)
                            NavigationLink(destination: UsageView()) {
                                DSSettingsRow(icon: "chart.bar", title: "Usage & Account") {
                                    DSSettingsRowChevron()
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Siri Voice Commands
                            NavigationLink(destination: SiriTipsView()) {
                                DSSettingsRow(icon: "waveform", title: "Siri Voice Commands") {
                                    DSSettingsRowChevron()
                                }
                            }
                        }
                    }

                    // About Section (merged from AboutView)
                    DSCard(title: "About", subtitle: "App information & privacy") {
                        VStack(alignment: .leading, spacing: 0) {
                            // Mission Statement
                            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                                Text("Why not just use a generic assistant?")
                                    .font(DS.Typography.labelMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                                Text("We win on context, continuity, actions, safety, UX, and a data flywheel — not just answers. Applied AI = capability + context + continuity + consequences.")
                                    .font(DS.Typography.bodySmall)
                                    .foregroundColor(DS.Colors.textSecondary)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                            .padding(.vertical, DS.Spacing.sm)

                            Divider()
                                .background(DS.Colors.divider)

                            // Privacy
                            DSSettingsRow(
                                icon: "lock.shield",
                                title: "Privacy",
                                subtitle: "Local-first where possible. You control if AI is used."
                            ) {
                                EmptyView()
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Version
                            DSSettingsRow(icon: "info.circle", title: "Version \(Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "1.0")") {
                                EmptyView()
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Privacy Policy
                            DSSettingsRow(icon: "doc.text", title: "Privacy Policy") {
                                DSSettingsRowChevron()
                            }

                            #if DEBUG
                            Divider()
                                .background(DS.Colors.divider)

                            // Debug: Print Token to Console (DEBUG only)
                            Button(action: {
                                AppSession.shared.printAuthToken()
                            }) {
                                DSSettingsRow(icon: "key", title: "Print Auth Token to Console") {
                                    Image(systemName: "arrow.right.circle")
                                        .font(.system(size: 14))
                                        .foregroundColor(DS.Colors.textTertiary)
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Debug: Refresh Token (DEBUG only)
                            Button(action: {
                                Task {
                                    await TokenRefreshService.shared.refreshToken()
                                }
                            }) {
                                DSSettingsRow(icon: "arrow.clockwise", title: "Refresh Token Now") {
                                    Image(systemName: "arrow.right.circle")
                                        .font(.system(size: 14))
                                        .foregroundColor(DS.Colors.textTertiary)
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Debug: Reset Review Prompt (DEBUG only)
                            Button(action: {
                                ReviewManager.shared.resetForTesting()
                            }) {
                                DSSettingsRow(icon: "star.slash", title: "Reset Review Prompt") {
                                    Image(systemName: "arrow.right.circle")
                                        .font(.system(size: 14))
                                        .foregroundColor(DS.Colors.textTertiary)
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Debug: Force Review Prompt (DEBUG only)
                            Button(action: {
                                // Simulate 3 meal plans saved to trigger review
                                for _ in 0..<3 {
                                    ReviewManager.shared.recordMealPlanSaved()
                                }
                            }) {
                                DSSettingsRow(icon: "star.fill", title: "Force Review Prompt") {
                                    Image(systemName: "arrow.right.circle")
                                        .font(.system(size: 14))
                                        .foregroundColor(DS.Colors.textTertiary)
                                }
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // API Host (DEBUG only)
                            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                                Text("Debug API Host")
                                    .font(DS.Typography.labelMedium)
                                    .foregroundColor(DS.Colors.textSecondary)

                                TextField("https://api.example.com", text: $apiHost)
                                    .textInputAutocapitalization(.never)
                                    .autocorrectionDisabled(true)
                                    .keyboardType(.URL)
                                    .textFieldStyle(.roundedBorder)
                                    .font(DS.Typography.bodySmall)

                                HStack(spacing: DS.Spacing.sm) {
                                    Button("Save") {
                                        AppConfig.setAPIHostOverride(apiHost)
                                        showSaved = true
                                    }
                                    .buttonStyle(.bordered)
                                    .controlSize(.small)

                                    Button("Reset") {
                                        AppConfig.resetAPIHost()
                                        apiHost = AppConfig.baseURL.absoluteString
                                    }
                                    .buttonStyle(.bordered)
                                    .controlSize(.small)
                                }

                                if showSaved {
                                    Text("Saved. Restart app to ensure new host is used.")
                                        .font(DS.Typography.labelSmall)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }

                                Text("Current: \(AppConfig.baseURL.absoluteString)")
                                    .font(DS.Typography.labelSmall)
                                    .foregroundColor(DS.Colors.textTertiary)
                                    .lineLimit(nil)
                            }
                            .padding(.vertical, DS.Spacing.xs)

                            Divider()
                                .background(DS.Colors.divider)

                            // Debug: Tier Override (DEBUG only)
                            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                                Text("Debug Tier Override")
                                    .font(DS.Typography.labelMedium)
                                    .foregroundColor(DS.Colors.textSecondary)

                                Text("Override subscription tier for testing gates, paywalls, and quota behavior.")
                                    .font(DS.Typography.labelSmall)
                                    .foregroundColor(DS.Colors.textTertiary)

                                Picker("Tier", selection: $debugTier) {
                                    Text("Use Real Tier").tag("real")
                                    Text("Free").tag("free")
                                    Text("Plus").tag("plus")
                                    Text("Pro").tag("pro")
                                    Text("Founder").tag("founder")
                                }
                                .pickerStyle(.segmented)
                                .onChange(of: debugTier) { _, newValue in
                                    if newValue == "real" {
                                        SubscriptionService.shared.setDebugTier(nil)
                                    } else if let tier = SubscriptionTier(rawValue: newValue) {
                                        SubscriptionService.shared.setDebugTier(tier)
                                    }
                                }

                                Text("Current tier: \(SubscriptionService.shared.tier.displayName)")
                                    .font(DS.Typography.labelSmall)
                                    .foregroundColor(DS.Colors.success)
                            }
                            .padding(.vertical, DS.Spacing.xs)
                            #endif
                        }
                    }

                    // Sign Out Button
                    DSButton(
                        "Sign Out",
                        icon: "rectangle.portrait.and.arrow.right",
                        style: .secondary
                    ) {
                        showSignOutAlert = true
                    }
                    .padding(.top, DS.Spacing.md)

                    // MARK: - Danger Zone (Account Deletion)
                    DSCard(title: "Danger Zone") {
                        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                            Text("Permanently delete your account and all data. This action cannot be undone.")
                                .font(DS.Typography.bodySmall)
                                .foregroundColor(DS.Colors.textSecondary)

                            Button {
                                showDeleteConfirmation = true
                            } label: {
                                HStack {
                                    Image(systemName: "trash")
                                        .foregroundColor(.red)
                                    Text("Delete Account")
                                        .foregroundColor(.red)
                                    Spacer()
                                    if isDeleting {
                                        ProgressView()
                                    }
                                }
                                .padding(.vertical, DS.Spacing.xs)
                            }
                            .disabled(isDeleting)

                            if let error = deleteError {
                                Text(error)
                                    .font(DS.Typography.labelSmall)
                                    .foregroundColor(.red)
                            }
                        }
                    }
                    .padding(.top, DS.Spacing.md)
                }
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)
            .navigationTitle("Profile")
            .navigationBarTitleDisplayMode(.inline)
            .alert("Sign Out", isPresented: $showSignOutAlert) {
                Button("Cancel", role: .cancel) {}
                Button("Sign Out", role: .destructive) {
                    session.signOut()
                }
            } message: {
                Text("Are you sure you want to sign out?")
            }
            .onAppear {
                Analytics.capture("screen_viewed", properties: ["screen": "profile"])
            }
            .fullScreenCover(isPresented: $showOnboarding) {
                OnboardingFlowView(isPresented: $showOnboarding) { _ in
                    onboardingState.markOnboardingComplete()
                }
            }
            // First confirmation alert
            .alert("Delete Account?", isPresented: $showDeleteConfirmation) {
                Button("Cancel", role: .cancel) {}
                Button("Continue", role: .destructive) {
                    showDeleteFinalConfirmation = true
                }
            } message: {
                Text("This will permanently delete your account and all your data including saved meal plans, routines, and preferences. This cannot be undone.")
            }
            // Final confirmation alert
            .alert("Are you absolutely sure?", isPresented: $showDeleteFinalConfirmation) {
                Button("Cancel", role: .cancel) {}
                Button("Delete Everything", role: .destructive) {
                    performAccountDeletion()
                }
            } message: {
                Text("Your account and all data will be permanently deleted. You will be signed out immediately.")
            }
        }
    }

    // MARK: - Subscription Card (M-PAY.5)

    private var subscriptionCard: some View {
        let tier = SubscriptionService.shared.tier

        return DSCard(title: "Subscription") {
            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                HStack {
                    Image(systemName: tierIcon(for: tier))
                        .foregroundColor(tierColor(for: tier))
                        .font(.system(size: 20))
                    VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                        Text(tier.displayName)
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(DS.Colors.textPrimary)
                        Text(tierDescription(for: tier))
                            .font(DS.Typography.bodySmall)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    Spacer()

                    if tier == .free {
                        Button("Upgrade") {
                            showPaywall = true
                        }
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(.white)
                        .padding(.horizontal, DS.Spacing.md)
                        .padding(.vertical, DS.Spacing.xs)
                        .background(DS.Colors.primary)
                        .cornerRadius(DS.Radius.pill)
                    }
                }

                if tier != .free {
                    Divider()
                        .background(DS.Colors.divider)

                    Button {
                        openManageSubscription()
                    } label: {
                        HStack {
                            Image(systemName: "gear")
                                .foregroundColor(DS.Colors.primary)
                            Text("Manage Subscription")
                                .font(DS.Typography.labelMedium)
                                .foregroundColor(DS.Colors.primary)
                            Spacer()
                            Image(systemName: "arrow.up.right")
                                .font(.system(size: 12))
                                .foregroundColor(DS.Colors.textTertiary)
                        }
                    }

                    Button {
                        Task {
                            _ = await SubscriptionService.shared.restore()
                        }
                    } label: {
                        HStack {
                            Image(systemName: "arrow.clockwise")
                                .foregroundColor(DS.Colors.textSecondary)
                            Text("Restore Purchases")
                                .font(DS.Typography.labelMedium)
                                .foregroundColor(DS.Colors.textSecondary)
                            Spacer()
                        }
                    }
                }
            }
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "manual_upgrade")
        }
    }

    private func openManageSubscription() {
        // Opens Apple's subscription management page
        if let url = URL(string: "https://apps.apple.com/account/subscriptions") {
            UIApplication.shared.open(url)
        }
    }

    private func tierIcon(for tier: SubscriptionTier) -> String {
        switch tier {
        case .free: return "person.fill"
        case .plus: return "plus.circle.fill"
        case .pro: return "crown.fill"
        case .founder: return "star.fill"
        }
    }

    private func tierColor(for tier: SubscriptionTier) -> Color {
        switch tier {
        case .free: return Color(hex: "#3498DB")
        case .plus: return Color(hex: "#2563EB")
        case .pro: return Color(hex: "#9B59B6")
        case .founder: return Color(hex: "#FFD700")
        }
    }

    private func tierDescription(for tier: SubscriptionTier) -> String {
        switch tier {
        case .free: return "5 plans, 10 messages per week"
        case .plus: return "All 8 agents, 25 plans per week"
        case .pro: return "Unlimited plans, priority AI"
        case .founder: return "Everything in Pro, forever"
        }
    }

    // MARK: - Account Deletion

    private func performAccountDeletion() {
        isDeleting = true
        deleteError = nil

        Task {
            do {
                try await accountClient.deleteAccount()
                // Account deleted - signOut is called by AccountClient
            } catch {
                deleteError = error.localizedDescription
                isDeleting = false
            }
        }
    }
}

#Preview {
    ProfileView()
}
