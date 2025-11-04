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

struct RoutineFinalPayload: Codable {
    var age: Int
    var steps: [RoutineStep]
}
