import AppIntents
import SwiftUI

// MARK: - What's For Dinner Intent

/// Siri intent to check today's dinner plan
@available(iOS 16.0, *)
struct WhatsForDinnerIntent: AppIntent {
    static var title: LocalizedStringResource = "What's for Dinner"
    static var description = IntentDescription("Check what's planned for dinner tonight")
    static var openAppWhenRun: Bool = false

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog & ShowsSnippetView {
        // Check authentication
        guard AppSession.shared.isAuthenticated else {
            return .result(
                dialog: IntentDialog("Please open the app and sign in first.")
            ) {
                AuthRequiredSnippetView()
            }
        }

        // Fetch today's meal plan from artifacts
        let client = ArtifactsClient()
        do {
            let artifacts = try await client.listArtifacts(type: .mealPlan, limit: 1)
            if let todaysPlan = artifacts.first {
                let title = todaysPlan.title
                return .result(
                    dialog: IntentDialog(stringLiteral: "Tonight's dinner: \(title)")
                ) {
                    MealSnippetView(mealTitle: title)
                }
            } else {
                return .result(
                    dialog: IntentDialog("You don't have a meal plan yet. Want me to help create one?")
                ) {
                    NoMealPlanSnippetView()
                }
            }
        } catch {
            return .result(
                dialog: IntentDialog("I couldn't check your meal plan. Please try again.")
            ) {
                ErrorSnippetView(message: "Unable to load meal plan")
            }
        }
    }
}

// MARK: - Daily Briefing Intent

/// Siri intent to get the daily family briefing
@available(iOS 16.0, *)
struct DailyBriefingIntent: AppIntent {
    static var title: LocalizedStringResource = "Daily Family Briefing"
    static var description = IntentDescription("Get your daily family update")
    static var openAppWhenRun: Bool = false

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog & ShowsSnippetView {
        guard AppSession.shared.isAuthenticated else {
            return .result(
                dialog: IntentDialog("Please open the app and sign in first.")
            ) {
                AuthRequiredSnippetView()
            }
        }

        let client = BriefingClient()
        do {
            let briefing = try await client.fetchDailyBriefing()
            return .result(
                dialog: IntentDialog(stringLiteral: briefing.text)
            ) {
                BriefingSnippetView(
                    briefingText: briefing.text,
                    hasMealPlan: briefing.hasMealPlan,
                    hasRoutine: briefing.hasRoutine,
                    hasChores: briefing.hasChores
                )
            }
        } catch {
            return .result(
                dialog: IntentDialog("I couldn't get your briefing. Please try again.")
            ) {
                ErrorSnippetView(message: "Unable to load briefing")
            }
        }
    }
}

// MARK: - Start Bedtime Routine Intent

/// Siri intent to start the bedtime routine
@available(iOS 16.0, *)
struct StartBedtimeRoutineIntent: AppIntent {
    static var title: LocalizedStringResource = "Start Bedtime Routine"
    static var description = IntentDescription("Begin the bedtime routine for your kids")
    static var openAppWhenRun: Bool = true  // Opens app for run mode

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog {
        guard AppSession.shared.isAuthenticated else {
            return .result(dialog: IntentDialog("Please open the app and sign in first."))
        }

        // Set deep link destination for app to handle
        DeepLinkManager.shared.pendingDestination = .bedtimeRoutine
        return .result(dialog: IntentDialog("Starting bedtime routine. Let's get the kids to sleep!"))
    }
}

// MARK: - Get Grocery List Intent

/// Siri intent to get the grocery list
@available(iOS 16.0, *)
struct GetGroceryListIntent: AppIntent {
    static var title: LocalizedStringResource = "Get Grocery List"
    static var description = IntentDescription("Check what's on your grocery list")
    static var openAppWhenRun: Bool = false

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog & ShowsSnippetView {
        guard AppSession.shared.isAuthenticated else {
            return .result(
                dialog: IntentDialog("Please open the app and sign in first.")
            ) {
                AuthRequiredSnippetView()
            }
        }

        let client = GrocerySessionClient()
        do {
            try await client.fetchActiveSession()
            if let session = client.activeSession {
                let uncheckedItems = session.items.filter { !$0.checked && !$0.skipped }
                let itemCount = uncheckedItems.count
                let itemNames = uncheckedItems.prefix(5).map { $0.name }.joined(separator: ", ")

                return .result(
                    dialog: IntentDialog(stringLiteral: "You have \(itemCount) items left. Including: \(itemNames)")
                ) {
                    GrocerySnippetView(
                        itemCount: itemCount,
                        items: Array(uncheckedItems.prefix(5))
                    )
                }
            } else {
                // Check for recent meal plan with grocery list
                let artifactsClient = ArtifactsClient()
                let artifacts = try await artifactsClient.listArtifacts(type: .mealPlan, limit: 1)
                if let _ = artifacts.first {
                    return .result(
                        dialog: IntentDialog("You have a meal plan with a grocery list. Open the app to start shopping.")
                    ) {
                        GroceryPromptSnippetView()
                    }
                } else {
                    return .result(
                        dialog: IntentDialog("You don't have a grocery list yet. Create a meal plan first!")
                    ) {
                        NoGrocerySnippetView()
                    }
                }
            }
        } catch {
            return .result(
                dialog: IntentDialog("I couldn't check your grocery list. Please try again.")
            ) {
                ErrorSnippetView(message: "Unable to load grocery list")
            }
        }
    }
}

// MARK: - What's Next Chore Intent

/// Siri intent to check the next chore
@available(iOS 16.0, *)
struct WhatsNextChoreIntent: AppIntent {
    static var title: LocalizedStringResource = "What's the Next Chore"
    static var description = IntentDescription("Check what chore needs to be done next")
    static var openAppWhenRun: Bool = false

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog & ShowsSnippetView {
        guard AppSession.shared.isAuthenticated else {
            return .result(
                dialog: IntentDialog("Please open the app and sign in first.")
            ) {
                AuthRequiredSnippetView()
            }
        }

        let client = ArtifactsClient()
        do {
            let artifacts = try await client.listArtifacts(type: .choreSchedule, limit: 1)
            if let choreArtifact = artifacts.first,
               let daysAnyCodable = choreArtifact.payload["days"]?.value as? [AnyCodable],
               let firstDayAnyCodable = daysAnyCodable.first,
               let todayChores = firstDayAnyCodable.value as? [String: AnyCodable],
               let tasksAnyCodable = todayChores["tasks"]?.value as? [AnyCodable],
               let firstTaskAnyCodable = tasksAnyCodable.first,
               let firstTask = firstTaskAnyCodable.value as? [String: AnyCodable],
               let title = firstTask["title"]?.value as? String {
                let assignee = (firstTask["assignee"]?.value as? String) ?? "Anyone"
                return .result(
                    dialog: IntentDialog(stringLiteral: "Next up: \(title), assigned to \(assignee)")
                ) {
                    ChoreSnippetView(
                        choreTitle: title,
                        assignee: assignee
                    )
                }
            } else {
                return .result(
                    dialog: IntentDialog("No chores scheduled. Want me to help create a chore chart?")
                ) {
                    NoChoresSnippetView()
                }
            }
        } catch {
            return .result(
                dialog: IntentDialog("I couldn't check your chores. Please try again.")
            ) {
                ErrorSnippetView(message: "Unable to load chores")
            }
        }
    }
}

// MARK: - Ask Parenting Assistant Intent

/// Siri intent to ask a parenting question (opens chat)
@available(iOS 16.0, *)
struct AskParentingAssistantIntent: AppIntent {
    static var title: LocalizedStringResource = "Ask Parenting Assistant"
    static var description = IntentDescription("Ask a parenting question")
    static var openAppWhenRun: Bool = true

    @Parameter(title: "Question")
    var question: String?

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog {
        guard AppSession.shared.isAuthenticated else {
            return .result(dialog: IntentDialog("Please open the app and sign in first."))
        }

        if let question = question, !question.isEmpty {
            // Set the question for the chat view to process
            DeepLinkManager.shared.pendingDestination = .chat(question: question)
            return .result(dialog: IntentDialog("Let me help you with that..."))
        } else {
            DeepLinkManager.shared.pendingDestination = .chat(question: nil)
            return .result(dialog: IntentDialog("Opening chat. What would you like to ask?"))
        }
    }
}

// MARK: - Plan Meals Intent

/// Siri intent to start meal planning
@available(iOS 16.0, *)
struct PlanMealsIntent: AppIntent {
    static var title: LocalizedStringResource = "Plan Family Meals"
    static var description = IntentDescription("Start planning meals for the week")
    static var openAppWhenRun: Bool = true

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog {
        guard AppSession.shared.isAuthenticated else {
            return .result(dialog: IntentDialog("Please open the app and sign in first."))
        }

        DeepLinkManager.shared.pendingDestination = .mealPlanner
        return .result(dialog: IntentDialog("Let's plan some meals for the family!"))
    }
}
