import Foundation

// MARK: - Household Profile

/// Represents the household composition with adults and kids
struct HouseholdProfile: Codable {
    var adults: [Adult] = []
    var kids: [Kid] = []
    var notes: String?
    private var original: [String: AnyCodable] = [:]

    init(from decoder: Decoder) throws {
        original = try [String: AnyCodable](from: decoder)
        if let value = original["adults"], !(value.value is NSNull) {
            if let count = value.value as? Int, !(value.value is Bool), (0...24).contains(count) {
                adults = (0..<count).map { _ in Adult(name: "", role: "") }
            } else {
                adults = try JSONDecoder().decode([Adult].self, from: JSONEncoder().encode(value))
            }
        }
        if let value = original["kids"] ?? original["children"], !(value.value is NSNull) {
            kids = try JSONDecoder().decode([Kid].self, from: JSONEncoder().encode(value))
        }
        notes = try profileText(original["notes"])
    }

    init(adults: [Adult] = [], kids: [Kid] = [], notes: String? = nil) {
        self.adults = adults; self.kids = kids; self.notes = notes
    }

    func encode(to encoder: Encoder) throws {
        var values = original
        if let count = original["adults"]?.value as? Int, count == adults.count,
           adults.allSatisfy({ $0.name.isEmpty && $0.role.isEmpty }) {
            values["adults"] = AnyCodable(count)
        } else {
            values["adults"] = try profileJSON(adults)
        }
        values["kids"] = try profileJSON(kids)
        if original["children"] != nil { values["children"] = AnyCodable([AnyCodable]()) }
        if notes != nil || original["notes"] != nil { values["notes"] = AnyCodable(notes as Any? ?? NSNull()) }
        try values.encode(to: encoder)
    }
}

struct Adult: Codable, Identifiable {
    var id = UUID()
    var name: String
    var role: String
    private var original: [String: AnyCodable] = [:]

    init(name: String, role: String) { self.name = name; self.role = role }
    init(from decoder: Decoder) throws {
        original = try [String: AnyCodable](from: decoder)
        name = try profileText(original["name"]) ?? ""
        role = try profileText(original["role"]) ?? ""
    }
    func encode(to encoder: Encoder) throws {
        var values = original
        if !name.isEmpty || original["name"] != nil { values["name"] = AnyCodable(name) }
        if !role.isEmpty || original["role"] != nil { values["role"] = AnyCodable(role) }
        try values.encode(to: encoder)
    }
}

struct Kid: Codable, Identifiable {
    var id = UUID()
    var name: String
    var ageYears: Int
    var bedtime: String?
    private var original: [String: AnyCodable] = [:]
    private var originalAge: Double?
    private var decoded = false

    init(name: String, ageYears: Int, bedtime: String? = nil) {
        self.name = name; self.ageYears = ageYears; self.bedtime = bedtime
    }
    init(from decoder: Decoder) throws {
        original = try [String: AnyCodable](from: decoder)
        decoded = true
        name = try profileText(original["name"]) ?? ""
        let age = original["age_years"] ?? original["age"]
        if let age, !(age.value is NSNull) {
            guard !(age.value is Bool), let number = (age.value as? Double) ?? (age.value as? Int).map(Double.init),
                  number.isFinite, (0...120).contains(number) else {
                throw ProfileModelError.invalidValue
            }
            originalAge = number
        }
        ageYears = originalAge.map(Int.init) ?? 0
        bedtime = try profileText(original["bedtime"])
    }
    func encode(to encoder: Encoder) throws {
        var values = original
        if !name.isEmpty || original["name"] != nil { values["name"] = AnyCodable(name) }
        if !decoded || originalAge.map({ Int($0) != ageYears }) == true || (originalAge == nil && ageYears != 0) {
            values["age_years"] = AnyCodable(ageYears)
            values.removeValue(forKey: "age")
        }
        if bedtime != nil || original["bedtime"] != nil { values["bedtime"] = AnyCodable(bedtime as Any? ?? NSNull()) }
        try values.encode(to: encoder)
    }
}

private enum ProfileModelError: Error { case invalidValue }
private func profileText(_ value: AnyCodable?) throws -> String? {
    guard let value, !(value.value is NSNull) else { return nil }
    guard let string = value.value as? String else { throw ProfileModelError.invalidValue }
    return string
}
private func profileJSON<T: Encodable>(_ value: T) throws -> AnyCodable {
    try JSONDecoder().decode(AnyCodable.self, from: JSONEncoder().encode(value))
}

// MARK: - Dietary Preferences

/// Dietary preferences and restrictions for the household
struct DietPreferences: Codable {
    var allergies: [String] = []
    var avoidIngredients: [String] = []
    var preferredCuisines: [String] = []
    var dietStyle: String?  // "omnivore", "vegetarian", "vegan", etc.

    enum CodingKeys: String, CodingKey {
        case allergies
        case avoidIngredients = "avoid_ingredients"
        case preferredCuisines = "preferred_cuisines"
        case dietStyle = "diet_style"
    }
}

// MARK: - Schedule Preferences

/// Schedule and routine preferences for bedtime and daily routines
struct SchedulePreferences: Codable {
    var weekdayBedtime: String?  // e.g., "19:00", "20:30"
    var weekendBedtime: String?
    var windDownMinutes: Int?  // Minutes before bedtime to start wind-down
    var targetRoutineMinutes: Int?  // Total minutes for bedtime routine
    var noScreensAfterMinutes: Int?  // Minutes before bedtime to stop screens

    enum CodingKeys: String, CodingKey {
        case weekdayBedtime = "weekday_bedtime"
        case weekendBedtime = "weekend_bedtime"
        case windDownMinutes = "wind_down_minutes"
        case targetRoutineMinutes = "target_routine_minutes"
        case noScreensAfterMinutes = "no_screens_after_minutes"
    }
}

// MARK: - User Profile DTO

/// Complete user profile from backend /v1/memory/profile endpoint
struct UserProfileDTO: Codable {
    var userId: Int
    var consentAI: Bool
    var consentAnalytics: Bool
    var contextRevision: String?
    var contextReviews: [String: Bool]?
    var contextWriteReceipt: ContextWriteReceipt?
    var household: HouseholdProfile?
    var pantry: [String: AnyCodable]?
    var schedule: [String: AnyCodable]?
    var preferences: [String: AnyCodable]?

    enum CodingKeys: String, CodingKey {
        case contextRevision = "context_revision"
        case contextReviews = "context_reviews"
        case contextWriteReceipt = "context_write_receipt"
        case userId = "user_id"
        case consentAI = "consent_ai"
        case consentAnalytics = "consent_analytics"
        case household
        case pantry
        case schedule
        case preferences
    }
}

// MARK: - Profile Update Request

/// Request payload for PATCH /v1/memory/profile
struct ProfileUpdateRequest: Codable {
    var household: HouseholdProfile?
    var pantry: [String: AnyCodable]?
    var schedule: [String: AnyCodable]?
    var preferences: [String: AnyCodable]?
    var consentAI: Bool?
    var consentAnalytics: Bool?
    var expectedContextRevision: String?
    var requestId: UUID?
    var reviewContext: [String]?

    enum CodingKeys: String, CodingKey {
        case expectedContextRevision = "expected_context_revision"
        case requestId = "request_id"
        case reviewContext = "review_context"
        case household
        case pantry
        case schedule
        case preferences
        case consentAI = "consent_ai"
        case consentAnalytics = "consent_analytics"
    }
}

struct ContextWriteReceipt: Codable {
    let requestId: String
    let appliedRevision: String
    let isCurrent: Bool
    enum CodingKeys: String, CodingKey {
        case requestId = "request_id"
        case appliedRevision = "applied_revision"
        case isCurrent = "is_current"
    }
}
