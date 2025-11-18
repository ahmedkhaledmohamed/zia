import SwiftUI

struct HomeView: View {
    @State private var navigateToMeals = false
    @State private var navigateToBedtime = false
    @State private var navigateToSaved = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Welcome Back!")
                            .font(DS.Typography.displayMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("What would you like to do today?")
                            .font(DS.Typography.bodyLarge)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .padding(.top, DS.Spacing.md)

                    // Quick Actions
                    VStack(spacing: DS.Spacing.sm) {
                        Text("Create New")
                            .font(DS.Typography.titleSmall)
                            .foregroundColor(DS.Colors.textPrimary)

                        DSButton("Plan Meals", icon: "fork.knife", style: .primary) {
                            navigateToMeals = true
                        }

                        DSButton("Create Bedtime Routine", icon: "moon.fill", style: .primary) {
                            navigateToBedtime = true
                        }

                        DSButton("View Saved Plans", icon: "folder.fill", style: .secondary) {
                            navigateToSaved = true
                        }
                    }

                    // Summary Card
                    DSCard(
                        title: "Your Saved Plans",
                        subtitle: "3 meal plans, 2 routines"
                    ) {
                        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                            HStack {
                                Image(systemName: "fork.knife.circle.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 20))
                                Text("This Week's Dinners")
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
                                Image(systemName: "moon.circle.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 20))
                                Text("Bedtime Routine (8:00 PM)")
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
                                Image(systemName: "calendar.circle.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 20))
                                Text("Weekly Chore Chart")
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
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)
            .navigationDestination(isPresented: $navigateToMeals) {
                MealPlannerView()
            }
            .navigationDestination(isPresented: $navigateToBedtime) {
                BedtimeRoutineView()
            }
            .navigationDestination(isPresented: $navigateToSaved) {
                SavedArtifactsView()
            }
        }
    }
}

#Preview {
    HomeView()
}
