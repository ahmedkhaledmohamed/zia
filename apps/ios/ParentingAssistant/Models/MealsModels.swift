import Foundation

struct GroceryItem: Identifiable, Hashable, Codable {
    var id: UUID = UUID()
    var name: String
    var aisle: String

    enum CodingKeys: String, CodingKey {
        case name
        case aisle
    }

    init(name: String, aisle: String) {
        self.id = UUID()
        self.name = name
        self.aisle = aisle
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.id = UUID()
        self.name = try container.decode(String.self, forKey: .name)
        self.aisle = try container.decode(String.self, forKey: .aisle)
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(name, forKey: .name)
        try container.encode(aisle, forKey: .aisle)
    }
}

struct GroceryAisleGroup: Identifiable, Hashable {
    let id = UUID()
    var aisle: String
    var items: [GroceryItem]
}

// Unified response format matching backend's plan_text field
struct MealsFinalPayload: Codable {
    var plan_text: String
    var meta: [String: AnyCodable]?

    // Legacy fields for backwards compatibility (optional)
    var query: String?
    var grocery: Grocery?

    struct Grocery: Codable {
        var aisles: [String: [GroceryItem]]
    }
}

// MARK: - Grocery Session (Step 43)

/// A grocery shopping session with item checklist
struct GrocerySession: Identifiable, Codable {
    let id: Int
    let artifactId: Int?
    var status: SessionStatus
    let startedAt: String?
    var completedAt: String?
    var items: [GrocerySessionItem]
    let itemsTotal: Int
    var itemsChecked: Int
    let autoAddToPantry: Bool
    let storeName: String?
    var notes: String?

    enum SessionStatus: String, Codable {
        case inProgress = "in_progress"
        case completed
        case abandoned
    }

    var progressPercent: Double {
        guard itemsTotal > 0 else { return 0 }
        return Double(itemsChecked) / Double(itemsTotal) * 100
    }

    var itemsByAisle: [String: [GrocerySessionItem]] {
        Dictionary(grouping: items) { $0.aisle }
    }

    enum CodingKeys: String, CodingKey {
        case id
        case artifactId = "artifact_id"
        case status
        case startedAt = "started_at"
        case completedAt = "completed_at"
        case items
        case itemsTotal = "items_total"
        case itemsChecked = "items_checked"
        case autoAddToPantry = "auto_add_to_pantry"
        case storeName = "store_name"
        case notes
    }
}

/// An item within a grocery session
struct GrocerySessionItem: Identifiable, Codable, Hashable {
    var id: String { "\(name)|\(unit)" }
    let name: String
    let aisle: String
    let quantity: Double?
    let unit: String
    var checked: Bool
    var checkedAt: String?
    var skipped: Bool

    enum CodingKeys: String, CodingKey {
        case name, aisle, quantity, unit, checked, skipped
        case checkedAt = "checked_at"
    }

    init(name: String, aisle: String = "Other", quantity: Double? = 1, unit: String = "", checked: Bool = false, skipped: Bool = false) {
        self.name = name
        self.aisle = aisle
        self.quantity = quantity
        self.unit = unit
        self.checked = checked
        self.checkedAt = nil
        self.skipped = skipped
    }
}

/// Shopping statistics
struct ShoppingStats: Codable {
    let totalTrips: Int
    let completedTrips: Int
    let totalItemsBought: Int
    let avgCompletionRate: Double?
    let daysAnalyzed: Int

    enum CodingKeys: String, CodingKey {
        case totalTrips = "total_trips"
        case completedTrips = "completed_trips"
        case totalItemsBought = "total_items_bought"
        case avgCompletionRate = "avg_completion_rate"
        case daysAnalyzed = "days_analyzed"
    }
}

/// Meal plan response from MealPlanner agent
/// Parsed from meta field in final event
struct MealPlanResponse: Codable {
    let days: [MealPlanDay]
    let grocery: GroceryList?
    let missingGrocery: GroceryList?
    let mealPlan: StructuredMealPlan?

    enum CodingKeys: String, CodingKey {
        case days, grocery
        case missingGrocery = "missing_grocery"
        case mealPlan = "meal_plan"
    }

    init(from decoder: Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        mealPlan = try values.decodeIfPresent(StructuredMealPlan.self, forKey: .mealPlan)
        if let mealPlan {
            guard mealPlan.schema_version == 1 else {
                throw DecodingError.dataCorruptedError(forKey: .mealPlan, in: values,
                                                       debugDescription: "Unsupported meal plan version")
            }
            days = mealPlan.dayCards
            grocery = mealPlan.groceryList
            missingGrocery = mealPlan.missingGroceryList
        } else {
            days = try values.decodeIfPresent([MealPlanDay].self, forKey: .days) ?? []
            grocery = try values.decodeIfPresent(GroceryList.self, forKey: .grocery)
            missingGrocery = try values.decodeIfPresent(GroceryList.self, forKey: .missingGrocery)
        }
    }
}

struct MealPlanDay: Codable, Identifiable {
    var id: String { title }
    let title: String
    let description: String
    let metadata: String?
    var recipe_id: String?
    var servings: Int?
    var ingredients: [PlannedIngredient]?
    var instructions: [String]?
}

struct GroceryList: Codable {
    let aisles: [String: [String]]
    var items: [PlannedGroceryItem]?

    var sessionItems: [GrocerySessionItem] {
        if let items {
            return items.map { GrocerySessionItem(name: $0.name, aisle: $0.aisle,
                quantity: $0.quantity, unit: $0.unit) }
        }
        return aisles.keys.sorted().flatMap { aisle in
            (aisles[aisle] ?? []).map { GrocerySessionItem(name: $0, aisle: aisle, quantity: nil) }
        }
    }
}

struct PlannedIngredient: Codable {
    let name: String
    let quantity: Double?
    let unit: String
    let source_text: String
}

struct PlannedGroceryItem: Codable {
    let name: String
    let quantity: Double?
    let unit: String
    let aisle: String
    let recipe_ids: [String]
}

struct StructuredMeal: Codable {
    let day: Int
    let recipe_id: String
    let title: String
    let servings: Int
    let ingredients: [PlannedIngredient]
    let instructions: [String]
}

struct StructuredMealPlan: Codable {
    let schema_version: Int
    let meals: [StructuredMeal]
    let groceries: [PlannedGroceryItem]
    let missing_groceries: [PlannedGroceryItem]
}

extension StructuredMealPlan {
    func artifactPayload(planText: String) throws -> [String: AnyCodable] {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        return [
            "plan_text": AnyCodable(planText),
            "meal_plan": try decoder.decode(AnyCodable.self, from: encoder.encode(self)),
            "meals": try decoder.decode(AnyCodable.self, from: encoder.encode(dayCards)),
            "grocery": try decoder.decode(AnyCodable.self, from: encoder.encode(groceryList)),
        ]
    }

    var dayCards: [MealPlanDay] {
        meals.map { meal in
            let ingredients = meal.ingredients.map { ingredient in
                let amount = ingredient.quantity.map {
                    $0.formatted(.number.precision(.fractionLength(0...3)))
                } ?? "Check quantity:"
                return [amount, ingredient.unit, ingredient.name].filter { !$0.isEmpty }.joined(separator: " ")
            }.joined(separator: "; ")
            return MealPlanDay(title: "Day \(meal.day): \(meal.title)",
                               description: "Ingredients: \(ingredients)\n" + meal.instructions.joined(separator: "\n"),
                               metadata: "\(meal.servings) servings", recipe_id: meal.recipe_id,
                               servings: meal.servings, ingredients: meal.ingredients, instructions: meal.instructions)
        }
    }

    var groceryList: GroceryList { list(for: groceries) }
    var missingGroceryList: GroceryList { list(for: missing_groceries) }

    private func list(for items: [PlannedGroceryItem]) -> GroceryList {
        GroceryList(aisles: Dictionary(grouping: items, by: \.aisle).mapValues {
            $0.map { item in
                guard let quantity = item.quantity else { return "\(item.name) (check quantity)" }
                return [quantity.formatted(.number.precision(.fractionLength(0...3))), item.unit, item.name]
                    .filter { !$0.isEmpty }.joined(separator: " ")
            }
        }, items: items)
    }
}

// Dated week responses preserve the artifact ID used by shopping snapshots.
struct MealDateMapping: Codable {
    let day: Int
    let date: String
}

struct ShoppingQuantityChange: Codable {
    let name: String
    let unit: String
    let before: Double?
    let after: Double?
    let wasPresent: Bool
    let isPresent: Bool

    enum CodingKeys: String, CodingKey {
        case name, unit, before, after
        case wasPresent = "was_present"
        case isPresent = "is_present"
    }
}

struct MealWeekSnapshot: Codable {
    let artifact: Artifact
    let weekId: String
    let revision: Int
    let startsOn: String
    let timezone: String
    let previousArtifactId: Int?
    let sourceArtifactId: Int?
    let mealDates: [MealDateMapping]
    let shoppingChanges: [ShoppingQuantityChange]
    let shoppingPolicy: String

    enum CodingKeys: String, CodingKey {
        case artifact, revision, timezone
        case weekId = "week_id"
        case startsOn = "starts_on"
        case previousArtifactId = "previous_artifact_id"
        case sourceArtifactId = "source_artifact_id"
        case mealDates = "meal_dates"
        case shoppingChanges = "shopping_changes"
        case shoppingPolicy = "shopping_policy"
    }
}

struct MealWeekPreview: Codable {
    let startsOn: String
    let timezone: String
    let expectedArtifactId: Int?
    let payload: [String: AnyCodable]
    let shoppingChanges: [ShoppingQuantityChange]
    let shoppingPolicy: String
    let previewHash: String

    enum CodingKeys: String, CodingKey {
        case timezone, payload
        case startsOn = "starts_on"
        case expectedArtifactId = "expected_artifact_id"
        case shoppingChanges = "shopping_changes"
        case shoppingPolicy = "shopping_policy"
        case previewHash = "preview_hash"
    }
}

struct MealWeekLookup: Decodable {
    let week: MealWeekSnapshot?
    let localToday: String?
    enum CodingKeys: String, CodingKey {
        case week
        case localToday = "local_today"
    }
}

struct WeekRecipeChoice: Decodable, Identifiable {
    var id: String { recipe_id }
    let recipe_id: String
    let title: String
    let servings: Int
    let ingredients: [PlannedIngredient]
    let instructions: [String]
}

struct WeekRecipeResults: Decodable {
    let recipes: [WeekRecipeChoice]
}

/// Calendar-only dates never pass through the device's local midnight or DST offset.
enum MealWeekCalendar {
    static func date(_ value: String) -> Date? {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = TimeZone(secondsFromGMT: 0)
        formatter.dateFormat = "yyyy-MM-dd"
        formatter.isLenient = false
        guard let result = formatter.date(from: value), formatter.string(from: result) == value else { return nil }
        return result
    }

    static func string(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = TimeZone(secondsFromGMT: 0)
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter.string(from: date)
    }

    static func adding(_ days: Int, to value: String) -> String? {
        guard let date = date(value) else { return nil }
        return string(date.addingTimeInterval(Double(days) * 86_400))
    }

    static func label(_ value: String) -> String {
        guard let date = date(value) else { return value }
        let formatter = DateFormatter()
        formatter.timeZone = TimeZone(secondsFromGMT: 0)
        formatter.setLocalizedDateFormatFromTemplate("EEE d MMM")
        return formatter.string(from: date)
    }
}

extension MealWeekSnapshot {
    func meal(on date: String) -> StructuredMeal? {
        guard let day = mealDates.first(where: { $0.date == date })?.day else { return nil }
        return artifact.structuredMealPlan?.meals.first { $0.day == day }
    }

    var hasValidDates: Bool {
        guard let plan = artifact.structuredMealPlan,
              (1...7).contains(plan.meals.count), plan.meals.count == mealDates.count,
              Set(mealDates.map(\.day)) == Set(plan.meals.map(\.day)),
              Set(mealDates.map(\.date)).count == mealDates.count else { return false }
        return mealDates.allSatisfy { (1...7).contains($0.day)
            && MealWeekCalendar.adding($0.day - 1, to: startsOn) == $0.date }
    }
}

struct PendingMealWeekChange: Codable {
    let kind: String
    let baseArtifactId: Int?
    let body: [String: AnyCodable]
    let preview: MealWeekPreview
    let requestId: UUID
    let previousWeek: MealWeekSnapshot?
    let overlappingWeek: MealWeekSnapshot?
    var attempted = false

    var commitBody: [String: AnyCodable] {
        var result = body
        result["request_id"] = AnyCodable(requestId.uuidString)
        result["preview_hash"] = AnyCodable(preview.previewHash)
        return result
    }
}

struct MealWeekAssignment {
    let sourceArtifactId: Int
    let startsOn: String
    let timezone: String
    let dates: [Int: String]
    let expectedArtifactId: Int?

    func requestBody() throws -> [String: AnyCodable] {
        guard sourceArtifactId > 0, TimeZone(identifier: timezone) != nil,
              MealWeekCalendar.date(startsOn) != nil, (1...7).contains(dates.count),
              Set(dates.values).count == dates.count,
              dates.allSatisfy({ day, date in
                  (1...14).contains(day) && (0..<7).contains { MealWeekCalendar.adding($0, to: startsOn) == date }
              }), expectedArtifactId.map({ $0 > 0 }) ?? true else {
            throw NSError(domain: "MealWeek", code: 422, userInfo: [NSLocalizedDescriptionKey:
                "Choose one to seven dinners with a different date for each, inside this seven-day period."])
        }
        var body: [String: AnyCodable] = ["source_artifact_id": AnyCodable(sourceArtifactId),
            "starts_on": AnyCodable(startsOn), "timezone": AnyCodable(timezone),
            "meals": AnyCodable(dates.sorted { $0.key < $1.key }.map { day, date in
                AnyCodable(["source_day": AnyCodable(day), "date": AnyCodable(date)])
            })]
        if let expectedArtifactId { body["expected_artifact_id"] = AnyCodable(expectedArtifactId) }
        return body
    }
}

extension DatedDinnerCalendar {
    static func project(owner: Int, timezone: String, snapshots: [MealWeekSnapshot]) -> Self {
        let valid = snapshots.filter(\.hasValidDates)
        let dates = Set(valid.flatMap { snapshot in
            (0..<7).compactMap { MealWeekCalendar.adding($0, to: snapshot.startsOn) }
        })
        let entries: [DatedDinnerEntry] = dates.sorted().compactMap { date in
            let covering = valid.filter { snapshot in
                date >= snapshot.startsOn && date <= (MealWeekCalendar.adding(6, to: snapshot.startsOn) ?? "")
            }.max { first, second in
                if first.startsOn != second.startsOn { return first.startsOn < second.startsOn }
                if first.revision != second.revision { return first.revision < second.revision }
                return first.artifact.id < second.artifact.id
            }
            guard let snapshot = covering, let meal = snapshot.meal(on: date) else { return nil }
            return DatedDinnerEntry(date: date, title: meal.title, servings: meal.servings, artifactId: snapshot.artifact.id)
        }
        return Self(ownerId: owner, timezone: timezone, entries: entries)
    }
}
