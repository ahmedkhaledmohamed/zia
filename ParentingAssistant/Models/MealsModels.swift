import Foundation

struct GroceryItem: Identifiable, Hashable, Codable {
    let id = UUID()
    var name: String
    var aisle: String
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

// AnyCodable helper (if not already defined elsewhere)
struct AnyCodable: Codable {
    let value: Any

    init(_ value: Any) {
        self.value = value
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let int = try? container.decode(Int.self) {
            value = int
        } else if let double = try? container.decode(Double.self) {
            value = double
        } else if let string = try? container.decode(String.self) {
            value = string
        } else if let bool = try? container.decode(Bool.self) {
            value = bool
        } else if let dict = try? container.decode([String: AnyCodable].self) {
            value = dict
        } else if let array = try? container.decode([AnyCodable].self) {
            value = array
        } else {
            value = NSNull()
        }
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        switch value {
        case let int as Int: try container.encode(int)
        case let double as Double: try container.encode(double)
        case let string as String: try container.encode(string)
        case let bool as Bool: try container.encode(bool)
        case let dict as [String: AnyCodable]: try container.encode(dict)
        case let array as [AnyCodable]: try container.encode(array)
        default: try container.encodeNil()
        }
    }
}
