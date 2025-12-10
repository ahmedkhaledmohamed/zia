import SwiftUI

/// Full-screen view showing the complete daily briefing
struct BriefingDetailView: View {
    let briefing: DailyBriefingResponse
    @Environment(\.dismiss) private var dismiss
    @EnvironmentObject var deepLinkManager: DeepLinkManager

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header with icon
                    headerSection

                    // Full briefing text
                    Text(briefing.text)
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textPrimary)
                        .lineSpacing(4)

                    // Quick actions section
                    quickActionsSection

                    Spacer(minLength: DS.Spacing.xl)
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationTitle(navigationTitle)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("Done") {
                        dismiss()
                    }
                    .foregroundColor(DS.Colors.primary)
                }
            }
        }
    }

    /// Navigation title based on briefing type
    private var navigationTitle: String {
        switch briefing.briefingType {
        case "morning":
            return "Morning Briefing"
        case "afternoon":
            return "Afternoon Update"
        case "evening":
            return "Evening Briefing"
        default:
            return "Daily Briefing"
        }
    }

    // MARK: - Header Section

    private var headerSection: some View {
        HStack(spacing: DS.Spacing.md) {
            // Icon based on briefing type
            ZStack {
                Circle()
                    .fill(DS.Colors.primary.opacity(0.15))
                    .frame(width: 56, height: 56)

                Image(systemName: headerIcon)
                    .font(.system(size: 24))
                    .foregroundColor(DS.Colors.primary)
            }

            VStack(alignment: .leading, spacing: 4) {
                Text(headerGreeting)
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text(formattedDate)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }

            Spacer()
        }
        .padding(.bottom, DS.Spacing.sm)
    }

    /// Icon for header based on briefing type
    private var headerIcon: String {
        switch briefing.briefingType {
        case "morning":
            return "sun.max.fill"
        case "afternoon":
            return "sun.haze.fill"
        case "evening":
            return "moon.stars.fill"
        default:
            return "calendar"
        }
    }

    /// Greeting for header based on briefing type
    private var headerGreeting: String {
        switch briefing.briefingType {
        case "morning":
            return "Good Morning"
        case "afternoon":
            return "Good Afternoon"
        case "evening":
            return "Good Evening"
        default:
            return briefing.notification.title
        }
    }

    private var formattedDate: String {
        let formatter = DateFormatter()
        formatter.dateFormat = "EEEE, MMMM d"
        return formatter.string(from: Date())
    }

    // MARK: - Quick Actions Section

    private var quickActionsSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Quick Actions")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)
                .padding(.top, DS.Spacing.md)

            VStack(spacing: DS.Spacing.xs) {
                // Meal plan action
                actionButton(
                    icon: "fork.knife",
                    iconColor: DS.Colors.featureMeals,
                    title: briefing.hasMealPlan ? "View Dinner Plan" : "Plan Tonight's Dinner",
                    hasContent: briefing.hasMealPlan
                ) {
                    navigateTo(.mealPlanner)
                }

                // Routine action
                actionButton(
                    icon: "moon.fill",
                    iconColor: DS.Colors.featureRoutines,
                    title: briefing.hasRoutine ? "Start Bedtime Routine" : "Create Bedtime Routine",
                    hasContent: briefing.hasRoutine
                ) {
                    navigateTo(.bedtimeRoutine)
                }

                // Chores action
                actionButton(
                    icon: "checklist",
                    iconColor: DS.Colors.featureChores,
                    title: briefing.hasChores ? "View Today's Chores" : "Plan Household Chores",
                    hasContent: briefing.hasChores
                ) {
                    navigateTo(.chores)
                }
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
        }
    }

    private func actionButton(
        icon: String,
        iconColor: Color,
        title: String,
        hasContent: Bool,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.sm) {
                // Icon
                ZStack {
                    Circle()
                        .fill(iconColor.opacity(0.15))
                        .frame(width: 36, height: 36)

                    Image(systemName: icon)
                        .font(.system(size: 16))
                        .foregroundColor(iconColor)
                }

                // Title
                Text(title)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Spacer()

                // Status indicator or chevron
                if hasContent {
                    Image(systemName: "checkmark.circle.fill")
                        .font(.system(size: 16))
                        .foregroundColor(DS.Colors.success)
                }

                Image(systemName: "chevron.right")
                    .font(.system(size: 12, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(.vertical, DS.Spacing.xs)
        }
        .buttonStyle(.plain)
    }

    /// Navigate to a destination by setting deep link and dismissing
    private func navigateTo(_ destination: DeepLinkDestination) {
        deepLinkManager.pendingDestination = destination
        dismiss()
    }
}

#Preview {
    BriefingDetailView(
        briefing: DailyBriefingResponse(
            text: "Good morning! Here's what's planned for today:\n\n🍽️ **Dinner**: Chicken stir-fry with vegetables - remember Emma doesn't like bell peppers, so we'll use snap peas instead.\n\n🌙 **Bedtime**: Start wind-down at 7:30pm. Bath time, then story time with the new dinosaur book.\n\n✅ **Chores**: It's Max's turn to set the table and Emma's turn to feed the dog.",
            briefingType: "morning",
            hasMealPlan: true,
            hasRoutine: true,
            hasChores: true,
            notification: DailyBriefingResponse.NotificationContent(
                title: "Good Morning!",
                body: "Chicken stir-fry for dinner, bedtime at 8pm"
            )
        )
    )
    .environmentObject(DeepLinkManager.shared)
}
