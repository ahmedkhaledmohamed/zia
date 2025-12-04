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
    var id: String { name }
    let name: String
    let aisle: String
    let quantity: Int
    let unit: String
    var checked: Bool
    var checkedAt: String?
    var skipped: Bool

    enum CodingKeys: String, CodingKey {
        case name, aisle, quantity, unit, checked, skipped
        case checkedAt = "checked_at"
    }

    init(name: String, aisle: String = "Other", quantity: Int = 1, unit: String = "", checked: Bool = false, skipped: Bool = false) {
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
