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
        switch self {
        case .routineRun, .groceryShopping, .weeklyReview,
             .proactiveSuggestions, .briefingActions:
            return .plus
        case .pdfExport:
            return .pro
        }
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
        guard let mode = modeHint else { return false }
        return plusOnlyAgents.contains(mode)
    }
}

// MARK: - GateService

@MainActor
final class GateService {
    static let shared = GateService()
    private init() {}

    private var subscriptionService: SubscriptionService { SubscriptionService.shared }

    // MARK: - Feature Access

    func canAccess(feature: GatedFeature) -> Bool {
        subscriptionService.tier >= feature.requiredTier
    }

    func gateAction(feature: GatedFeature) -> GateAction {
        if canAccess(feature: feature) {
            return .allow
        }
        // M-PAY.6: Track feature gate hit
        Analytics.capture("feature_gate_hit", properties: [
            "feature": feature.rawValue,
            "feature_name": feature.displayName,
            "required_tier": feature.requiredTier.rawValue,
            "user_tier": subscriptionService.tier.rawValue
        ])
        return .hardGate(
            message: "Upgrade to \(feature.requiredTier.displayName) to unlock \(feature.displayName).",
            resetsAt: nil
        )
    }

    // MARK: - Agent Access

    func canAccessAgent(_ modeHint: String?) -> Bool {
        if !GatedAgent.requiresPlus(modeHint) { return true }
        let hasAccess = subscriptionService.isPlusOrAbove
        if !hasAccess {
            // M-PAY.6: Track agent gate hit
            Analytics.capture("feature_gate_hit", properties: [
                "feature": "agent_\(modeHint ?? "unknown")",
                "feature_name": "Agent: \(modeHint ?? "unknown")",
                "required_tier": "plus",
                "user_tier": subscriptionService.tier.rawValue
            ])
        }
        return hasAccess
    }

    // MARK: - Quota Gates

    func quotaGateAction(for actionType: String = "ai_plans") -> GateAction {
        // Premium users always pass
        if subscriptionService.isPlusOrAbove { return .allow }

        let preflight = subscriptionService.preflightCache
        guard let quota = preflight?.quotas[actionType] else { return .allow }

        let remaining = quota.remaining
        let limit = quota.limit

        if remaining <= 0 {
            // M-PAY.6: Track quota exhaustion
            Analytics.capture("quota_exhausted", properties: [
                "action_type": actionType,
                "limit": limit,
                "user_tier": subscriptionService.tier.rawValue
            ])
            let resetsAt = preflight?.resetsAt
            return .hardGate(
                message: "You've used all \(limit) free \(actionLabel(actionType)) this week.",
                resetsAt: resetsAt
            )
        } else if remaining <= 2 {
            return .softGate(
                bannerText: "\(remaining) free \(actionLabel(actionType)) left this week"
            )
        }

        return .allow
    }

    private func actionLabel(_ actionType: String) -> String {
        switch actionType {
        case "ai_plans": return "plans"
        case "chat_messages": return "messages"
        case "saved_artifacts": return "saves"
        default: return "items"
        }
    }
}
