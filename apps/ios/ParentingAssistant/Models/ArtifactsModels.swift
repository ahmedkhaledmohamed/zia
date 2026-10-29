import Foundation

/// Type of AI artifact
enum ArtifactType: String, Codable {
    case mealPlan = "meal_plan"
    case bedtimeRoutine = "bedtime_routine"
    case choreSchedule = "chore_schedule"
}

/// AI artifact saved by user (meal plans, routines, etc.)
struct Artifact: Codable, Identifiable {
    let id: Int
    let userId: Int
    let artifactType: ArtifactType
    let title: String
    let payload: [String: AnyCodable]
    let createdAt: Date

    enum CodingKeys: String, CodingKey {
        case id
        case userId = "user_id"
        case artifactType = "artifact_type"
        case title
        case payload
        case createdAt = "created_at"
    }
}

/// Request to create a new artifact
struct ArtifactCreateRequest: Codable {
    let artifactType: ArtifactType
    let title: String
    let payload: [String: AnyCodable]
    let requestId: UUID?

    init(artifactType: ArtifactType, title: String, payload: [String: AnyCodable], requestId: UUID? = nil) {
        self.artifactType = artifactType
        self.title = title
        self.payload = payload
        self.requestId = requestId
    }

    enum CodingKeys: String, CodingKey {
        case artifactType = "artifact_type"
        case title
        case payload
        case requestId = "request_id"
    }
}

extension Artifact {
    var structuredMealPlan: StructuredMealPlan? {
        guard let value = payload["meal_plan"],
              let data = try? JSONEncoder().encode(value) else { return nil }
        return try? JSONDecoder().decode(StructuredMealPlan.self, from: data)
    }
}
