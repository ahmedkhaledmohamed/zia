import SwiftUI

// MARK: - MealPlannerView

struct MealPlannerView: View {
    @StateObject private var assistClient = AssistClient()
    @StateObject private var artifactsClient = ArtifactsClient()
    @State private var showGroceryList = false
    @State private var showSavedArtifacts = false
    @State private var isGenerating = false
    @State private var isSaving = false
    @State private var statusMessage = ""
    @State private var errorMessage: String?
    @State private var saveSuccessMessage: String?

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

                    // Success message
                    if let success = saveSuccessMessage {
                        HStack {
                            Image(systemName: "checkmark.circle.fill")
                                .foregroundColor(.green)
                            Text(success)
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(.green)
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
                        // Show save button if we have a meal plan
                        if !planText.isEmpty && !isSaving {
                            DSButton(
                                "Save Meal Plan",
                                icon: "square.and.arrow.down.fill",
                                style: .primary
                            ) {
                                saveCurrentMealPlan()
                            }
                            .disabled(isGenerating)
                        }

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
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: {
                        showSavedArtifacts = true
                    }) {
                        Image(systemName: "folder.fill")
                            .foregroundColor(DS.Colors.primary)
                    }
                }
            }
            .sheet(isPresented: $showGroceryList) {
                GroceryListSheet(groceryList: groceryList)
            }
            .sheet(isPresented: $showSavedArtifacts) {
                SavedArtifactsView()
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

    private func saveCurrentMealPlan() {
        guard !planText.isEmpty else { return }

        isSaving = true
        errorMessage = nil
        saveSuccessMessage = nil

        // Build payload with plan text and structured data
        var payload: [String: AnyCodable] = [:]
        payload["plan_text"] = AnyCodable(planText)

        // Add grocery list if available
        if let grocery = groceryList {
            var groceryDict: [String: AnyCodable] = [:]
            var aislesDict: [String: AnyCodable] = [:]
            for (aisle, items) in grocery.aisles {
                aislesDict[aisle] = AnyCodable(items.map { AnyCodable($0) })
            }
            groceryDict["aisles"] = AnyCodable(aislesDict)
            payload["grocery"] = AnyCodable(groceryDict)
        }

        // Add meals if available
        if !meals.isEmpty {
            let mealsArray = meals.map { meal -> [String: AnyCodable] in
                var mealDict: [String: AnyCodable] = [:]
                mealDict["title"] = AnyCodable(meal.title)
                mealDict["description"] = AnyCodable(meal.description)
                if let meta = meal.metadata {
                    mealDict["metadata"] = AnyCodable(meta)
                }
                return mealDict
            }
            payload["meals"] = AnyCodable(mealsArray.map { AnyCodable($0) })
        }

        // Generate title with date
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        let title = "Meal Plan - \(formatter.string(from: Date()))"

        Task {
            do {
                let savedArtifact = try await artifactsClient.saveArtifact(
                    type: .mealPlan,
                    title: title,
                    payload: payload
                )
                isSaving = false
                saveSuccessMessage = "Meal plan saved successfully!"

                // Clear success message after 3 seconds
                DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                    saveSuccessMessage = nil
                }
            } catch {
                isSaving = false
                errorMessage = "Failed to save meal plan: \(error.localizedDescription)"
            }
        }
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
