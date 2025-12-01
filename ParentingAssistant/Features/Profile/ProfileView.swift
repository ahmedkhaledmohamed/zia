import SwiftUI

/// Profile and settings view (consolidated from old ProfileView + AboutView)
struct ProfileView: View {
    @StateObject private var session = AppSession.shared
    @StateObject private var onboardingState = OnboardingStateManager.shared
    @State private var showSignOutAlert = false
    @State private var showOnboarding = false
    @State private var aiOn = FeatureFlags.aiAssistEnabled
    @State private var apiHost: String = AppConfig.baseURL.absoluteString
    @State private var showSaved = false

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

                    // Settings Section (merged from AboutView)
                    DSCard(title: "Settings", subtitle: "Customize your experience") {
                        VStack(alignment: .leading, spacing: DS.Spacing.md) {
                            // AI Assist Toggle
                            HStack {
                                Image(systemName: "sparkles")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 20))
                                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                    Text("AI Assist")
                                        .font(DS.Typography.bodyMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Text("Enable AI-powered meal planning and routines")
                                        .font(DS.Typography.labelSmall)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }
                                Spacer()
                                Toggle("", isOn: Binding(
                                    get: { aiOn },
                                    set: { aiOn = $0; FeatureFlags.aiAssistEnabled = $0 }
                                ))
                                .labelsHidden()
                            }
                            .padding(.vertical, DS.Spacing.xs)

                            Divider()
                                .background(DS.Colors.divider)

                            // Notifications placeholder
                            HStack {
                                Image(systemName: "bell.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 20))
                                Text("Notifications")
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                Spacer()
                                Image(systemName: "chevron.right")
                                    .foregroundColor(DS.Colors.textTertiary)
                                    .font(.system(size: 14))
                            }
                            .padding(.vertical, DS.Spacing.xs)

                            Divider()
                                .background(DS.Colors.divider)

                            // Household Profile
                            NavigationLink(destination: HouseholdProfileView()) {
                                HStack {
                                    Image(systemName: "house.fill")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 20))
                                    Text("Household Profile")
                                        .font(DS.Typography.bodyMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Spacer()
                                    Image(systemName: "chevron.right")
                                        .foregroundColor(DS.Colors.textTertiary)
                                        .font(.system(size: 14))
                                }
                                .padding(.vertical, DS.Spacing.xs)
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Pantry
                            NavigationLink(destination: PantryView()) {
                                HStack {
                                    Image(systemName: "basket.fill")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 20))
                                    Text("Pantry & Kitchen")
                                        .font(DS.Typography.bodyMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Spacer()
                                    Image(systemName: "chevron.right")
                                        .foregroundColor(DS.Colors.textTertiary)
                                        .font(.system(size: 14))
                                }
                                .padding(.vertical, DS.Spacing.xs)
                            }

                            Divider()
                                .background(DS.Colors.divider)

                            // Usage & Account (Step 39)
                            NavigationLink(destination: UsageView()) {
                                HStack {
                                    Image(systemName: "chart.bar.fill")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 20))
                                    Text("Usage & Account")
                                        .font(DS.Typography.bodyMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Spacer()
                                    Image(systemName: "chevron.right")
                                        .foregroundColor(DS.Colors.textTertiary)
                                        .font(.system(size: 14))
                                }
                                .padding(.vertical, DS.Spacing.xs)
                            }
                        }
                    }

                    // About Section (merged from AboutView)
                    DSCard(title: "About", subtitle: "App information & privacy") {
                        VStack(alignment: .leading, spacing: DS.Spacing.md) {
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
                            .padding(.vertical, DS.Spacing.xs)

                            Divider()
                                .background(DS.Colors.divider)

                            // Privacy
                            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                                HStack {
                                    Image(systemName: "lock.shield.fill")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 20))
                                    Text("Privacy")
                                        .font(DS.Typography.labelMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Spacer()
                                }
                                Text("Local-first where possible. You control if AI is used. Export anytime.")
                                    .font(DS.Typography.bodySmall)
                                    .foregroundColor(DS.Colors.textSecondary)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                            .padding(.vertical, DS.Spacing.xs)

                            Divider()
                                .background(DS.Colors.divider)

                            // Version
                            HStack {
                                Image(systemName: "info.circle.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 20))
                                Text("Version 0.6.0")
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                Spacer()
                            }
                            .padding(.vertical, DS.Spacing.xs)

                            Divider()
                                .background(DS.Colors.divider)

                            // Privacy Policy
                            HStack {
                                Image(systemName: "doc.text.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 20))
                                Text("Privacy Policy")
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                Spacer()
                                Image(systemName: "chevron.right")
                                    .foregroundColor(DS.Colors.textTertiary)
                                    .font(.system(size: 14))
                            }
                            .padding(.vertical, DS.Spacing.xs)

                            #if DEBUG
                            Divider()
                                .background(DS.Colors.divider)

                            // Debug: Print Token to Console (DEBUG only)
                            Button(action: {
                                AppSession.shared.printAuthToken()
                            }) {
                                HStack {
                                    Image(systemName: "key.fill")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 20))
                                    Text("Print Auth Token to Console")
                                        .font(DS.Typography.bodyMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Spacer()
                                    Image(systemName: "arrow.right.circle")
                                        .foregroundColor(DS.Colors.textTertiary)
                                        .font(.system(size: 14))
                                }
                            }
                            .padding(.vertical, DS.Spacing.xs)

                            Divider()
                                .background(DS.Colors.divider)

                            // Debug: Refresh Token (DEBUG only)
                            Button(action: {
                                Task {
                                    await TokenRefreshService.shared.refreshToken()
                                }
                            }) {
                                HStack {
                                    Image(systemName: "arrow.clockwise")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 20))
                                    Text("Refresh Token Now")
                                        .font(DS.Typography.bodyMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                    Spacer()
                                    Image(systemName: "arrow.right.circle")
                                        .foregroundColor(DS.Colors.textTertiary)
                                        .font(.system(size: 14))
                                }
                            }
                            .padding(.vertical, DS.Spacing.xs)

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
            .fullScreenCover(isPresented: $showOnboarding) {
                OnboardingFlowView(isPresented: $showOnboarding) { _ in
                    onboardingState.markOnboardingComplete()
                }
            }
        }
    }
}

#Preview {
    ProfileView()
}
