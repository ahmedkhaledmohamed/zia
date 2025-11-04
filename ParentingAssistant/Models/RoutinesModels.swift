import Foundation

struct RoutineStep: Identifiable, Codable, Hashable {
    let id = UUID()
    var title: String
    var duration_min: Int?
    var note: String?
}

struct RoutineFinalPayload: Codable {
    var age: Int
    var steps: [RoutineStep]
}
