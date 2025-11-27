import Foundation

// Note: Pantry models need to be added to Xcode project
// Temporary inline definitions for compilation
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
}

struct Pantry: Codable {
    var items: [PantryItem]
    var lastUpdated: Date?

    enum CodingKeys: String, CodingKey {
        case items
        case lastUpdated = "last_updated"
    }

    func toServerFormat() -> [String: Any] {
        var result: [String: Any] = ["items": items.map { item in
            var dict: [String: Any] = ["name": item.name]
            if let quantity = item.quantity { dict["quantity"] = quantity }
            if let unit = item.unit { dict["unit"] = unit }
            return dict
        }]
        if let date = lastUpdated {
            let formatter = ISO8601DateFormatter()
            result["last_updated"] = formatter.string(from: date)
        }
        return result
    }

    static func fromServerFormat(_ dict: [String: Any]) -> Pantry {
        var pantry = Pantry(items: [], lastUpdated: nil)
        if let itemsArray = dict["items"] as? [[String: Any]] {
            pantry.items = itemsArray.compactMap { itemDict in
                guard let name = itemDict["name"] as? String else { return nil }
                return PantryItem(
                    name: name,
                    quantity: itemDict["quantity"] as? Double,
                    unit: itemDict["unit"] as? String
                )
            }
        }
        if let lastUpdatedString = dict["last_updated"] as? String {
            pantry.lastUpdated = ISO8601DateFormatter().date(from: lastUpdatedString)
        }
        return pantry
    }
}

/// Client for interacting with the /v1/memory/profile endpoints
@MainActor
final class ProfileClient: ObservableObject {
    // Always read from AppSession dynamically to get current auth state
    private var jwt: String? {
        AppSession.shared.jwt
    }

    private var userId: Int? {
        AppSession.shared.userId
    }

    // MARK: - Fetch Profile

    /// Fetch the user's complete profile from backend
    /// - Returns: UserProfileDTO with household, preferences, and consent flags
    /// - Throws: Error if fetch fails or user not authenticated
    func fetchProfile() async throws -> UserProfileDTO {
        guard userId != nil else {
            throw NSError(domain: "ProfileClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "GET"
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(UserProfileDTO.self, from: data)
    }

    // MARK: - Update Household

    /// Update the user's household profile (partial update)
    /// - Parameter household: Updated household data
    /// - Returns: Updated UserProfileDTO
    /// - Throws: Error if update fails
    func updateHousehold(_ household: HouseholdProfile) async throws -> UserProfileDTO {
        guard userId != nil else {
            throw NSError(domain: "ProfileClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let request = ProfileUpdateRequest(household: household)

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "PATCH",
            body: request
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(UserProfileDTO.self, from: data)
    }

    // MARK: - Update Preferences (Generic)

    /// Update arbitrary preferences in the profile
    /// - Parameters:
    ///   - preferences: Key-value preferences to update
    /// - Returns: Updated UserProfileDTO
    /// - Throws: Error if update fails
    func updatePreferences(_ preferences: [String: AnyCodable]) async throws -> UserProfileDTO {
        guard userId != nil else {
            throw NSError(domain: "ProfileClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let request = ProfileUpdateRequest(preferences: preferences)

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "PATCH",
            body: request
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(UserProfileDTO.self, from: data)
    }

    // MARK: - Update Consent

    /// Update user consent flags for AI personalization and analytics
    /// - Parameters:
    ///   - consentAI: Consent to AI personalization
    ///   - consentAnalytics: Consent to analytics tracking
    /// - Returns: Updated UserProfileDTO
    /// - Throws: Error if update fails
    func updateConsent(consentAI: Bool? = nil, consentAnalytics: Bool? = nil) async throws -> UserProfileDTO {
        guard userId != nil else {
            throw NSError(domain: "ProfileClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let request = ProfileUpdateRequest(
            consentAI: consentAI,
            consentAnalytics: consentAnalytics
        )

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "PATCH",
            body: request
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(UserProfileDTO.self, from: data)
    }

    // MARK: - Pantry Management

    /// Fetch the user's pantry from the profile
    /// - Returns: Pantry object with items and last updated time
    /// - Throws: Error if fetch fails or user not authenticated
    func fetchPantry() async throws -> Pantry {
        let profile = try await fetchProfile()

        // Convert from server format if pantry exists
        if let pantryData = profile.pantry {
            return Pantry.fromServerFormat(pantryData)
        } else {
            // Return empty pantry if none exists
            return Pantry(items: [], lastUpdated: nil)
        }
    }

    /// Update the user's pantry in the profile
    /// - Parameter pantry: Updated pantry with items
    /// - Returns: Updated Pantry object
    /// - Throws: Error if update fails or user not authenticated
    func updatePantry(_ pantry: Pantry) async throws -> Pantry {
        guard userId != nil else {
            throw NSError(domain: "ProfileClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        // Convert pantry to server format
        let pantryServerData = pantry.toServerFormat()

        // Convert to AnyCodable
        var pantryData: [String: AnyCodable] = [:]
        for (key, value) in pantryServerData {
            pantryData[key] = AnyCodable(value)
        }

        // Create update request with pantry field
        let request = ProfileUpdateRequest(pantry: pantryData)

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "PATCH",
            body: request
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        let updatedProfile = try decoder.decode(UserProfileDTO.self, from: data)

        // Convert back from server format
        if let updatedPantryData = updatedProfile.pantry {
            return Pantry.fromServerFormat(updatedPantryData)
        } else {
            return Pantry(items: [], lastUpdated: nil)
        }
    }
}
