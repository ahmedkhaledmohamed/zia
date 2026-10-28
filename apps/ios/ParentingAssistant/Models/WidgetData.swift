//
//  WidgetData.swift
//  ParentingAssistant
//
//  M1.1: Shared data models between main app and widget extension
//

import Foundation

// MARK: - App Group

enum AppGroupConfig {
    static let suiteName = "group.com.ParentingAssistant.shared"

    static var sharedDefaults: UserDefaults? {
        UserDefaults(suiteName: suiteName)
    }
}

// MARK: - Widget Data Keys

enum WidgetDataKey {
    static let mealData = "widget_meal_data"
    static let streakData = "widget_streak_data"
    static let briefingData = "widget_briefing_data"
}

// MARK: - Meal Data

struct WidgetMealData: Codable {
    let mealName: String
    let mealDescription: String
    let planDate: Date

    static let placeholder = WidgetMealData(
        mealName: "Pasta Primavera",
        mealDescription: "Fresh seasonal vegetables with penne in a light garlic sauce",
        planDate: Date()
    )
}

// MARK: - Streak Data

struct WidgetStreakData: Codable {
    let currentStreak: Int
    let longestStreak: Int
    let lastCompletedDate: Date?

    static let placeholder = WidgetStreakData(
        currentStreak: 5,
        longestStreak: 12,
        lastCompletedDate: Date()
    )
}

// MARK: - Briefing Data

struct WidgetBriefingData: Codable {
    let greeting: String
    let meals: [String]
    let reminders: [String]
    let streakMessage: String?

    static let placeholder = WidgetBriefingData(
        greeting: "Good morning",
        meals: ["Dinner: Pasta Primavera"],
        reminders: ["Bedtime routine at 7:30 PM"],
        streakMessage: "5 day streak!"
    )
}

// MARK: - Read/Write Helpers

enum WidgetDataStore {
    static func write<T: Encodable>(_ data: T, forKey key: String) {
        guard let defaults = AppGroupConfig.sharedDefaults,
              let encoded = try? JSONEncoder().encode(data) else { return }
        defaults.set(encoded, forKey: key)
    }

    static func read<T: Decodable>(_ type: T.Type, forKey key: String) -> T? {
        guard let defaults = AppGroupConfig.sharedDefaults,
              let data = defaults.data(forKey: key) else { return nil }
        return try? JSONDecoder().decode(type, from: data)
    }
}
