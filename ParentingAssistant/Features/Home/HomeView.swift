import SwiftUI

struct HomeView: View {
    @State private var navigateToMeals = false
    @State private var navigateToBedtime = false
    @State private var navigateToChores = false
    @State private var navigateToSaved = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                    // Header
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        Text("Parenting Assistant")
                            .font(DS.Typography.title.font)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("What do you want help with today?")
                            .font(DS.Typography.body.font)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .padding(.top, DS.Spacing.lg)

                    // Quick Actions - matches Figma exactly
                    VStack(spacing: DS.Spacing.md) {
                        DSButton("Meal Planning", icon: "fork.knife", style: .secondary) {
                            navigateToMeals = true
                        }

                        DSButton("Bedtime Routine", icon: "moon.fill", style: .secondary) {
                            navigateToBedtime = true
                        }

                        DSButton("Household Tasks", icon: "checklist", style: .secondary) {
                            navigateToChores = true
                        }
                    }

                    // Summary Card - matches Figma text
                    DSCard(title: "This week") {
                        Text("You have 3 saved meal plans and 2 bedtime routines.")
                            .font(DS.Typography.body.font)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .onTapGesture {
                        navigateToSaved = true
                    }
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationDestination(isPresented: $navigateToMeals) {
                MealPlannerView()
            }
            .navigationDestination(isPresented: $navigateToBedtime) {
                BedtimeRoutineView()
            }
            .navigationDestination(isPresented: $navigateToChores) {
                ChoresView()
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
