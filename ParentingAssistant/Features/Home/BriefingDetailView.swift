import SwiftUI

/// Full-screen view showing the complete daily briefing
struct BriefingDetailView: View {
    let briefing: DailyBriefingResponse
    @Environment(\.dismiss) private var dismiss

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

                    // What's included section
                    if briefing.hasMealPlan || briefing.hasRoutine || briefing.hasChores {
                        includedSection
                    }

                    Spacer(minLength: DS.Spacing.xl)
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationTitle(briefing.briefingType == "morning" ? "Morning Briefing" : "Evening Plan")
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

    // MARK: - Header Section

    private var headerSection: some View {
        HStack(spacing: DS.Spacing.md) {
            // Icon
            ZStack {
                Circle()
                    .fill(DS.Colors.primary.opacity(0.15))
                    .frame(width: 56, height: 56)

                Image(systemName: briefing.briefingType == "morning" ? "sun.max.fill" : "moon.stars.fill")
                    .font(.system(size: 24))
                    .foregroundColor(DS.Colors.primary)
            }

            VStack(alignment: .leading, spacing: 4) {
                Text(briefing.notification.title)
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

    private var formattedDate: String {
        let formatter = DateFormatter()
        formatter.dateFormat = "EEEE, MMMM d"
        return formatter.string(from: Date())
    }

    // MARK: - Included Section

    private var includedSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Today's Plans")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)
                .padding(.top, DS.Spacing.md)

            VStack(spacing: DS.Spacing.xs) {
                if briefing.hasMealPlan {
                    includedRow(icon: "fork.knife", iconColor: DS.Colors.featureMeals, text: "Meal plan ready")
                }
                if briefing.hasRoutine {
                    includedRow(icon: "moon.fill", iconColor: DS.Colors.featureRoutines, text: "Bedtime routine set")
                }
                if briefing.hasChores {
                    includedRow(icon: "checklist", iconColor: DS.Colors.featureChores, text: "Chores scheduled")
                }
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
        }
    }

    private func includedRow(icon: String, iconColor: Color, text: String) -> some View {
        HStack(spacing: DS.Spacing.sm) {
            Image(systemName: icon)
                .font(.system(size: 16))
                .foregroundColor(iconColor)
                .frame(width: 24)

            Text(text)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textPrimary)

            Spacer()

            Image(systemName: "checkmark.circle.fill")
                .font(.system(size: 16))
                .foregroundColor(DS.Colors.success)
        }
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
}
