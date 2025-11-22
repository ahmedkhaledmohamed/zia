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
}
