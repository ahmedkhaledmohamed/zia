import SwiftUI

/// Profile and settings view
struct ProfileView: View {
    @StateObject private var session = AppSession.shared
    @State private var showSignOutAlert = false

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

                    // Preferences Section
                    DSCard(title: "Preferences", subtitle: "Customize your experience") {
                        VStack(alignment: .leading, spacing: DS.Spacing.md) {
                            // Placeholder for future preferences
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
                    }

                    // About Section
                    DSCard(title: "About", subtitle: "App information") {
                        VStack(alignment: .leading, spacing: DS.Spacing.md) {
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
            .navigationBarTitleDisplayMode(.large)
            .alert("Sign Out", isPresented: $showSignOutAlert) {
                Button("Cancel", role: .cancel) {}
                Button("Sign Out", role: .destructive) {
                    session.signOut()
                }
            } message: {
                Text("Are you sure you want to sign out?")
            }
        }
    }
}

#Preview {
    ProfileView()
}
