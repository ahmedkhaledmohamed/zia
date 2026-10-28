import Foundation

// MARK: - Response Models

/// Weekly statistics from the backend
struct WeeklyStats: Codable {
    let routinesCompleted: Int
    let routinesTotal: Int
    let avgBedtime: String?
    let streakDays: Int
    let mealsPlanned: Int
    let mealsThisWeek: [String]
    let groceryTrips: Int
    let choresCompleted: Int
    let choresTotal: Int

    enum CodingKeys: String, CodingKey {
        case routinesCompleted = "routines_completed"
        case routinesTotal = "routines_total"
        case avgBedtime = "avg_bedtime"
        case streakDays = "streak_days"
        case mealsPlanned = "meals_planned"
        case mealsThisWeek = "meals_this_week"
        case groceryTrips = "grocery_trips"
        case choresCompleted = "chores_completed"
        case choresTotal = "chores_total"
    }

    /// Routine completion percentage
    var routineCompletionPercent: Double {
        guard routinesTotal > 0 else { return 0 }
        return Double(routinesCompleted) / Double(routinesTotal) * 100
    }

    /// Whether user had a productive week
    var hadProductiveWeek: Bool {
        return routinesCompleted >= 3 || mealsPlanned >= 1
    }
}

/// Full weekly review response
struct WeeklyReviewResponse: Codable {
    let text: String
    let stats: WeeklyStats
    let weekStart: String
    let weekEnd: String
    let generatedAt: String

    enum CodingKeys: String, CodingKey {
        case text, stats
        case weekStart = "week_start"
        case weekEnd = "week_end"
        case generatedAt = "generated_at"
    }

    /// Formatted date range string
    var dateRangeFormatted: String {
        let isoFormatter = ISO8601DateFormatter()
        isoFormatter.formatOptions = [.withInternetDateTime, .withFractionalSeconds]

        // Try with fractional seconds first, then without
        var start: Date?
        var end: Date?

        start = isoFormatter.date(from: weekStart)
        end = isoFormatter.date(from: weekEnd)

        if start == nil {
            isoFormatter.formatOptions = [.withInternetDateTime]
            start = isoFormatter.date(from: weekStart)
            end = isoFormatter.date(from: weekEnd)
        }

        guard let startDate = start, let endDate = end else {
            return "This Week"
        }

        let displayFormatter = DateFormatter()
        displayFormatter.dateFormat = "MMM d"

        return "\(displayFormatter.string(from: startDate)) - \(displayFormatter.string(from: endDate))"
    }
}

// MARK: - Weekly Review Client

/// Client for fetching weekly reviews from the backend
@MainActor
final class WeeklyReviewClient: ObservableObject {
    @Published var review: WeeklyReviewResponse?
    @Published var stats: WeeklyStats?
    @Published var isLoading = false
    @Published var error: String?

    private var jwt: String? { AppSession.shared.jwt }

    /// Fetch the weekly review with AI-generated summary
    func fetchWeeklyReview() async throws {
        guard let jwt = jwt else {
            throw NSError(domain: "WeeklyReviewClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isLoading = true
        error = nil
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/review/weekly")
        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "WeeklyReviewClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode == 401 {
            throw NSError(domain: "WeeklyReviewClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Authentication failed"])
        }

        guard httpResponse.statusCode == 200 else {
            let errorText = String(data: data, encoding: .utf8) ?? "Unknown error"
            self.error = "Failed to load review"
            throw NSError(domain: "WeeklyReviewClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Request failed: \(errorText)"])
        }

        let decoder = JSONDecoder()
        let reviewResponse = try decoder.decode(WeeklyReviewResponse.self, from: data)
        self.review = reviewResponse
        self.stats = reviewResponse.stats
    }

    /// Fetch just the stats (faster, no LLM call)
    func fetchWeeklyStats() async throws {
        guard let jwt = jwt else {
            throw NSError(domain: "WeeklyReviewClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isLoading = true
        error = nil
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/review/weekly/stats")
        var request = URLRequest(url: url)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            self.error = "Failed to load stats"
            throw NSError(domain: "WeeklyReviewClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Request failed"])
        }

        let statsResponse = try JSONDecoder().decode(WeeklyStats.self, from: data)
        self.stats = statsResponse
    }

    /// Generate a fresh review with optional focus
    func generateReview(focus: String? = nil) async throws {
        guard let jwt = jwt else {
            throw NSError(domain: "WeeklyReviewClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isLoading = true
        error = nil
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/review/weekly/generate")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        var body: [String: Any] = [:]
        if let focus = focus {
            body["focus"] = focus
        }
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "WeeklyReviewClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        guard httpResponse.statusCode == 200 else {
            let errorText = String(data: data, encoding: .utf8) ?? "Unknown error"
            self.error = "Failed to generate review"
            throw NSError(domain: "WeeklyReviewClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Request failed: \(errorText)"])
        }

        let reviewResponse = try JSONDecoder().decode(WeeklyReviewResponse.self, from: data)
        self.review = reviewResponse
        self.stats = reviewResponse.stats
    }

    /// Clear the cached review
    func clearReview() {
        review = nil
        stats = nil
        error = nil
    }
}
