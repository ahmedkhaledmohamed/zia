import Foundation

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
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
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
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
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
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode(UserProfileDTO.self, from: data)
    }

    // MARK: - Sync Timezone

    /// Sync the user's device timezone to the backend profile for time-aware context
    /// - Returns: Updated UserProfileDTO
    /// - Throws: Error if update fails
    func syncTimezone() async throws -> UserProfileDTO {
        let profile = try await fetchProfile()
        if let saved = profile.preferences?["timezone"] {
            guard let timezone = saved.value as? String, TimeZone(identifier: timezone) != nil else {
                throw NSError(domain: "ProfileClient", code: 422,
                    userInfo: [NSLocalizedDescriptionKey: "Review the household timezone before changing dinner dates."])
            }
            return profile
        }
        return try await updatePreferences(["timezone": AnyCodable(TimeZone.current.identifier)])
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
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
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
            // Convert from AnyCodable to regular dictionary
            var pantryDict: [String: Any] = [:]
            for (key, value) in pantryData {
                pantryDict[key] = value.value
            }
            return Pantry.fromServerFormat(pantryDict)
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
        #if DEBUG
        print("ProfileClient: Updating pantry with \(pantry.items.count) items")
        print("ProfileClient: Server data being sent: \(pantryServerData)")
        #endif

        // Create a proper dictionary structure for pantry
        var pantryData: [String: AnyCodable] = [:]

        // Handle items specially to ensure they're encoded as objects
        if let items = pantryServerData["items"] as? [[String: Any]] {
            let itemsAnyCodable = items.map { itemDict -> AnyCodable in
                // Convert each item dictionary to AnyCodable
                var item: [String: AnyCodable] = [:]
                for (key, value) in itemDict {
                    item[key] = AnyCodable(value)
                }
                return AnyCodable(item)
            }
            pantryData["items"] = AnyCodable(itemsAnyCodable)
        }

        // Add last_updated if present
        if let lastUpdated = pantryServerData["last_updated"] {
            pantryData["last_updated"] = AnyCodable(lastUpdated)
        }

        // Create update request with pantry field
        let request = ProfileUpdateRequest(pantry: pantryData)

        #if DEBUG
        // Debug: Log the JSON being sent
        if let jsonData = try? JSONEncoder().encode(request),
           let jsonString = String(data: jsonData, encoding: .utf8) {
            print("ProfileClient: JSON being sent to server: \(jsonString)")
        }
        #endif

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "PATCH",
            body: request
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        #if DEBUG
        // Debug: Log raw response for pantry update
        if let responseString = String(data: data, encoding: .utf8) {
            print("ProfileClient: Raw server response: \(responseString)")
        }
        #endif

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        let updatedProfile = try decoder.decode(UserProfileDTO.self, from: data)

        // Convert back from server format
        if let updatedPantryData = updatedProfile.pantry {
            #if DEBUG
            print("ProfileClient: Raw pantry data from server: \(updatedPantryData)")
            #endif

            // Convert from AnyCodable to regular dictionary
            var pantryDict: [String: Any] = [:]
            for (key, value) in updatedPantryData {
                pantryDict[key] = value.value
            }

            #if DEBUG
            print("ProfileClient: Converted pantry dict: \(pantryDict)")
            #endif
            let updatedPantry = Pantry.fromServerFormat(pantryDict)
            #if DEBUG
            print("ProfileClient: Received updated pantry with \(updatedPantry.items.count) items")
            #endif
            return updatedPantry
        } else {
            #if DEBUG
            print("ProfileClient: No pantry data in response")
            #endif
            return Pantry(items: [], lastUpdated: nil)
        }
    }
}
