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
    private func validAmount(_ value: Double?) -> Bool {
        value.map { $0.isFinite && $0 > 0 } ?? true
    }

    var structuredMealPlan: StructuredMealPlan? {
        guard artifactType == .mealPlan else { return nil }
        let legacyMeta = payload["meta"]?.value as? [String: AnyCodable]
        // The canonical field wins even if malformed; do not revive a stale alias.
        guard let value = payload["meal_plan"] ?? legacyMeta?["meal_plan"],
              let data = try? JSONEncoder().encode(value),
              let plan = try? JSONDecoder().decode(StructuredMealPlan.self, from: data),
              plan.schema_version == 1, (1...14).contains(plan.meals.count),
              Set(plan.meals.map(\.day)).count == plan.meals.count,
              plan.meals.allSatisfy({ meal in
                  (1...14).contains(meal.day) && (1...24).contains(meal.servings)
                      && !meal.recipe_id.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                      && !meal.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                      && !meal.ingredients.isEmpty && !meal.instructions.isEmpty
                      && meal.instructions.allSatisfy { !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }
                      && meal.ingredients.allSatisfy { validAmount($0.quantity) && !$0.name.isEmpty }
              }),
              (plan.groceries + plan.missing_groceries).allSatisfy({ validAmount($0.quantity) && !$0.name.isEmpty })
        else { return nil }
        return plan
    }
}
