import SwiftUI

/// Hub view showing all 3 core plan categories (Meals, Routines, Chores)
/// Navigated to from the compact "Your Plans" row on the home screen
struct PlansHubView: View {
    @StateObject private var dashboardClient = DashboardClient()
    @State private var summary: TodaySummary?
    @State private var isLoading = true
    @State private var loadError: String?
    @State private var createMealPlan = false

    // Navigation state
    @State private var navigateToMeals = false
    @State private var navigateToBedtime = false
    @State private var navigateToChores = false

    var body: some View {
        ScrollView {
            VStack(spacing: 0) {
                if isLoading {
                    ProgressView()
                        .padding(DS.Spacing.xxl)
                } else if let loadError {
                    VStack(alignment: .leading, spacing: DS.Spacing.md) {
                        DSErrorBannerView(message: loadError)
                        DSButton("Retry loading plans", icon: "arrow.clockwise", style: .primary) {
                            loadPlans()
                        }
                    }
                    .padding(DS.Spacing.md)
                } else {
                    // Meals row
                    planRow(
                        icon: "fork.knife",
                        iconColor: DS.Colors.featureMeals,
                        title: summary?.meals.status == .active ? summary!.meals.title : "Meal Planning",
                        subtitle: summary?.meals.status == .active ? summary!.meals.subtitle : "Plan family meals",
                        isActive: summary?.meals.status == .active
                    ) {
                        navigateToMeals = true
                    }

                    if summary?.savedMealPlan != nil {
                        Button("Create a new meal plan") { createMealPlan = true }
                            .padding(DS.Spacing.md)
                    }

                    Divider()
                        .padding(.leading, 60)

                    // Routine row
                    planRow(
                        icon: "moon.fill",
                        iconColor: DS.Colors.featureRoutines,
                        title: summary?.routine.status == .active ? summary!.routine.title : "Bedtime Routine",
                        subtitle: summary?.routine.status == .active ? summary!.routine.subtitle : "Create a wind-down routine",
                        isActive: summary?.routine.status == .active
                    ) {
                        navigateToBedtime = true
                    }

                    Divider()
                        .padding(.leading, 60)

                    // Chores row
                    planRow(
                        icon: "checklist",
                        iconColor: DS.Colors.featureChores,
                        title: summary?.chores.status == .active ? summary!.chores.title : "Household Tasks",
                        subtitle: summary?.chores.status == .active ? summary!.chores.subtitle : "Organize family chores",
                        isActive: summary?.chores.status == .active
                    ) {
                        navigateToChores = true
                    }
                }
            }
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
            .padding(DS.Spacing.lg)
        }
        .background(DS.Colors.background)
        .navigationTitle("Your Plans")
        .navigationBarTitleDisplayMode(.large)
        .onAppear {
            loadPlans()
        }
        .navigationDestination(isPresented: $navigateToMeals) {
            if let artifact = summary?.savedMealPlan {
                ArtifactDetailView(artifact: artifact)
            } else {
                MealPlannerView()
            }
        }
        .navigationDestination(isPresented: $createMealPlan) {
            MealPlannerView()
        }
        .navigationDestination(isPresented: $navigateToBedtime) {
            BedtimeRoutineView()
        }
        .navigationDestination(isPresented: $navigateToChores) {
            ChoresView()
        }
    }

    // MARK: - Plan Row

    private func planRow(
        icon: String,
        iconColor: Color,
        title: String,
        subtitle: String,
        isActive: Bool,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.md) {
                ZStack {
                    Circle()
                        .fill(iconColor.opacity(0.15))
                        .frame(width: 44, height: 44)

                    Image(systemName: icon)
                        .font(.system(size: 20))
                        .foregroundColor(iconColor)
                }

                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                    HStack {
                        Text(title)
                            .font(DS.Typography.labelLarge)
                            .foregroundColor(DS.Colors.textPrimary)

                        if isActive {
                            Text("Ready")
                                .font(DS.Typography.labelSmall)
                                .foregroundColor(DS.Colors.success)
                                .padding(.horizontal, DS.Spacing.xs)
                                .padding(.vertical, 2)
                                .background(DS.Colors.success.opacity(0.1))
                                .cornerRadius(DS.Radius.sm)
                        }
                    }

                    Text(subtitle)
                        .font(DS.Typography.caption.font)
                        .foregroundColor(isActive ? DS.Colors.textSecondary : DS.Colors.textTertiary)
                }

                Spacer()

                Image(systemName: "chevron.right")
                    .font(.system(size: 14, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(DS.Spacing.md)
        }
        .buttonStyle(.plain)
    }

    // MARK: - Data Loading

    private func loadPlans() {
        isLoading = true
        loadError = nil
        Task {
            do {
                let result = try await dashboardClient.fetchTodaySummary()
                summary = result
            } catch {
                loadError = "Could not load saved plans. Retry to see your existing plans."
            }
            isLoading = false
        }
    }
}

#Preview {
    NavigationStack {
        PlansHubView()
    }
}
