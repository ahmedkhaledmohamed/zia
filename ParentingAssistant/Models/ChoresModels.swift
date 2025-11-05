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

struct ChoresFinalPayload: Codable {
    var summary: String
    var occurrences: [ChoreOccurrence]
}
