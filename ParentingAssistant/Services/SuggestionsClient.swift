//
//  SuggestionsClient.swift
//  ParentingAssistant
//
//  Created for Step 45: Proactive Suggestions Engine
//  Enhanced for Step 3: Dismiss/Accept functionality
//

import Foundation

// MARK: - Suggestion Model

/// A proactive suggestion from the backend
struct Suggestion: Codable, Identifiable {
    let id: String  // Now comes from backend (format: type_YYYYMMDD)
    let type: String
    let title: String
    let description: String
    let icon: String
    let color: String
    let actionLabel: String
    let deepLink: String
    let priority: Int
    let context: [String: AnyCodable]

    enum CodingKeys: String, CodingKey {
        case id, type, title, description, icon, color, priority, context
        case actionLabel = "action_label"
        case deepLink = "deep_link"
    }
}

/// Response wrapper for suggestions list
struct SuggestionsResponse: Codable {
    let suggestions: [Suggestion]
    let count: Int
}

// MARK: - Suggestions Client

/// Client for fetching proactive suggestions from the backend
@MainActor
class SuggestionsClient: ObservableObject {
    @Published var suggestions: [Suggestion] = []
    @Published var isLoading = false
    @Published var error: String?

    private var lastFetchTime: Date?
    private let cacheExpirationSeconds: TimeInterval = 300 // 5 minutes

    /// Fetch suggestions using cache-first pattern.
    /// Shows CoreData cached suggestions immediately, then refreshes from backend.
    /// - Parameters:
    ///   - limit: Maximum number of suggestions (1-5)
    ///   - forceRefresh: Bypass cache and fetch fresh data
    func fetchSuggestions(limit: Int = 3, forceRefresh: Bool = false) async {
        // Step 1: Show cached suggestions immediately
        if suggestions.isEmpty {
            let cached = CacheManager.shared.cachedSuggestions()
            if !cached.isEmpty {
                suggestions = cached
            }
        }

        // Check in-memory cache expiration
        if !forceRefresh, let lastFetch = lastFetchTime {
            let elapsed = Date().timeIntervalSince(lastFetch)
            if elapsed < cacheExpirationSeconds && !suggestions.isEmpty {
                return
            }
        }

        isLoading = true
        error = nil

        do {
            let fetched = try await getSuggestions(limit: limit)
            self.suggestions = fetched
            self.lastFetchTime = Date()
            CacheManager.shared.updateSuggestions(fetched)
        } catch {
            self.error = error.localizedDescription
            print("Failed to fetch suggestions: \(error)")
        }

        isLoading = false
    }

    /// Get suggestions from the API
    private func getSuggestions(limit: Int) async throws -> [Suggestion] {
        guard AppSession.shared.userId != nil else {
            throw NSError(domain: "SuggestionsClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "User not authenticated"])
        }

        let jwt = AppSession.shared.jwt

        let url = AppConfig.baseURL.appendingPathComponent("/v1/suggestions")
        var components = URLComponents(url: url, resolvingAgainstBaseURL: false)

        // Add query parameters
        var queryItems: [URLQueryItem] = [
            URLQueryItem(name: "limit", value: String(limit))
        ]

        // Add timezone if available
        let timezone = TimeZone.current.identifier
        queryItems.append(URLQueryItem(name: "timezone", value: timezone))

        components?.queryItems = queryItems

        guard let finalURL = components?.url else {
            throw NSError(domain: "SuggestionsClient", code: 400,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid URL"])
        }

        var request = URLRequest(url: finalURL)
        request.httpMethod = "GET"
        request.addValue("application/json", forHTTPHeaderField: "Accept")
        if let jwt = jwt {
            request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        }

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "SuggestionsClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode == 401 {
            throw NSError(domain: "SuggestionsClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Authentication required"])
        }

        if httpResponse.statusCode >= 400 {
            throw NSError(domain: "SuggestionsClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "HTTP \(httpResponse.statusCode)"])
        }

        let suggestionsResponse = try JSONDecoder().decode(SuggestionsResponse.self, from: data)
        return suggestionsResponse.suggestions
    }

    /// Clear cached suggestions
    func clearCache() {
        suggestions = []
        lastFetchTime = nil
    }

    // MARK: - Dismiss/Accept (Step 3)

    /// Dismiss a suggestion so it won't be shown again for 7 days
    func dismiss(suggestionId: String) async throws {
        guard AppSession.shared.userId != nil else {
            throw NSError(domain: "SuggestionsClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "User not authenticated"])
        }

        let jwt = AppSession.shared.jwt
        let url = AppConfig.baseURL.appendingPathComponent("/v1/suggestions/dismiss")

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.addValue("application/json", forHTTPHeaderField: "Content-Type")
        request.addValue("application/json", forHTTPHeaderField: "Accept")
        if let jwt = jwt {
            request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        }

        let body = ["suggestion_id": suggestionId]
        request.httpBody = try JSONEncoder().encode(body)

        let (_, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "SuggestionsClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode >= 400 {
            throw NSError(domain: "SuggestionsClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "HTTP \(httpResponse.statusCode)"])
        }

        // Note: Local removal is handled by the caller with animation
    }

    /// Accept a suggestion (for analytics tracking)
    func accept(suggestionId: String) async throws {
        guard AppSession.shared.userId != nil else {
            throw NSError(domain: "SuggestionsClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "User not authenticated"])
        }

        let jwt = AppSession.shared.jwt
        let url = AppConfig.baseURL.appendingPathComponent("/v1/suggestions/\(suggestionId)/accept")

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.addValue("application/json", forHTTPHeaderField: "Content-Type")
        request.addValue("application/json", forHTTPHeaderField: "Accept")
        if let jwt = jwt {
            request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        }

        // Empty body for accept
        request.httpBody = "{}".data(using: .utf8)

        let (_, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "SuggestionsClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode >= 400 {
            throw NSError(domain: "SuggestionsClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "HTTP \(httpResponse.statusCode)"])
        }

        // Remove from local list after acceptance
        suggestions.removeAll { $0.id == suggestionId }
    }
}

// MARK: - Suggestion Extensions

extension Suggestion {
    /// Get SwiftUI Color from hex string
    var swiftUIColor: String {
        // Return the hex string for use with Color(hex:)
        color
    }

    /// Get the prompt from context if available
    var prompt: String? {
        if let promptValue = context["prompt"] {
            return promptValue.value as? String
        }
        return nil
    }

    /// Get the mode from deep link
    var mode: String? {
        switch deepLink {
        case "meals":
            return "meals"
        case "routines":
            return "routines"
        case "chores":
            return "chores"
        case "groceries":
            return "groceries"
        case "chat":
            return nil // Chat uses the prompt directly
        default:
            return nil
        }
    }
}
