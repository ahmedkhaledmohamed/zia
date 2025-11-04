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

struct MealsFinalPayload: Codable {
    var query: String
    var plan_text: String
    var grocery: Grocery
    struct Grocery: Codable {
        var aisles: [String: [GroceryItem]]
    }
}
