import Foundation

// MARK: - Gate Actions

enum GateAction {
    case allow
    case softGate(bannerText: String)
    case hardGate(message: String, resetsAt: Date?)
}

// MARK: - Gated Features

enum GatedFeature: String {
    case routineRun = "routine_run"
    case groceryShopping = "grocery_shopping"
    case weeklyReview = "weekly_review"
    case proactiveSuggestions = "proactive_suggestions"
    case briefingActions = "briefing_actions"
    case pdfExport = "pdf_export"

    var requiredTier: SubscriptionTier {
        return .free  // Everything is free now
    }

    var displayName: String {
        switch self {
        case .routineRun: return "Routine Run Mode"
        case .groceryShopping: return "Grocery Shopping Mode"
        case .weeklyReview: return "Weekly Review"
        case .proactiveSuggestions: return "Proactive Suggestions"
        case .briefingActions: return "Briefing Plan Actions"
        case .pdfExport: return "PDF Export"
        }
    }
}

// MARK: - Gated Agents

enum GatedAgent: String {
    case activities, school, health, events, travel

    static let plusOnlyAgents: Set<String> = ["activities", "school", "health", "events", "travel"]

    static func requiresPlus(_ modeHint: String?) -> Bool {
        return false  // Nothing requires Plus anymore
    }
}

// MARK: - GateService

@MainActor
final class GateService {
    static let shared = GateService()
    private init() {}

    // MARK: - Feature Access (always allowed)

    func canAccess(feature: GatedFeature) -> Bool {
        return true
    }

    func gateAction(feature: GatedFeature) -> GateAction {
        return .allow
    }

    // MARK: - Agent Access (always allowed)

    func canAccessAgent(_ modeHint: String?) -> Bool {
        return true
    }

    // MARK: - Quota Gates (always allowed)

    func quotaGateAction(for actionType: String = "ai_plans") -> GateAction {
        return .allow
    }
}
