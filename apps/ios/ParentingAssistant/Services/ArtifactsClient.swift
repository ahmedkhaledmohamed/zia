import Foundation

/// Client for interacting with the /v1/artifacts endpoints.
/// Uses cache-first pattern: loads from CoreData immediately, then refreshes from network.
@MainActor
final class ArtifactsClient: ObservableObject {
    // Always read from AppSession dynamically to get current auth state
    private var jwt: String? {
        AppSession.shared.jwt
    }

    private var userId: Int? {
        AppSession.shared.userId
    }

    // MARK: - Cache-First Loading

    /// Load artifacts using cache-first pattern.
    /// Returns cached data immediately, then refreshes from network in background.
    func loadArtifactsCached(type: ArtifactType? = nil) async -> [Artifact] {
        // Step 1: Return cached data immediately
        let cached = CacheManager.shared.cachedArtifacts(type: type)

        // Step 2: Refresh from network
        do {
            let fresh = try await listArtifacts(type: type)
            CacheManager.shared.updateArtifacts(fresh)
            return fresh
        } catch {
            // Network failed — cached data is still valid
            return cached
        }
    }

    // MARK: - Save Artifact

    /// Save a new AI artifact (meal plan or bedtime routine)
    /// - Parameters:
    ///   - type: Type of artifact (meal_plan or bedtime_routine)
    ///   - title: Human-readable title
    ///   - payload: Artifact data as JSON dictionary
    /// - Returns: The saved artifact with server-generated ID
    /// - Throws: Error if save fails
    func saveArtifact(
        type: ArtifactType,
        title: String,
        payload: [String: AnyCodable],
        requestId: UUID? = nil
    ) async throws -> Artifact {
        guard userId != nil else {
            throw NSError(domain: "ArtifactsClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let request = ArtifactCreateRequest(
            artifactType: type,
            title: title,
            payload: payload,
            requestId: requestId
        )

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/artifacts",
            method: "POST",
            body: request
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ArtifactsClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode(Artifact.self, from: data)
    }

    // MARK: - List Artifacts

    /// List saved artifacts for the authenticated user
    /// - Parameters:
    ///   - type: Optional filter by artifact type
    ///   - limit: Maximum number of artifacts to return (default 50)
    /// - Returns: Array of artifacts ordered by creation date (newest first)
    /// - Throws: Error if fetch fails
    func listArtifacts(
        type: ArtifactType? = nil,
        limit: Int = 50
    ) async throws -> [Artifact] {
        guard userId != nil else {
            throw NSError(domain: "ArtifactsClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        var path = "/v1/artifacts?limit=\(limit)"
        if let type = type {
            path += "&artifact_type=\(type.rawValue)"
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(path: path, method: "GET")

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ArtifactsClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode([Artifact].self, from: data)
    }

    // MARK: - Get Single Artifact

    /// Get a specific artifact by ID
    /// - Parameter id: ID of the artifact
    /// - Returns: The artifact if found and authorized
    /// - Throws: Error if fetch fails or artifact not found
    func getArtifact(id: Int) async throws -> Artifact {
        guard userId != nil else {
            throw NSError(domain: "ArtifactsClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/artifacts/\(id)",
            method: "GET"
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ArtifactsClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode(Artifact.self, from: data)
    }

    // MARK: - Delete Artifact

    /// Delete a specific artifact by ID for the authenticated user.
    /// - Parameter id: ID of the artifact to delete
    /// - Throws: Error if not authenticated or deletion fails
    func deleteArtifact(id: Int) async throws {
        guard userId != nil else {
            throw NSError(
                domain: "ArtifactsClient",
                code: 401,
                userInfo: [NSLocalizedDescriptionKey: "Not authenticated"]
            )
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/artifacts/\(id)",
            method: "DELETE"
        )

        let (_, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(
                domain: "ArtifactsClient",
                code: 500,
                userInfo: [NSLocalizedDescriptionKey: "Invalid response"]
            )
        }

        // Treat 204 as success; other codes go through the shared handler
        try APIClient.handleHTTP(httpResponse, data: Data())
    }
}
