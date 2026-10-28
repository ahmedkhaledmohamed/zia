import Foundation

// MARK: - Household Profile

/// Represents the household composition with adults and kids
struct HouseholdProfile: Codable {
    var adults: [Adult] = []
    var kids: [Kid] = []
    var notes: String?

    // Custom decoder to handle missing fields
    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.adults = try container.decodeIfPresent([Adult].self, forKey: .adults) ?? []
        self.kids = try container.decodeIfPresent([Kid].self, forKey: .kids) ?? []
        self.notes = try container.decodeIfPresent(String.self, forKey: .notes)
    }

    init(adults: [Adult] = [], kids: [Kid] = [], notes: String? = nil) {
        self.adults = adults
        self.kids = kids
        self.notes = notes
    }

    enum CodingKeys: String, CodingKey {
        case adults
        case kids
        case notes
    }
}

/// Adult member of the household
struct Adult: Codable, Identifiable {
    var id: UUID = UUID()
    var name: String
    var role: String  // "parent", "caregiver", etc.

    enum CodingKeys: String, CodingKey {
        case name
        case role
        // 'id' is omitted - client-side only for Identifiable
    }
}

/// Child member of the household
struct Kid: Codable, Identifiable {
    var id: UUID = UUID()
    var name: String
    var ageYears: Int
    var bedtime: String?

    enum CodingKeys: String, CodingKey {
        case name
        case ageYears = "age_years"
        case bedtime
    }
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
    var household: HouseholdProfile?
    var pantry: [String: AnyCodable]?
    var schedule: [String: AnyCodable]?
    var preferences: [String: AnyCodable]?

    enum CodingKeys: String, CodingKey {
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

    enum CodingKeys: String, CodingKey {
        case household
        case pantry
        case schedule
        case preferences
        case consentAI = "consent_ai"
        case consentAnalytics = "consent_analytics"
    }
}
