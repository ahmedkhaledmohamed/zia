import Foundation

/// Client for interacting with the /v1/conversations endpoints
@MainActor
final class ConversationClient: ObservableObject {
    // Always read from AppSession dynamically to get current auth state
    private var jwt: String? {
        AppSession.shared.jwt
    }

    private var userId: Int? {
        AppSession.shared.userId
    }

    // MARK: - Get Active Conversation

    /// Get or create the user's active conversation
    /// Returns the most recent active conversation, or creates a new one
    /// if none exists or the last one is stale (>2 hours since last message).
    /// - Returns: The active conversation
    /// - Throws: Error if fetch fails
    func getActiveConversation() async throws -> Conversation {
        guard userId != nil else {
            throw NSError(domain: "ConversationClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/conversations/active",
            method: "GET"
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ConversationClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode(Conversation.self, from: data)
    }

    // MARK: - Create New Conversation

    /// Create a new conversation, archiving any existing active one
    /// Use this when the user explicitly wants to start a fresh conversation.
    /// - Returns: The new conversation
    /// - Throws: Error if creation fails
    func createNewConversation() async throws -> Conversation {
        guard userId != nil else {
            throw NSError(domain: "ConversationClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/conversations/new",
            method: "POST"
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ConversationClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode(Conversation.self, from: data)
    }

    // MARK: - List Conversations

    /// List user's conversations
    /// - Parameters:
    ///   - status: Optional filter by status (active/archived)
    ///   - limit: Maximum number of conversations to return (default 20)
    ///   - offset: Pagination offset (default 0)
    /// - Returns: Array of conversations ordered by last message date (newest first)
    /// - Throws: Error if fetch fails
    func listConversations(
        status: ConversationStatus? = nil,
        limit: Int = 20,
        offset: Int = 0
    ) async throws -> [Conversation] {
        guard userId != nil else {
            throw NSError(domain: "ConversationClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        var path = "/v1/conversations/?limit=\(limit)&offset=\(offset)"
        if let status = status {
            path += "&status=\(status.rawValue)"
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(path: path, method: "GET")

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ConversationClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode([Conversation].self, from: data)
    }

    // MARK: - Get Conversation

    /// Get a specific conversation by ID
    /// - Parameter id: ID of the conversation
    /// - Returns: The conversation if found
    /// - Throws: Error if fetch fails or conversation not found
    func getConversation(id: Int) async throws -> Conversation {
        guard userId != nil else {
            throw NSError(domain: "ConversationClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/conversations/\(id)",
            method: "GET"
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ConversationClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode(Conversation.self, from: data)
    }

    // MARK: - Get Messages

    /// Get messages from a conversation
    /// - Parameters:
    ///   - conversationId: ID of the conversation
    ///   - limit: Maximum number of messages to return (default 50)
    ///   - beforeId: Return messages before this ID (for pagination)
    /// - Returns: Array of messages in chronological order
    /// - Throws: Error if fetch fails
    func getMessages(
        conversationId: Int,
        limit: Int = 50,
        beforeId: Int? = nil
    ) async throws -> [ConversationMessage] {
        guard userId != nil else {
            throw NSError(domain: "ConversationClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        var path = "/v1/conversations/\(conversationId)/messages?limit=\(limit)"
        if let beforeId = beforeId {
            path += "&before_id=\(beforeId)"
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(path: path, method: "GET")

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ConversationClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try decoder.decode([ConversationMessage].self, from: data)
    }

    // MARK: - Archive Conversation

    /// Archive a conversation
    /// - Parameter id: ID of the conversation to archive
    /// - Throws: Error if archive fails
    func archiveConversation(id: Int) async throws {
        guard userId != nil else {
            throw NSError(domain: "ConversationClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/conversations/\(id)/archive",
            method: "POST"
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ConversationClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)
    }

    // MARK: - Delete Conversation

    /// Delete a conversation and all its messages
    /// - Parameter id: ID of the conversation to delete
    /// - Throws: Error if deletion fails
    func deleteConversation(id: Int) async throws {
        guard userId != nil else {
            throw NSError(domain: "ConversationClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let apiClient = APIClient(jwt: jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/conversations/\(id)",
            method: "DELETE"
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ConversationClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)
    }
}
