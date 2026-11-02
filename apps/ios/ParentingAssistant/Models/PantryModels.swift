import Foundation

// MARK: - Pantry Models

/// Individual pantry item
struct PantryItem: Codable, Identifiable, Equatable {
    var id = UUID()
    var name: String
    var quantity: Double?
    var unit: String?

    enum CodingKeys: String, CodingKey {
        case name
        case quantity
        case unit
    }

    init(id: UUID = UUID(), name: String, quantity: Double? = nil, unit: String? = nil) {
        self.id = id
        self.name = name
        self.quantity = quantity
        self.unit = unit
    }

    // Custom decoder to handle missing ID
    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.id = UUID()
        self.name = try container.decode(String.self, forKey: .name)
        self.quantity = try container.decodeIfPresent(Double.self, forKey: .quantity)
        self.unit = try container.decodeIfPresent(String.self, forKey: .unit)
    }

    // Custom encoder to exclude ID from server payload
    func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(name, forKey: .name)
        try container.encodeIfPresent(quantity, forKey: .quantity)
        try container.encodeIfPresent(unit, forKey: .unit)
    }
}

/// Pantry container with items and metadata
struct Pantry: Codable {
    var items: [PantryItem]
    var lastUpdated: Date?

    enum CodingKeys: String, CodingKey {
        case items
        case lastUpdated = "last_updated"
    }

    init(items: [PantryItem] = [], lastUpdated: Date? = nil) {
        self.items = items
        self.lastUpdated = lastUpdated
    }

    // Helper to convert to server format
    func toServerFormat() -> [String: Any] {
        var result: [String: Any] = [:]

        // Convert items to array of dictionaries
        let itemsArray = items.map { item -> [String: Any] in
            var dict: [String: Any] = ["name": item.name]
            if let quantity = item.quantity {
                dict["quantity"] = quantity
            }
            if let unit = item.unit {
                dict["unit"] = unit
            }
            return dict
        }

        result["items"] = itemsArray

        // Add ISO8601 formatted date if present
        if let date = lastUpdated {
            let formatter = ISO8601DateFormatter()
            result["last_updated"] = formatter.string(from: date)
        }

        return result
    }

    // Helper to create from server format
    static func fromServerFormat(_ dict: [String: Any]) -> Pantry {
        var pantry = Pantry()
        #if DEBUG
        print("Pantry.fromServerFormat: Input dict keys: \(dict.keys)")
        #endif

        // First try standard array of dictionaries
        if let itemsArray = dict["items"] as? [[String: Any]] {
            #if DEBUG
            print("Pantry.fromServerFormat: Found \(itemsArray.count) items in array")
            #endif
            pantry.items = itemsArray.compactMap { itemDict in
                guard let name = itemDict["name"] as? String else {
                    #if DEBUG
                    print("Pantry.fromServerFormat: Skipping item with no name: \(itemDict)")
                    #endif
                    return nil
                }
                let quantity = itemDict["quantity"] as? Double
                let unit = itemDict["unit"] as? String
                return PantryItem(name: name, quantity: quantity, unit: unit)
            }
        }
        // Handle AnyCodable array wrapper
        else if let itemsAnyCodableArray = dict["items"] as? [AnyCodable] {
            #if DEBUG
            print("Pantry.fromServerFormat: Found \(itemsAnyCodableArray.count) AnyCodable items")
            #endif
            pantry.items = itemsAnyCodableArray.compactMap { anyCodableItem in
                // Extract the dictionary from AnyCodable
                guard let itemDict = anyCodableItem.value as? [String: Any] else {
                    #if DEBUG
                    print("Pantry.fromServerFormat: AnyCodable item is not a dictionary")
                    #endif
                    return nil
                }

                // Now extract values, handling nested AnyCodable
                var name: String?
                var quantity: Double?
                var unit: String?

                if let nameAny = itemDict["name"] {
                    if let n = nameAny as? String {
                        name = n
                    } else if let anyCodable = nameAny as? AnyCodable {
                        name = anyCodable.value as? String
                    }
                }

                if let quantityAny = itemDict["quantity"] {
                    if let q = quantityAny as? Double {
                        quantity = q
                    } else if let q = quantityAny as? Int {
                        quantity = Double(q)
                    } else if let anyCodable = quantityAny as? AnyCodable {
                        if let q = anyCodable.value as? Double {
                            quantity = q
                        } else if let q = anyCodable.value as? Int {
                            quantity = Double(q)
                        }
                    }
                }

                if let unitAny = itemDict["unit"] {
                    if let u = unitAny as? String {
                        unit = u
                    } else if let anyCodable = unitAny as? AnyCodable {
                        unit = anyCodable.value as? String
                    }
                }

                guard let itemName = name else {
                    #if DEBUG
                    print("Pantry.fromServerFormat: No name found in AnyCodable item")
                    #endif
                    return nil
                }

                return PantryItem(name: itemName, quantity: quantity, unit: unit)
            }
        } else {
            #if DEBUG
            print("Pantry.fromServerFormat: No items array found or unhandled type")
            if let itemsAnyCodable = dict["items"] {
                print("Pantry.fromServerFormat: items exists but is type: \(type(of: itemsAnyCodable))")
            }
            #endif
        }

        if let lastUpdatedString = dict["last_updated"] as? String {
            let formatter = ISO8601DateFormatter()
            pantry.lastUpdated = formatter.date(from: lastUpdatedString)
        }

        return pantry
    }
}

// MARK: - Common units for pantry items
extension PantryItem {
    static func parseQuantity(_ text: String, locale: Locale = .current) -> Double? {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        let normalized = trimmed.replacingOccurrences(of: locale.decimalSeparator ?? ".", with: ".")
        guard normalized.range(of: #"^(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$"#, options: .regularExpression) != nil,
              let number = Double(normalized), number.isFinite, number >= 0 else { return nil }
        return number
    }

    static let commonUnits = [
        "box", "boxes",
        "can", "cans",
        "jar", "jars",
        "bottle", "bottles",
        "bag", "bags",
        "package", "packages",
        "pound", "pounds", "lb", "lbs",
        "ounce", "ounces", "oz",
        "cup", "cups",
        "piece", "pieces",
        "bunch", "bunches",
        "head", "heads"
    ]
}