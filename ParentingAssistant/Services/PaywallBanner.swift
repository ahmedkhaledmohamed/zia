import SwiftUI

/// Compact inline banner shown when user's quota is running low.
/// Displays remaining count and an "Upgrade" button that opens the paywall.
struct PaywallBanner: View {
    let text: String
    var onUpgrade: (() -> Void)?

    @State private var showPaywall = false

    var body: some View {
        HStack(spacing: DS.Spacing.sm) {
            Image(systemName: "exclamationmark.circle.fill")
                .font(.system(size: 14))
                .foregroundColor(Color(hex: "#F59E0B"))

            Text(text)
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textPrimary)
                .lineLimit(1)

            Spacer()

            Button {
                if let onUpgrade = onUpgrade {
                    onUpgrade()
                } else {
                    showPaywall = true
                }
            } label: {
                Text("Upgrade")
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(.white)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.vertical, DS.Spacing.xs)
                    .background(DS.Colors.primaryButton)
                    .cornerRadius(DS.Radius.pill)
            }
        }
        .padding(DS.Spacing.md)
        .background(Color(hex: "#F59E0B").opacity(0.1))
        .cornerRadius(DS.Radius.md)
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "quota_low")
        }
    }
}
