import Foundation

/// Feedback submission request
struct FeedbackRequest: Codable {
    let feedbackType: String      // "thumbs_up" or "thumbs_down"
    let targetType: String        // "artifact", "chat_response", "assist_response"
    let targetId: Int?
    let runId: Int?
    let intent: String?
    let reason: String?
    let reasonTags: [String]?
    let context: [String: String]?

    enum CodingKeys: String, CodingKey {
        case feedbackType = "feedback_type"
        case targetType = "target_type"
        case targetId = "target_id"
        case runId = "run_id"
        case intent
        case reason
        case reasonTags = "reason_tags"
        case context
    }
}

/// Feedback submission response
struct FeedbackSubmitResponse: Codable {
    let feedbackId: Int
    let message: String

    enum CodingKeys: String, CodingKey {
        case feedbackId = "feedback_id"
        case message
    }
}

/// Available reason tags for positive and negative feedback
struct ReasonTags: Codable {
    let positive: [String]
    let negative: [String]
}

/// Existing feedback on an artifact
struct ArtifactFeedbackResponse: Codable {
    let hasFeedback: Bool
    let feedback: FeedbackDetail?

    enum CodingKeys: String, CodingKey {
        case hasFeedback = "has_feedback"
        case feedback
    }

    struct FeedbackDetail: Codable {
        let id: Int
        let feedbackType: String
        let reason: String?
        let reasonTags: [String]?
        let createdAt: String?

        enum CodingKeys: String, CodingKey {
            case id
            case feedbackType = "feedback_type"
            case reason
            case reasonTags = "reason_tags"
            case createdAt = "created_at"
        }
    }
}

/// Client for submitting and retrieving feedback on AI-generated content
@MainActor
final class FeedbackClient: ObservableObject {
    @Published var isSubmitting = false
    @Published var reasonTags: ReasonTags?
    @Published var lastSubmittedFeedbackId: Int?

    private var jwt: String? { AppSession.shared.jwt }

    // MARK: - Submit Feedback

    /// Submit feedback on AI-generated content
    func submitFeedback(
        type: FeedbackType,
        targetType: TargetType,
        targetId: Int? = nil,
        runId: Int? = nil,
        intent: String? = nil,
        reason: String? = nil,
        reasonTags: [String]? = nil,
        responseSnippet: String? = nil
    ) async throws -> FeedbackSubmitResponse {
        guard let jwt = jwt else {
            throw NSError(domain: "FeedbackClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isSubmitting = true
        defer { isSubmitting = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/feedback/submit")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        var context: [String: String]? = nil
        if let snippet = responseSnippet {
            context = ["response_snippet": String(snippet.prefix(200))]
        }

        let body = FeedbackRequest(
            feedbackType: type.rawValue,
            targetType: targetType.rawValue,
            targetId: targetId,
            runId: runId,
            intent: intent,
            reason: reason,
            reasonTags: reasonTags,
            context: context
        )

        request.httpBody = try JSONEncoder().encode(body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw NSError(domain: "FeedbackClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to submit feedback"])
        }

        let result = try JSONDecoder().decode(FeedbackSubmitResponse.self, from: data)
        lastSubmittedFeedbackId = result.feedbackId
        return result
    }

    // MARK: - Get Reason Tags

    /// Fetch available reason tags for feedback
    func fetchReasonTags() async throws {
        guard let jwt = jwt else { return }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/feedback/reason-tags")
        var request = URLRequest(url: url)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            return
        }

        reasonTags = try JSONDecoder().decode(ReasonTags.self, from: data)
    }

    // MARK: - Check Artifact Feedback

    /// Check if feedback exists for an artifact
    func getFeedbackForArtifact(artifactId: Int) async throws -> ArtifactFeedbackResponse {
        guard let jwt = jwt else {
            throw NSError(domain: "FeedbackClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/feedback/artifact/\(artifactId)")
        var request = URLRequest(url: url)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw NSError(domain: "FeedbackClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to fetch feedback"])
        }

        return try JSONDecoder().decode(ArtifactFeedbackResponse.self, from: data)
    }

    // MARK: - Types

    enum FeedbackType: String {
        case thumbsUp = "thumbs_up"
        case thumbsDown = "thumbs_down"
    }

    enum TargetType: String {
        case artifact = "artifact"
        case chatResponse = "chat_response"
        case assistResponse = "assist_response"
    }
}
