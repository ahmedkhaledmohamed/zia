import Foundation

// MARK: - Response Models

/// Response from /v1/briefing/daily
struct DailyBriefingResponse: Codable {
    let text: String
    let briefingType: String
    let hasMealPlan: Bool
    let hasRoutine: Bool
    let hasChores: Bool
    let notification: NotificationContent

    struct NotificationContent: Codable {
        let title: String
        let body: String
    }

    enum CodingKeys: String, CodingKey {
        case text
        case briefingType = "briefing_type"
        case hasMealPlan = "has_meal_plan"
        case hasRoutine = "has_routine"
        case hasChores = "has_chores"
        case notification
    }
}

/// Quick notification text response from /v1/briefing/notification-text
struct NotificationTextResponse: Codable {
    let title: String
    let body: String
    let briefingType: String
    let hasContent: Bool

    enum CodingKeys: String, CodingKey {
        case title, body
        case briefingType = "briefing_type"
        case hasContent = "has_content"
    }
}

// MARK: - Briefing Client

/// Client for fetching daily briefings from the backend
@MainActor
final class BriefingClient: ObservableObject {
    @Published var isLoading = false
    @Published var latestBriefing: DailyBriefingResponse?
    @Published var error: String?

    private var jwt: String? { AppSession.shared.jwt }

    /// Load briefing from cache first, then refresh from network.
    /// Returns cached briefing for today if available, otherwise fetches fresh.
    func loadBriefingCached() async -> DailyBriefingResponse? {
        // Step 1: Return cached briefing for today
        if let cached = CacheManager.shared.cachedBriefing() {
            latestBriefing = cached
        }

        // Step 2: Refresh from network
        do {
            let fresh = try await fetchDailyBriefing()
            CacheManager.shared.updateBriefing(fresh)
            return fresh
        } catch {
            return latestBriefing
        }
    }

    /// Fetch full daily briefing with LLM synthesis
    func fetchDailyBriefing(timeOfDay: String? = nil) async throws -> DailyBriefingResponse {
        guard let jwt = jwt else {
            throw NSError(domain: "BriefingClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isLoading = true
        error = nil
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/briefing/daily")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        var body: [String: Any] = [:]
        if let time = timeOfDay {
            body["time_of_day"] = time
        }
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "BriefingClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode == 401 {
            throw NSError(domain: "BriefingClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Authentication failed"])
        }

        guard httpResponse.statusCode == 200 else {
            let errorText = String(data: data, encoding: .utf8) ?? "Unknown error"
            throw NSError(domain: "BriefingClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Request failed: \(errorText)"])
        }

        let decoder = JSONDecoder()
        let briefing = try decoder.decode(DailyBriefingResponse.self, from: data)
        latestBriefing = briefing
        return briefing
    }

    /// Fetch quick notification text (no LLM, faster)
    func fetchNotificationText(timeOfDay: String? = nil) async throws -> NotificationTextResponse {
        guard let jwt = jwt else {
            throw NSError(domain: "BriefingClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        var urlComponents = URLComponents(url: AppConfig.baseURL.appendingPathComponent("/v1/briefing/notification-text"), resolvingAgainstBaseURL: false)!
        if let time = timeOfDay {
            urlComponents.queryItems = [URLQueryItem(name: "time_of_day", value: time)]
        }

        var request = URLRequest(url: urlComponents.url!)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw NSError(domain: "BriefingClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Request failed"])
        }

        return try JSONDecoder().decode(NotificationTextResponse.self, from: data)
    }

    /// Clear the cached briefing
    func clearBriefing() {
        latestBriefing = nil
        error = nil
    }
}
