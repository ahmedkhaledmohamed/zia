import Foundation

// MARK: - Assist API Models
// Mirrors backend models from gateway/routes/assist.py
// Note: AssistRequest is defined in MealsView.swift to avoid duplication

/// Streaming response event types from SSE endpoint
/// These mirror the events emitted by event_gen() in assist.py
enum AssistStreamEvent {
    case context([String: Any])
    case token(String)
    case toolCall([String: Any])
    case toolResult([String: Any])
    case final(AssistFinalData)
    case refusal(String)
    case quotaExceeded(QuotaExceededData)
    case error(String)
    case done(Int)  // elapsed_ms
    case unknown(String, Data)
}

/// Final event data structure
/// Python: {"event":"final", "data":{"plan_text": str, "meta": dict}}
struct AssistFinalData: Codable {
    let planText: String
    let meta: [String: AnyCodable]  // Agent-specific metadata

    enum CodingKeys: String, CodingKey {
        case planText = "plan_text"
        case meta
    }
}

/// Quota exceeded event data
/// Python: {"event":"quota_exceeded", "data":{...}}
struct QuotaExceededData: Codable {
    let message: String
    let quota: Int
    let used: Int
    let resetDate: String?

    enum CodingKeys: String, CodingKey {
        case message
        case quota
        case used
        case resetDate = "reset_date"
    }
}

// MARK: - Structured Response Models

/// Meal plan response from MealPlanner agent
/// Parsed from meta field in final event
struct MealPlanResponse: Codable {
    let days: [MealPlanDay]
    let grocery: GroceryList?
    let missingGrocery: GroceryList?  // Pantry-filtered grocery list

    enum CodingKeys: String, CodingKey {
        case days
        case grocery
        case missingGrocery = "missing_grocery"
    }
}

struct MealPlanDay: Codable, Identifiable {
    var id: String { title }
    let title: String
    let description: String
    let metadata: String?
}

struct GroceryList: Codable {
    let aisles: [String: [String]]
}

// Note: RoutineStep and RoutineResponse are defined in RoutinesModels.swift

// MARK: - Agent Mode Constants

enum AssistMode {
    static let meals = "meals"
    static let chores = "chores"
    static let routines = "routines"
    static let generic: String? = nil  // nil for generic agent
}

// MARK: - Mission (Pre-configured Agent Tasks)

/// A mission represents a pre-configured agent task that users can trigger with one tap
struct Mission: Identifiable {
    let id: String
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String
    let prompt: String
    let modeHint: String?  // Optional mode to force specific agent routing

    init(
        id: String,
        icon: String,
        iconColor: Color,
        title: String,
        subtitle: String,
        prompt: String,
        modeHint: String? = nil
    ) {
        self.id = id
        self.icon = icon
        self.iconColor = iconColor
        self.title = title
        self.subtitle = subtitle
        self.prompt = prompt
        self.modeHint = modeHint
    }
}

import SwiftUI

/// Predefined missions for quick access across the app
enum Missions {
    static let planDinners = Mission(
        id: "plan_dinners",
        icon: "fork.knife",
        iconColor: DS.Colors.badgeFresh,
        title: "Plan dinners this week",
        subtitle: "5 easy family meals",
        prompt: "Plan 5 easy dinners for this week that my whole family will love. Include a grocery list organized by aisle.",
        modeHint: AssistMode.meals
    )

    static let fixBedtime = Mission(
        id: "fix_bedtime",
        icon: "moon.fill",
        iconColor: DS.Colors.badgeSleep,
        title: "Fix bedtime battles",
        subtitle: "Calm evening routine",
        prompt: "Help me create a calm, screen-free bedtime routine that will help my kids wind down and fall asleep easier.",
        modeHint: AssistMode.routines
    )

    static let lightenHousework = Mission(
        id: "lighten_housework",
        icon: "checklist",
        iconColor: DS.Colors.accent,
        title: "Lighten housework",
        subtitle: "Weekly chore schedule",
        prompt: "Create a realistic weekly chore schedule for our family that distributes tasks fairly and keeps the house tidy.",
        modeHint: AssistMode.chores
    )

    /// All available missions for display
    static let all: [Mission] = [
        planDinners,
        fixBedtime,
        lightenHousework
    ]
}
