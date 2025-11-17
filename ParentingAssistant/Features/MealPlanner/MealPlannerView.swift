import SwiftUI

// MARK: - Mock Meal Model

struct MockMeal: Identifiable {
    let id = UUID()
    let day: String
    let title: String
    let description: String
    let prepTime: String
}

// MARK: - MealPlannerView

struct MealPlannerView: View {
    @State private var showGroceryList = false
    @State private var isGenerating = false

    // Mock data for 3 dinners
    private let mockMeals: [MockMeal] = [
        MockMeal(
            day: "Monday",
            title: "Chicken Tacos",
            description: "Soft shell tacos with grilled chicken, mild salsa, cheese, and lettuce. Kid-friendly and easy to prepare.",
            prepTime: "25 min"
        ),
        MockMeal(
            day: "Wednesday",
            title: "Spaghetti & Meatballs",
            description: "Classic Italian favorite with turkey meatballs and marinara sauce. Serve with garlic bread.",
            prepTime: "30 min"
        ),
        MockMeal(
            day: "Friday",
            title: "Homemade Pizza Night",
            description: "Mini pizzas with cheese and pepperoni. Kids can help top their own pizzas!",
            prepTime: "20 min"
        )
    ]

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("This Week's Dinners")
                            .font(DS.Typography.displayMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("3 kid-friendly meals planned for you")
                            .font(DS.Typography.bodyLarge)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .padding(.top, DS.Spacing.md)

                    // Meal Cards
                    ForEach(mockMeals) { meal in
                        DSCard(title: meal.day, subtitle: meal.title) {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(meal.description)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                                    .lineLimit(3)

                                HStack {
                                    Image(systemName: "clock")
                                        .foregroundColor(DS.Colors.primary)
                                        .font(.system(size: 14))
                                    Text(meal.prepTime)
                                        .font(DS.Typography.labelMedium)
                                        .foregroundColor(DS.Colors.textSecondary)

                                    Spacer()

                                    Text("View Recipe")
                                        .font(DS.Typography.labelMedium)
                                        .foregroundColor(DS.Colors.primary)
                                }
                            }
                        }
                    }

                    // Action Buttons
                    VStack(spacing: DS.Spacing.sm) {
                        DSButton(
                            "Generate Grocery List",
                            icon: "cart.fill",
                            style: .primary
                        ) {
                            showGroceryList = true
                        }

                        DSButton(
                            "Regenerate Meal Plan",
                            icon: "arrow.clockwise",
                            style: .secondary
                        ) {
                            regenerateMeals()
                        }
                    }
                    .padding(.top, DS.Spacing.sm)
                }
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)
            .navigationTitle("Meal Planner")
            .navigationBarTitleDisplayMode(.inline)
            .sheet(isPresented: $showGroceryList) {
                GroceryListSheet()
            }
        }
    }

    private func regenerateMeals() {
        isGenerating = true
        // TODO: Step 24 - Wire to real /v1/assist/stream API with mode="meals"
        // For now, just simulate loading
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
            isGenerating = false
        }
    }
}

// MARK: - Grocery List Sheet

struct GroceryListSheet: View {
    @Environment(\.dismiss) private var dismiss

    // Mock grocery items
    private let mockGroceries: [(aisle: String, items: [String])] = [
        ("Produce", ["Lettuce", "Tomatoes", "Onions"]),
        ("Meat", ["Chicken breast", "Ground turkey"]),
        ("Dairy", ["Shredded cheese", "Mozzarella"]),
        ("Pantry", ["Taco shells", "Spaghetti", "Marinara sauce", "Pizza dough"])
    ]

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    ForEach(mockGroceries, id: \.aisle) { section in
                        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                            Text(section.aisle)
                                .font(DS.Typography.titleSmall)
                                .foregroundColor(DS.Colors.textPrimary)

                            ForEach(section.items, id: \.self) { item in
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

#Preview("Grocery Sheet") {
    GroceryListSheet()
}
