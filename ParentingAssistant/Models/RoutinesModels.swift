import Foundation

struct RoutineStep: Identifiable, Codable, Hashable {
    var id: UUID { UUID() }
    var title: String
    var duration_min: Int?
    var note: String?

    enum CodingKeys: String, CodingKey {
        case title
        case duration_min
        case note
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
