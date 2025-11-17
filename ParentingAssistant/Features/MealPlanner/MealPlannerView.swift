import SwiftUI

// MARK: - MealPlannerView

struct MealPlannerView: View {
    @StateObject private var assistClient = AssistClient()
    @State private var showGroceryList = false
    @State private var isGenerating = false
    @State private var statusMessage = ""
    @State private var errorMessage: String?

    // Dynamic meal data from backend
    @State private var meals: [MealPlanDay] = []
    @State private var planText: String = ""
    @State private var groceryList: GroceryList?

    // User inputs for meal generation
    @State private var numberOfDays: String = "3"
    @State private var specialRequests: String = ""

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Meal Planner")
                            .font(DS.Typography.displayMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        if meals.isEmpty && !isGenerating {
                            Text("Generate a meal plan to get started")
                                .font(DS.Typography.bodyLarge)
                                .foregroundColor(DS.Colors.textSecondary)
                        } else if !meals.isEmpty {
                            Text("\(meals.count) meals planned for you")
                                .font(DS.Typography.bodyLarge)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    }
                    .padding(.top, DS.Spacing.md)

                    // Loading indicator
                    if isGenerating {
                        HStack {
                            ProgressView()
                                .padding(.trailing, DS.Spacing.sm)
                            Text(statusMessage.isEmpty ? "Generating meal plan..." : statusMessage)
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(DS.Colors.textSecondary)
                                .italic()
                            Spacer()
                        }
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                    }

                    // Error message
                    if let error = errorMessage {
                        HStack {
                            Image(systemName: "exclamationmark.triangle.fill")
                                .foregroundColor(.red)
                            Text(error)
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(.red)
                            Spacer()
                        }
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                    }

                    // Meal Cards (from backend)
                    ForEach(meals) { meal in
                        DSCard(title: meal.title, subtitle: meal.metadata ?? "") {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(meal.description)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                                    .lineLimit(nil)
                            }
                        }
                    }

                    // Action Buttons
                    VStack(spacing: DS.Spacing.sm) {
                        // Show grocery list button only if we have grocery data
                        if let _ = groceryList {
                            DSButton(
                                "View Grocery List",
                                icon: "cart.fill",
                                style: .primary
                            ) {
                                showGroceryList = true
                            }
                        }

                        DSButton(
                            meals.isEmpty ? "Generate Meal Plan" : "Regenerate Meal Plan",
                            icon: meals.isEmpty ? "sparkles" : "arrow.clockwise",
                            style: meals.isEmpty ? .primary : .secondary
                        ) {
                            regenerateMeals()
                        }
                        .disabled(isGenerating)
                    }
                    .padding(.top, DS.Spacing.sm)
                }
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)
            .navigationTitle("Meal Planner")
            .navigationBarTitleDisplayMode(.inline)
            .sheet(isPresented: $showGroceryList) {
                GroceryListSheet(groceryList: groceryList)
            }
        }
    }

    private func regenerateMeals() {
        guard !isGenerating else { return }

        isGenerating = true
        statusMessage = ""
        errorMessage = nil

        // Build goal from user inputs
        let days = numberOfDays.isEmpty ? "3" : numberOfDays
        var goal = "Plan \(days) kid-friendly dinners"
        if !specialRequests.isEmpty {
            goal += ". \(specialRequests)"
        }

        // Call MealPlanner agent via AssistClient
        assistClient.generateMealPlan(
            goal: goal,
            onProgress: { progress in
                statusMessage = progress
            },
            completion: { result in
                isGenerating = false
                statusMessage = ""

                switch result {
                case .success(let data):
                    // Update UI with meal plan data
                    planText = data.planText
                    meals = data.meals
                    groceryList = data.grocery
                    errorMessage = nil

                case .failure(let error):
                    // Show error message
                    errorMessage = "Could not generate meal plan: \(error.localizedDescription)"
                    meals = []
                    groceryList = nil
                }
            }
        )
    }
}

// MARK: - Grocery List Sheet

struct GroceryListSheet: View {
    @Environment(\.dismiss) private var dismiss
    let groceryList: GroceryList?

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    if let grocery = groceryList {
                        // Display backend-provided grocery list organized by aisle
                        ForEach(grocery.aisles.keys.sorted(), id: \.self) { aisle in
                            if let items = grocery.aisles[aisle], !items.isEmpty {
                                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                    Text(aisle.capitalized)
                                        .font(DS.Typography.titleSmall)
                                        .foregroundColor(DS.Colors.textPrimary)

                                    ForEach(items, id: \.self) { item in
                                        HStack {
                                            Image(systemName: "circle")
                                                .foregroundColor(DS.Colors.textTertiary)
                                                .font(.system(size: 12))
                                            Text(item)
                                                .font(DS.Typography.bodyMedium)
                                                .foregroundColor(DS.Colors.textPrimary)
                                            Spacer()
                                        }
                                        .padding(.vertical, DS.Spacing.xxs)
                                    }
                                }
                                .padding(DS.Spacing.md)
                                .background(DS.Colors.surface)
                                .cornerRadius(DS.Radius.md)
                            }
                        }
                    } else {
                        // Empty state
                        VStack(spacing: DS.Spacing.md) {
                            Image(systemName: "cart")
                                .font(.system(size: 48))
                                .foregroundColor(DS.Colors.textTertiary)
                            Text("No grocery list available")
                                .font(DS.Typography.bodyLarge)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                        .padding(DS.Spacing.xl)
                    }
                }
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)
            .navigationTitle("Grocery List")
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
}

#Preview {
    MealPlannerView()
}

#Preview("Grocery Sheet - With Data") {
    GroceryListSheet(groceryList: GroceryList(aisles: [
        "produce": ["Lettuce", "Tomatoes", "Onions"],
        "meat": ["Chicken breast"],
        "dairy": ["Shredded cheese"],
        "pantry": ["Pasta", "Marinara sauce"]
    ]))
}

#Preview("Grocery Sheet - Empty") {
    GroceryListSheet(groceryList: nil)
}
