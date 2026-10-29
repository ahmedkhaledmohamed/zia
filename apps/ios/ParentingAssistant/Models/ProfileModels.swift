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

// Shared setup/editor rules. Only the selected task's fields are written.
enum HouseholdContextTask: String, Codable, Identifiable {
    case meals, routines, chores, all
    var id: String { rawValue }
    var needsFood: Bool { self == .meals || self == .all }
    var needsBedtime: Bool { self == .routines }
    var title: String {
        switch self {
        case .meals: "Meal planning details"
        case .routines: "Bedtime details"
        case .chores: "Household members"
        case .all: "Household details"
        }
    }
}

struct HouseholdContextChild: Identifiable {
    let id = UUID()
    var name: String
    var age: String
    var original: [String: AnyCodable]
}

struct HouseholdContextDraft {
    let contextTask: HouseholdContextTask
    var adultCount: Int
    var children: [HouseholdContextChild]
    var notes: String
    var allergies: [String] { didSet { exclusionsConfirmed = false } }
    var avoidIngredients: [String] { didSet { exclusionsConfirmed = false } }
    var exclusionsConfirmed = false
    var weekdayBedtime: String
    var weekendBedtime: String
    var setBedtime: Bool
    private let household: [String: AnyCodable]
    private let preferences: [String: AnyCodable]
    private let schedule: [String: AnyCodable]
    private let revision: String

    init(profile: UserProfileDTO, task: HouseholdContextTask) throws {
        guard let revision = profile.contextRevision, revision.count == 64 else { throw ProfileModelError.invalidValue }
        self.revision = revision
        contextTask = task
        let household = try profile.household.map(profileJSON)?.value as? [String: AnyCodable] ?? [:]
        self.household = household
        preferences = profile.preferences ?? [:]
        schedule = profile.schedule ?? [:]
        adultCount = profile.household?.adults.count ?? 1
        notes = profile.household?.notes ?? ""
        let kids = household["kids"]?.value as? [AnyCodable] ?? []
        children = kids.map { value in
            let raw = value.value as? [String: AnyCodable] ?? [:]
            let age = (raw["age_years"] ?? raw["age"])?.value
            return HouseholdContextChild(name: raw["name"]?.value as? String ?? "",
                age: age.map { String(describing: $0) } ?? "", original: raw)
        }
        let diet: [String: AnyCodable]
        if task.needsFood {
            if let raw = preferences["diet"], !(raw.value is NSNull), !(raw.value is [String: AnyCodable]) {
                throw ProfileModelError.invalidValue
            }
            diet = preferences["diet"]?.value as? [String: AnyCodable] ?? [:]
            allergies = try Self.strings(diet["allergies"], preferences["allergies"])
            avoidIngredients = try Self.strings(diet["avoid_ingredients"], preferences["avoid_ingredients"])
        } else { allergies = []; avoidIngredients = [] }
        let bedtime = schedule["bedtime"]?.value as? [String: AnyCodable] ?? [:]
        weekdayBedtime = bedtime["weekday"]?.value as? String ?? schedule["weekday_bedtime"]?.value as? String ?? ""
        weekendBedtime = bedtime["weekend"]?.value as? String ?? schedule["weekend_bedtime"]?.value as? String ?? ""
        setBedtime = task.needsBedtime
    }

    var keptAdultNames: [String] {
        (household["adults"]?.value as? [AnyCodable] ?? []).prefix(adultCount).compactMap {
            ($0.value as? [String: AnyCodable])?["name"]?.value as? String
        }.filter { !$0.isEmpty }
    }
    var removedAdultNames: [String] {
        (household["adults"]?.value as? [AnyCodable] ?? []).dropFirst(adultCount).compactMap {
            ($0.value as? [String: AnyCodable])?["name"]?.value as? String
        }.filter { !$0.isEmpty }
    }

    private static func strings(_ values: AnyCodable?...) throws -> [String] {
        var result: [String] = []
        for value in values {
            guard let value, !(value.value is NSNull) else { continue }
            let strings: [String]
            if let string = value.value as? String { strings = [string] } else if let array = value.value as? [AnyCodable] {
                strings = try array.map {
                    guard let string = $0.value as? String else { throw ProfileModelError.invalidValue }
                    return string
                }
            } else { throw ProfileModelError.invalidValue }
            for string in strings {
                let name = string.trimmingCharacters(in: .whitespacesAndNewlines)
                if !name.isEmpty && !result.contains(where: { $0.caseInsensitiveCompare(name) == .orderedSame }) { result.append(name) }
            }
        }
        return result
    }

    func patch(task: HouseholdContextTask, completeOnboarding: Bool, requestId: UUID) throws -> ProfileUpdateRequest {
        guard task == contextTask, (0...24).contains(adultCount), (1...24).contains(adultCount + children.count),
              !task.needsFood || exclusionsConfirmed else { throw ProfileModelError.invalidValue }
        var members = household
        if let adults = household["adults"]?.value as? [AnyCodable] {
            members["adults"] = AnyCodable((0..<adultCount).map { index in
                index < adults.count ? adults[index] : AnyCodable([String: AnyCodable]())
            })
        } else { members["adults"] = AnyCodable(adultCount) }
        members["kids"] = AnyCodable(try children.map { child in
            guard let age = Double(child.age.trimmingCharacters(in: .whitespaces).replacingOccurrences(of: ",", with: ".")), age.isFinite, (0...120).contains(age) else { throw ProfileModelError.invalidValue }
            var raw = child.original
            if !child.name.isEmpty || raw["name"] != nil { raw["name"] = AnyCodable(child.name.trimmingCharacters(in: .whitespacesAndNewlines)) }
            let old = (raw["age_years"] ?? raw["age"])?.value
            let originalAge = (old as? Double) ?? (old as? Int).map(Double.init)
            if originalAge != age {
                raw["age_years"] = AnyCodable(age)
                raw.removeValue(forKey: "age")
            }
            return AnyCodable(raw)
        })
        if members["children"] != nil { members["children"] = AnyCodable([AnyCodable]()) }
        if !notes.isEmpty || members["notes"] != nil { members["notes"] = AnyCodable(notes.isEmpty ? NSNull() : notes as Any) }
        var prefs: [String: AnyCodable] = [:]
        var reviewed: [String] = []
        if task.needsFood {
            var diet = preferences["diet"]?.value as? [String: AnyCodable] ?? [:]
            for key in ["preferred_cuisines", "diet_style"] where diet[key] == nil { diet[key] = preferences[key] }
            diet["allergies"] = AnyCodable(allergies.map(AnyCodable.init))
            diet["avoid_ingredients"] = AnyCodable(avoidIngredients.map(AnyCodable.init))
            prefs["diet"] = AnyCodable(diet)
            prefs["allergies"] = AnyCodable([AnyCodable]())
            prefs["avoid_ingredients"] = AnyCodable([AnyCodable]())
            reviewed.append("meals")
        }
        if completeOnboarding {
            prefs["onboarding_completed"] = AnyCodable(true)
            prefs["onboarding_version"] = AnyCodable(3)
        }
        var times: [String: AnyCodable]?
        if task.needsBedtime || (task == .all && setBedtime) {
            guard Self.validTime(weekdayBedtime), Self.validTime(weekendBedtime) else { throw ProfileModelError.invalidValue }
            var bedtime = schedule["bedtime"]?.value as? [String: AnyCodable] ?? [:]
            bedtime["weekday"] = AnyCodable(weekdayBedtime.trimmingCharacters(in: .whitespaces))
            bedtime["weekend"] = AnyCodable(weekendBedtime.trimmingCharacters(in: .whitespaces))
            times = ["bedtime": AnyCodable(bedtime), "weekday_bedtime": AnyCodable(weekdayBedtime), "weekend_bedtime": AnyCodable(weekendBedtime)]
            reviewed.append("routines")
        }
        return ProfileUpdateRequest(household: try JSONDecoder().decode(HouseholdProfile.self, from: JSONEncoder().encode(members)),
            schedule: times, preferences: prefs.isEmpty ? nil : prefs, expectedContextRevision: revision,
            requestId: requestId, reviewContext: reviewed)
    }

    static func validTime(_ value: String) -> Bool {
        for pattern in ["HH:mm", "h:mm a"] {
            let formatter = DateFormatter(); formatter.locale = Locale(identifier: "en_US_POSIX")
            formatter.dateFormat = pattern; formatter.isLenient = false
            if formatter.date(from: value.trimmingCharacters(in: .whitespaces).uppercased()) != nil { return true }
        }
        return false
    }
}

struct PendingHouseholdContextSave: Codable {
    let task: HouseholdContextTask
    let request: ProfileUpdateRequest
    var attempted = false
}
