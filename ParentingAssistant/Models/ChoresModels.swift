import Foundation

struct ChoreOccurrence: Identifiable, Codable, Hashable {
    let id = UUID()
    var name: String
    var at: Date
}

struct ChoresFinalPayload: Codable {
    var summary: String
    var occurrences: [ChoreOccurrence]
}
