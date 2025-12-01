import SwiftUI

struct HomeView: View {
    // Bindings for onboarding handoff navigation
    @Binding var navigateToMeals: Bool
    @Binding var navigateToRoutines: Bool

    // Local navigation state
    @State private var navigateToBedtime = false
    @State private var navigateToChores = false
    @State private var navigateToSaved = false
    @State private var navigateToPantry = false

    // Default initializer for standalone use
    init(navigateToMeals: Binding<Bool> = .constant(false),
         navigateToRoutines: Binding<Bool> = .constant(false)) {
        self._navigateToMeals = navigateToMeals
        self._navigateToRoutines = navigateToRoutines
    }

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

                    // Kitchen & Meals Section
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        Text("Kitchen & Meals")
                            .font(DS.Typography.subtitle.font)
                            .foregroundColor(DS.Colors.textPrimary)
                            .padding(.top, DS.Spacing.md)

                        HStack(spacing: DS.Spacing.md) {
                            // Pantry button
                            Button(action: { navigateToPantry = true }) {
                                VStack(spacing: DS.Spacing.xs) {
                                    Image(systemName: "basket.fill")
                                        .font(.system(size: 28))
                                        .foregroundColor(DS.Colors.primary)
                                    Text("Pantry")
                                        .font(DS.Typography.caption.font)
                                        .foregroundColor(DS.Colors.textPrimary)
                                }
                                .frame(maxWidth: .infinity)
                                .padding(DS.Spacing.md)
                                .background(DS.Colors.surface)
                                .cornerRadius(DS.Radius.md)
                            }

                            // Saved Meals button
                            Button(action: { navigateToSaved = true }) {
                                VStack(spacing: DS.Spacing.xs) {
                                    Image(systemName: "bookmark.fill")
                                        .font(.system(size: 28))
                                        .foregroundColor(DS.Colors.primary)
                                    Text("Saved")
                                        .font(DS.Typography.caption.font)
                                        .foregroundColor(DS.Colors.textPrimary)
                                }
                                .frame(maxWidth: .infinity)
                                .padding(DS.Spacing.md)
                                .background(DS.Colors.surface)
                                .cornerRadius(DS.Radius.md)
                            }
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
            .navigationDestination(isPresented: $navigateToPantry) {
                PantryView()
            }
            // Onboarding handoff navigation
            .navigationDestination(isPresented: $navigateToRoutines) {
                BedtimeRoutineView()
            }
        }
    }
}

#Preview {
    HomeView()
}
