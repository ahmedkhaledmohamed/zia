//
//  WidgetData.swift
//  ParentingAssistant
//
//  M1.1: Shared data models between main app and widget extension
//

import Foundation

// Saved-date projection used by dinner reminders and future widget integration.
// Library artifacts have no date assignment and cannot populate this cache.
struct DatedDinnerEntry: Codable, Equatable {
    let date: String
    let title: String
    let servings: Int
    let artifactId: Int
}

struct DatedDinnerCalendar: Codable {
    static let storageKey = "dated_dinner_calendar_v1"
    let ownerId: Int
    let timezone: String
    let entries: [DatedDinnerEntry]

    private func calendar() -> Calendar? {
        guard let zone = TimeZone(identifier: timezone) else { return nil }
        var calendar = Calendar(identifier: .gregorian); calendar.timeZone = zone
        return calendar
    }

    func dinner(at now: Date, owner: Int) -> DatedDinnerEntry? {
        guard owner == ownerId, let calendar = calendar() else { return nil }
        return entries.first { $0.date == Self.day(now, calendar: calendar) }
    }

    func reminders(hour: Int, minute: Int, after now: Date, owner: Int) -> [(DatedDinnerEntry, Date)] {
        guard owner == ownerId, (0...23).contains(hour), (0...59).contains(minute),
              let calendar = calendar() else { return [] }
        let formatter = DateFormatter(); formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = calendar.timeZone; formatter.dateFormat = "yyyy-MM-dd"; formatter.isLenient = false
        return entries.compactMap { entry in
            guard let day = formatter.date(from: entry.date), formatter.string(from: day) == entry.date,
                  let fire = calendar.nextDate(after: day.addingTimeInterval(-1),
                    matching: DateComponents(hour: hour, minute: minute, second: 0),
                    matchingPolicy: .nextTime, repeatedTimePolicy: .first),
                  Self.day(fire, calendar: calendar) == entry.date, fire > now else { return nil }
            return (entry, fire)
        }.sorted { $0.1 < $1.1 }
    }

    private static func day(_ value: Date, calendar: Calendar) -> String {
        let formatter = DateFormatter(); formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = calendar.timeZone; formatter.dateFormat = "yyyy-MM-dd"
        return formatter.string(from: value)
    }

    static func read(owner: Int, defaults: UserDefaults = .standard) -> Self? {
        guard let data = defaults.data(forKey: storageKey),
              let value = try? JSONDecoder().decode(Self.self, from: data), value.ownerId == owner else { return nil }
        return value
    }

    func store(defaults: UserDefaults = .standard) {
        guard let data = try? JSONEncoder().encode(self) else { return }
        defaults.set(data, forKey: Self.storageKey)
    }
}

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
