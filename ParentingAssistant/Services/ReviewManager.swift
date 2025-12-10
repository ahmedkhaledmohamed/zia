//
//  ReviewManager.swift
//  ParentingAssistant
//
//  Created for Step 1: App Store Review Prompt
//

import StoreKit
import Foundation

@MainActor
class ReviewManager: ObservableObject {
    static let shared = ReviewManager()

    // UserDefaults keys
    private let hasPromptedKey = "hasPromptedForReview"
    private let promptCountKey = "reviewPromptCount"
    private let lastPromptDateKey = "lastReviewPromptDate"
    private let mealPlansSavedKey = "mealPlansSavedCount"
    private let routinesCompletedKey = "routinesCompletedCount"
    private let choreSchedulesSavedKey = "choreSchedulesSavedCount"
    private let groceryTripsCompletedKey = "groceryTripsCompletedCount"

    // Track events
    func recordMealPlanSaved() {
        incrementCounter(mealPlansSavedKey)
        checkAndPrompt(threshold: 3, counterKey: mealPlansSavedKey)
    }

    func recordRoutineCompleted() {
        incrementCounter(routinesCompletedKey)
        checkAndPrompt(threshold: 2, counterKey: routinesCompletedKey)
    }

    func recordChoreScheduleSaved() {
        incrementCounter(choreSchedulesSavedKey)
        checkAndPrompt(threshold: 2, counterKey: choreSchedulesSavedKey)
    }

    func recordGroceryTripCompleted() {
        incrementCounter(groceryTripsCompletedKey)
        checkAndPrompt(threshold: 1, counterKey: groceryTripsCompletedKey)
    }

    func recordStreakMilestone(days: Int) {
        if days == 7 || days == 14 || days == 30 {
            promptForReviewIfEligible()
        }
    }

    // MARK: - Private

    private func incrementCounter(_ key: String) {
        let current = UserDefaults.standard.integer(forKey: key)
        UserDefaults.standard.set(current + 1, forKey: key)
    }

    private func checkAndPrompt(threshold: Int, counterKey: String) {
        let count = UserDefaults.standard.integer(forKey: counterKey)
        if count >= threshold {
            promptForReviewIfEligible()
        }
    }

    private func promptForReviewIfEligible() {
        // Rule 1: Max 3 prompts per year (Apple's limit)
        let promptCount = UserDefaults.standard.integer(forKey: promptCountKey)
        guard promptCount < 3 else { return }

        // Rule 2: At least 30 days since last prompt
        if let lastPrompt = UserDefaults.standard.object(forKey: lastPromptDateKey) as? Date {
            let daysSinceLastPrompt = Calendar.current.dateComponents([.day], from: lastPrompt, to: Date()).day ?? 0
            guard daysSinceLastPrompt >= 30 else { return }
        }

        // Rule 3: Don't prompt on first day
        // (User should have used app for at least 1 day)

        // All checks passed - request review
        requestReview()
    }

    private func requestReview() {
        // Get the current window scene
        guard let windowScene = UIApplication.shared.connectedScenes
            .first(where: { $0.activationState == .foregroundActive }) as? UIWindowScene
        else { return }

        // Request review
        SKStoreReviewController.requestReview(in: windowScene)

        // Update tracking
        UserDefaults.standard.set(
            UserDefaults.standard.integer(forKey: promptCountKey) + 1,
            forKey: promptCountKey
        )
        UserDefaults.standard.set(Date(), forKey: lastPromptDateKey)

        #if DEBUG
        print("📱 Review prompt shown (count: \(UserDefaults.standard.integer(forKey: promptCountKey)))")
        #endif
    }

    // MARK: - Debug (remove in production)

    #if DEBUG
    func resetForTesting() {
        UserDefaults.standard.removeObject(forKey: hasPromptedKey)
        UserDefaults.standard.removeObject(forKey: promptCountKey)
        UserDefaults.standard.removeObject(forKey: lastPromptDateKey)
        UserDefaults.standard.removeObject(forKey: mealPlansSavedKey)
        UserDefaults.standard.removeObject(forKey: routinesCompletedKey)
        UserDefaults.standard.removeObject(forKey: choreSchedulesSavedKey)
        UserDefaults.standard.removeObject(forKey: groceryTripsCompletedKey)
        print("📱 Review manager reset for testing")
    }
    #endif
}
