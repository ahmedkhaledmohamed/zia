import SwiftUI

// MARK: - Siri Snippet Views
// These views are displayed in Siri's response UI when intents return results

// MARK: - Meal Snippets

/// Snippet view showing today's meal
@available(iOS 16.0, *)
struct MealSnippetView: View {
    let mealTitle: String

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "fork.knife")
                    .font(.title2)
                    .foregroundColor(DS.Colors.badgeFresh)

                VStack(alignment: .leading, spacing: 2) {
                    Text("Tonight's Dinner")
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)

                    Text(mealTitle)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)
                }

                Spacer()
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

/// Snippet when no meal plan exists
@available(iOS 16.0, *)
struct NoMealPlanSnippetView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "fork.knife")
                    .font(.title2)
                    .foregroundColor(DS.Colors.textTertiary)

                Text("No meal plan yet")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)

                Spacer()
            }

            Text("Open the app to create a meal plan")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - Briefing Snippets

/// Snippet view for daily briefing
@available(iOS 16.0, *)
struct BriefingSnippetView: View {
    let briefingText: String
    let hasMealPlan: Bool
    let hasRoutine: Bool
    let hasChores: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "sun.max.fill")
                    .font(.title2)
                    .foregroundColor(.orange)

                Text("Today's Briefing")
                    .font(DS.Typography.labelLarge)
                    .foregroundColor(DS.Colors.textPrimary)

                Spacer()
            }

            Text(briefingText)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
                .lineLimit(4)

            // Status indicators
            HStack(spacing: DS.Spacing.md) {
                StatusBadge(icon: "fork.knife", label: "Meals", active: hasMealPlan)
                StatusBadge(icon: "moon.fill", label: "Routine", active: hasRoutine)
                StatusBadge(icon: "checklist", label: "Chores", active: hasChores)
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

/// Small status badge for briefing
@available(iOS 16.0, *)
struct StatusBadge: View {
    let icon: String
    let label: String
    let active: Bool

    var body: some View {
        HStack(spacing: 4) {
            Image(systemName: icon)
                .font(.caption)
            Text(label)
                .font(.caption)
        }
        .foregroundColor(active ? DS.Colors.primary : DS.Colors.textTertiary)
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(active ? DS.Colors.primary.opacity(0.1) : DS.Colors.surface)
        .cornerRadius(DS.Radius.sm)
    }
}

// MARK: - Grocery Snippets

/// Snippet showing grocery list items
@available(iOS 16.0, *)
struct GrocerySnippetView: View {
    let itemCount: Int
    let items: [GrocerySessionItem]

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "cart.fill")
                    .font(.title2)
                    .foregroundColor(DS.Colors.primary)

                VStack(alignment: .leading, spacing: 2) {
                    Text("Grocery List")
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text("\(itemCount) items remaining")
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }

                Spacer()
            }

            VStack(alignment: .leading, spacing: 4) {
                ForEach(items, id: \.name) { item in
                    HStack(spacing: DS.Spacing.xs) {
                        Image(systemName: "circle")
                            .font(.caption2)
                            .foregroundColor(DS.Colors.textTertiary)

                        Text(item.name)
                            .font(DS.Typography.body.font)
                            .foregroundColor(DS.Colors.textPrimary)

                        if let quantity = item.quantity, quantity != 1 {
                            Text("x\(quantity.formatted())")
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    }
                }
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

/// Snippet prompting to start grocery shopping
@available(iOS 16.0, *)
struct GroceryPromptSnippetView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "cart.fill")
                    .font(.title2)
                    .foregroundColor(DS.Colors.primary)

                Text("Grocery list ready")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Spacer()
            }

            Text("Open the app to start shopping")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

/// Snippet when no grocery list exists
@available(iOS 16.0, *)
struct NoGrocerySnippetView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "cart")
                    .font(.title2)
                    .foregroundColor(DS.Colors.textTertiary)

                Text("No grocery list")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)

                Spacer()
            }

            Text("Create a meal plan to generate a grocery list")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - Chore Snippets

/// Snippet showing next chore
@available(iOS 16.0, *)
struct ChoreSnippetView: View {
    let choreTitle: String
    let assignee: String

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "checklist")
                    .font(.title2)
                    .foregroundColor(DS.Colors.accent)

                VStack(alignment: .leading, spacing: 2) {
                    Text("Next Chore")
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)

                    Text(choreTitle)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)
                }

                Spacer()
            }

            HStack(spacing: DS.Spacing.xs) {
                Image(systemName: "person.fill")
                    .font(.caption)
                    .foregroundColor(DS.Colors.textTertiary)

                Text("Assigned to: \(assignee)")
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

/// Snippet when no chores scheduled
@available(iOS 16.0, *)
struct NoChoresSnippetView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "checklist")
                    .font(.title2)
                    .foregroundColor(DS.Colors.textTertiary)

                Text("No chores scheduled")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)

                Spacer()
            }

            Text("Open the app to create a chore chart")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - Error & Auth Snippets

/// Snippet for authentication required
@available(iOS 16.0, *)
struct AuthRequiredSnippetView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "person.crop.circle.badge.exclamationmark")
                    .font(.title2)
                    .foregroundColor(.orange)

                Text("Sign in required")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Spacer()
            }

            Text("Please open the app to sign in")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

/// Snippet for error states
@available(iOS 16.0, *)
struct ErrorSnippetView: View {
    let message: String

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "exclamationmark.triangle.fill")
                    .font(.title2)
                    .foregroundColor(.red)

                Text(message)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Spacer()
            }

            Text("Please try again or open the app")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}
