//
//  ReviewManager.swift
//  ParentingAssistant
//
//  M0.3: Smart App Store Review Prompt
//

import StoreKit
import Foundation

// MARK: - Review Event

enum ReviewEvent {
    case mealPlanSaved
    case routineStreakUpdated(streak: Int)
    case grocerySessionCompleted
    case choreScheduleGenerated
    case negativeFeedback
}

// MARK: - Review Manager

@MainActor
class ReviewManager: ObservableObject {
    static let shared = ReviewManager()

    // UserDefaults keys
    private let mealPlansSavedKey = "reviewMealPlansSaved"
    private let routineStreakMaxKey = "reviewRoutineStreakMax"
    private let grocerySessionsCompletedKey = "reviewGrocerySessionsCompleted"
    private let choreSchedulesGeneratedKey = "reviewChoreSchedulesGenerated"
    private let lastPromptDateKey = "reviewLastPromptDate"
    private let hasRecentNegativeFeedbackKey = "reviewHasRecentNegativeFeedback"
    private let negativeFeedbackDateKey = "reviewNegativeFeedbackDate"

    // Trigger thresholds
    private let mealPlanThreshold = 3
    private let streakThreshold = 5
    private let groceryThreshold = 1
    private let choreThreshold = 3

    // Cooldown: 90 days between prompts
    private let cooldownDays = 90
    // Negative feedback suppression: 30 days
    private let negativeFeedbackCooldownDays = 30

    // MARK: - Public API

    /// Record an event and update counters
    func recordEvent(_ event: ReviewEvent) {
        switch event {
        case .mealPlanSaved:
            increment(mealPlansSavedKey)
        case .routineStreakUpdated(let streak):
            let current = UserDefaults.standard.integer(forKey: routineStreakMaxKey)
            if streak > current {
                UserDefaults.standard.set(streak, forKey: routineStreakMaxKey)
            }
        case .grocerySessionCompleted:
            increment(grocerySessionsCompletedKey)
        case .choreScheduleGenerated:
            increment(choreSchedulesGeneratedKey)
        case .negativeFeedback:
            UserDefaults.standard.set(true, forKey: hasRecentNegativeFeedbackKey)
            UserDefaults.standard.set(Date().timeIntervalSince1970, forKey: negativeFeedbackDateKey)
        }
    }

    /// Check eligibility and request review if appropriate.
    /// Call this from calm contexts like HomeView.onAppear.
    func requestReviewIfEligible() {
        guard shouldPrompt() else { return }
        requestReview()
    }

    // MARK: - Legacy API (forwards to new API)

    func recordMealPlanSaved() { recordEvent(.mealPlanSaved) }
    func recordChoreScheduleSaved() { recordEvent(.choreScheduleGenerated) }
    func recordGroceryTripCompleted() { recordEvent(.grocerySessionCompleted) }
    func recordStreakMilestone(days: Int) { recordEvent(.routineStreakUpdated(streak: days)) }
    func recordRoutineCompleted() { recordEvent(.routineStreakUpdated(streak: 1)) }

    // MARK: - Private

    private func shouldPrompt() -> Bool {
        // Rule 1: Cooldown — at least 90 days since last prompt
        let lastPromptTimestamp = UserDefaults.standard.double(forKey: lastPromptDateKey)
        if lastPromptTimestamp > 0 {
            let lastPromptDate = Date(timeIntervalSince1970: lastPromptTimestamp)
            let daysSince = Calendar.current.dateComponents([.day], from: lastPromptDate, to: Date()).day ?? 0
            guard daysSince >= cooldownDays else { return false }
        }

        // Rule 2: No recent negative feedback
        if UserDefaults.standard.bool(forKey: hasRecentNegativeFeedbackKey) {
            let feedbackTimestamp = UserDefaults.standard.double(forKey: negativeFeedbackDateKey)
            if feedbackTimestamp > 0 {
                let feedbackDate = Date(timeIntervalSince1970: feedbackTimestamp)
                let daysSince = Calendar.current.dateComponents([.day], from: feedbackDate, to: Date()).day ?? 0
                if daysSince < negativeFeedbackCooldownDays {
                    return false
                } else {
                    // Clear stale negative feedback flag
                    UserDefaults.standard.set(false, forKey: hasRecentNegativeFeedbackKey)
                }
            }
        }

        // Rule 3: At least one trigger must be met
        let mealsCount = UserDefaults.standard.integer(forKey: mealPlansSavedKey)
        let streakMax = UserDefaults.standard.integer(forKey: routineStreakMaxKey)
        let groceryCount = UserDefaults.standard.integer(forKey: grocerySessionsCompletedKey)
        let choresCount = UserDefaults.standard.integer(forKey: choreSchedulesGeneratedKey)

        let anyTriggerMet = mealsCount >= mealPlanThreshold
            || streakMax >= streakThreshold
            || groceryCount >= groceryThreshold
            || choresCount >= choreThreshold

        return anyTriggerMet
    }

    private func requestReview() {
        guard let windowScene = UIApplication.shared.connectedScenes
            .first(where: { $0.activationState == .foregroundActive }) as? UIWindowScene
        else { return }

        SKStoreReviewController.requestReview(in: windowScene)

        // Record prompt date
        UserDefaults.standard.set(Date().timeIntervalSince1970, forKey: lastPromptDateKey)

        #if DEBUG
        print("ReviewManager: Review prompt shown")
        #endif
    }

    private func increment(_ key: String) {
        let current = UserDefaults.standard.integer(forKey: key)
        UserDefaults.standard.set(current + 1, forKey: key)
    }

    // MARK: - Debug

    #if DEBUG
    func resetForTesting() {
        [mealPlansSavedKey, routineStreakMaxKey, grocerySessionsCompletedKey,
         choreSchedulesGeneratedKey, lastPromptDateKey, hasRecentNegativeFeedbackKey,
         negativeFeedbackDateKey].forEach {
            UserDefaults.standard.removeObject(forKey: $0)
        }
        print("ReviewManager: Reset for testing")
    }
    #endif
}
