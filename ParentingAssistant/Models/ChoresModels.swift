import Foundation

struct ChoreOccurrence: Identifiable, Codable, Hashable {
    var id: UUID { UUID() }
    var name: String
    var at: Date

    enum CodingKeys: String, CodingKey {
        case name
        case at
    }
}

// Unified response format matching backend's plan_text field
struct ChoresFinalPayload: Codable {
    var plan_text: String
    var meta: [String: AnyCodable]?

    // Legacy fields for backwards compatibility (optional)
    var summary: String?
    var occurrences: [ChoreOccurrence]?
}
