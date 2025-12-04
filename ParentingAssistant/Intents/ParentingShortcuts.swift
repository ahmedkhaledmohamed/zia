import AppIntents

// MARK: - App Shortcuts Provider

/// Registers all Siri shortcuts with their trigger phrases
@available(iOS 16.0, *)
struct ParentingShortcutsProvider: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        // What's for Dinner
        AppShortcut(
            intent: WhatsForDinnerIntent(),
            phrases: [
                "What's for dinner in \(.applicationName)",
                "What are we eating in \(.applicationName)",
                "Tonight's dinner from \(.applicationName)",
                "Check dinner plan with \(.applicationName)"
            ],
            shortTitle: "What's for Dinner",
            systemImageName: "fork.knife"
        )

        // Daily Briefing
        AppShortcut(
            intent: DailyBriefingIntent(),
            phrases: [
                "Get my family briefing from \(.applicationName)",
                "Daily update from \(.applicationName)",
                "What's happening today in \(.applicationName)",
                "Morning briefing from \(.applicationName)"
            ],
            shortTitle: "Daily Briefing",
            systemImageName: "sun.max.fill"
        )

        // Start Bedtime Routine
        AppShortcut(
            intent: StartBedtimeRoutineIntent(),
            phrases: [
                "Start bedtime routine with \(.applicationName)",
                "Begin bedtime with \(.applicationName)",
                "It's bedtime in \(.applicationName)",
                "Kids bedtime with \(.applicationName)"
            ],
            shortTitle: "Bedtime Routine",
            systemImageName: "moon.fill"
        )

        // Get Grocery List
        AppShortcut(
            intent: GetGroceryListIntent(),
            phrases: [
                "What's on my grocery list in \(.applicationName)",
                "Check grocery list with \(.applicationName)",
                "Shopping list from \(.applicationName)",
                "What do I need to buy in \(.applicationName)"
            ],
            shortTitle: "Grocery List",
            systemImageName: "cart.fill"
        )

        // What's Next Chore
        AppShortcut(
            intent: WhatsNextChoreIntent(),
            phrases: [
                "What's the next chore in \(.applicationName)",
                "Who does chores in \(.applicationName)",
                "Check chore chart with \(.applicationName)",
                "What chores are due in \(.applicationName)"
            ],
            shortTitle: "Next Chore",
            systemImageName: "checklist"
        )

        // Ask Parenting Assistant
        AppShortcut(
            intent: AskParentingAssistantIntent(),
            phrases: [
                "Ask \(.applicationName) \(\.$question)",
                "Help me with \(\.$question) in \(.applicationName)",
                "Parenting help with \(\.$question)"
            ],
            shortTitle: "Ask Question",
            systemImageName: "bubble.left.fill"
        )

        // Plan Meals
        AppShortcut(
            intent: PlanMealsIntent(),
            phrases: [
                "Plan meals with \(.applicationName)",
                "Help me plan dinners in \(.applicationName)",
                "Create meal plan in \(.applicationName)",
                "What should we eat this week with \(.applicationName)"
            ],
            shortTitle: "Plan Meals",
            systemImageName: "fork.knife.circle"
        )
    }
}
