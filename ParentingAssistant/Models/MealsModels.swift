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
