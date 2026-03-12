import SwiftUI

/// Overlay shown when user's quota is completely exhausted.
/// Blocks the action and shows an upgrade path with reset date.
struct QuotaExhaustedView: View {
    var message: String = "You've used all your free plans this week."
    var resetsAt: Date?

    @State private var showPaywall = false

    var body: some View {
        VStack(spacing: DS.Spacing.xl) {
            Spacer()

            // Icon
            ZStack {
                Circle()
                    .fill(DS.Colors.danger.opacity(0.1))
                    .frame(width: 80, height: 80)

                Image(systemName: "lock.fill")
                    .font(.system(size: 32))
                    .foregroundColor(DS.Colors.danger)
            }

            // Message
            Text(message)
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)
                .multilineTextAlignment(.center)

            // Reset info
            if let resetsAt = resetsAt {
                HStack(spacing: DS.Spacing.xs) {
                    Image(systemName: "clock")
                        .font(.system(size: 14))
                        .foregroundColor(DS.Colors.textSecondary)

                    Text("Resets \(resetLabel(resetsAt))")
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }
            }

            // Upgrade CTA
            Button {
                showPaywall = true
            } label: {
                HStack {
                    Image(systemName: "sparkles")
                        .font(.system(size: 16))
                    Text("Upgrade for Unlimited")
                        .font(DS.Typography.labelLarge)
                }
                .foregroundColor(.white)
                .frame(maxWidth: .infinity)
                .padding(.vertical, DS.Spacing.md)
                .background(DS.Colors.primaryButton)
                .cornerRadius(DS.Radius.md)
            }
            .padding(.horizontal, DS.Spacing.xl)

            // Or wait
            Text("Or wait for your free quota to reset")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)

            Spacer()
        }
        .padding(DS.Spacing.lg)
        .background(DS.Colors.background)
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "quota_exhausted")
        }
    }

    private func resetLabel(_ date: Date) -> String {
        let formatter = RelativeDateTimeFormatter()
        formatter.unitsStyle = .full
        return formatter.localizedString(for: date, relativeTo: Date())
    }
}
