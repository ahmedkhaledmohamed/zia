import SwiftUI

// MARK: - Siri Tips View

/// Settings view showing available Siri voice commands
struct SiriTipsView: View {
    var body: some View {
        List {
            Section {
                VStack(alignment: .leading, spacing: DS.Spacing.md) {
                    HStack {
                        Image(systemName: "waveform.circle.fill")
                            .font(.largeTitle)
                            .foregroundColor(DS.Colors.primary)

                        VStack(alignment: .leading, spacing: 4) {
                            Text("Siri Voice Commands")
                                .font(DS.Typography.labelLarge)
                                .foregroundColor(DS.Colors.textPrimary)

                            Text("Use these phrases to get help hands-free")
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    }
                }
                .padding(.vertical, DS.Spacing.sm)
            }

            // Dinner Commands
            Section {
                SiriTipRow(
                    icon: "fork.knife",
                    iconColor: DS.Colors.badgeFresh,
                    phrase: "What's for dinner in Parenting Assistant",
                    description: "Check tonight's meal plan"
                )

                SiriTipRow(
                    icon: "fork.knife.circle",
                    iconColor: DS.Colors.badgeFresh,
                    phrase: "Plan meals with Parenting Assistant",
                    description: "Start meal planning for the week"
                )
            } header: {
                Text("Meal Planning")
            }

            // Briefing Commands
            Section {
                SiriTipRow(
                    icon: "sun.max.fill",
                    iconColor: .orange,
                    phrase: "Get my family briefing",
                    description: "Get your daily update on meals, routines, and chores"
                )
            } header: {
                Text("Daily Briefing")
            }

            // Routine Commands
            Section {
                SiriTipRow(
                    icon: "moon.fill",
                    iconColor: DS.Colors.badgeSleep,
                    phrase: "Start bedtime routine",
                    description: "Begin the bedtime routine with timers"
                )
            } header: {
                Text("Bedtime Routine")
            }

            // Grocery Commands
            Section {
                SiriTipRow(
                    icon: "cart.fill",
                    iconColor: DS.Colors.primary,
                    phrase: "What's on my grocery list",
                    description: "Check remaining items to buy"
                )
            } header: {
                Text("Grocery Shopping")
            }

            // Chores Commands
            Section {
                SiriTipRow(
                    icon: "checklist",
                    iconColor: DS.Colors.accent,
                    phrase: "What's the next chore",
                    description: "Check what chores need to be done"
                )
            } header: {
                Text("Chores")
            }

            // Ask Questions
            Section {
                SiriTipRow(
                    icon: "bubble.left.fill",
                    iconColor: DS.Colors.primary,
                    phrase: "Ask Parenting Assistant...",
                    description: "Ask any parenting question"
                )
            } header: {
                Text("Ask Questions")
            }

            // Tips Section
            Section {
                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                    Label {
                        Text("Say \"Hey Siri\" followed by any phrase above")
                    } icon: {
                        Image(systemName: "lightbulb.fill")
                            .foregroundColor(.yellow)
                    }
                    .font(DS.Typography.body.font)

                    Label {
                        Text("Siri will respond with info or open the app")
                    } icon: {
                        Image(systemName: "iphone")
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .font(DS.Typography.body.font)

                    Label {
                        Text("You can also add shortcuts to Shortcuts app")
                    } icon: {
                        Image(systemName: "square.grid.2x2")
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .font(DS.Typography.body.font)
                }
                .foregroundColor(DS.Colors.textSecondary)
            } header: {
                Text("Tips")
            }
        }
        .navigationTitle("Siri Commands")
        .navigationBarTitleDisplayMode(.inline)
    }
}

// MARK: - Siri Tip Row

struct SiriTipRow: View {
    let icon: String
    let iconColor: Color
    let phrase: String
    let description: String

    var body: some View {
        HStack(spacing: DS.Spacing.md) {
            ZStack {
                Circle()
                    .fill(iconColor.opacity(0.15))
                    .frame(width: 40, height: 40)

                Image(systemName: icon)
                    .font(.system(size: 18))
                    .foregroundColor(iconColor)
            }

            VStack(alignment: .leading, spacing: 4) {
                Text("\"\(phrase)\"")
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(DS.Colors.textPrimary)
                    .italic()

                Text(description)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }

            Spacer()
        }
        .padding(.vertical, 4)
    }
}

// MARK: - Compact Siri Tip Card for Home/Profile

/// A compact card showing Siri tips that can be embedded in other views
struct SiriTipsCard: View {
    @State private var showSiriTips = false

    var body: some View {
        Button(action: { showSiriTips = true }) {
            HStack(spacing: DS.Spacing.md) {
                ZStack {
                    Circle()
                        .fill(DS.Colors.primary.opacity(0.15))
                        .frame(width: 44, height: 44)

                    Image(systemName: "waveform.circle.fill")
                        .font(.system(size: 24))
                        .foregroundColor(DS.Colors.primary)
                }

                VStack(alignment: .leading, spacing: 4) {
                    Text("Siri Voice Commands")
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text("\"Hey Siri, what's for dinner?\"")
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)
                        .italic()
                }

                Spacer()

                Image(systemName: "chevron.right")
                    .font(.caption)
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .overlay(
                RoundedRectangle(cornerRadius: DS.Radius.md)
                    .stroke(DS.Colors.border, lineWidth: 1)
            )
        }
        .buttonStyle(PlainButtonStyle())
        .sheet(isPresented: $showSiriTips) {
            NavigationStack {
                SiriTipsView()
                    .toolbar {
                        ToolbarItem(placement: .navigationBarTrailing) {
                            Button("Done") {
                                showSiriTips = false
                            }
                        }
                    }
            }
        }
    }
}

#Preview("Siri Tips View") {
    NavigationStack {
        SiriTipsView()
    }
}

#Preview("Siri Tips Card") {
    SiriTipsCard()
        .padding()
}
