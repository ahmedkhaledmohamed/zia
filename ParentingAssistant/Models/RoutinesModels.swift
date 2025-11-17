import Foundation

// MARK: - Routine Models (Step 24)
// Updated to match backend RoutineAgent response structure

struct RoutineStep: Identifiable, Codable, Hashable {
    var id: String { "\(timeLabel)-\(title)" }
    let timeLabel: String
    let title: String
    let description: String

    enum CodingKeys: String, CodingKey {
        case timeLabel = "time_label"
        case title
        case description
    }
}

/// Bedtime routine response from Routine agent
/// Used in AssistClient.generateBedtimeRoutine() completion handler
struct RoutineResponse: Codable {
    let steps: [RoutineStep]
    let totalDuration: Int?  // minutes

    enum CodingKeys: String, CodingKey {
        case steps
        case totalDuration = "total_duration"
    }
}

// Unified response format matching backend's plan_text field
struct RoutineFinalPayload: Codable {
    var plan_text: String
    var meta: [String: AnyCodable]?

    // Legacy fields for backwards compatibility (optional)
    var age: Int?
    var steps: [RoutineStep]?
}
