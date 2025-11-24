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
