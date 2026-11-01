import Foundation
import Combine

/// Client for account management operations
@MainActor
final class AccountClient: ObservableObject {
    private let memorySession: URLSession

    init(memorySession: URLSession = URLSession(configuration: .ephemeral)) {
        self.memorySession = memorySession
    }

    struct LearnedFact: Decodable, Identifiable {
        let id: Int
        let summary: String
    }

    private struct LearnedFactsResponse: Decodable {
        let facts: [LearnedFact]
    }

    enum MemoryError: LocalizedError {
        case signedOut, invalidResponse, unavailable

        var errorDescription: String? {
            switch self {
            case .signedOut: return "Please sign in again to manage saved observations."
            case .invalidResponse: return "Couldn't read your saved observations. Try again."
            case .unavailable: return "Couldn't reach your saved observations. Try again."
            }
        }
    }

    func learnedFacts(accountId: Int) async throws -> [LearnedFact] {
        let data = try await memoryRequest(path: "v1/profile/knowledge", method: "GET",
                                           accountId: accountId, accepted: [200])
        guard let response = try? JSONDecoder().decode(LearnedFactsResponse.self, from: data),
              Set(response.facts.map(\.id)).count == response.facts.count,
              response.facts.allSatisfy({ $0.id > 0 && !$0.summary.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }) else {
            throw MemoryError.invalidResponse
        }
        return response.facts
    }

    func forgetLearnedFact(_ id: Int, accountId: Int) async throws {
        guard id > 0 else { throw MemoryError.invalidResponse }
        // A fact already deleted by another request has reached the desired state.
        _ = try await memoryRequest(path: "v1/profile/knowledge/\(id)", method: "DELETE",
                                    accountId: accountId, accepted: [204, 404])
    }

    private func memoryRequest(path: String, method: String, accountId: Int,
                               accepted: Set<Int>) async throws -> Data {
        guard AppSession.shared.userId == accountId, let jwt = AppSession.shared.jwt else {
            throw MemoryError.signedOut
        }
        var request = URLRequest(url: AppConfig.baseURL.appendingPathComponent(path))
        request.httpMethod = method
        request.cachePolicy = .reloadIgnoringLocalCacheData
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("no-store", forHTTPHeaderField: "Cache-Control")
        let (data, response) = try await memorySession.data(for: request)
        guard !Task.isCancelled, AppSession.shared.userId == accountId else {
            throw CancellationError()
        }
        guard let http = response as? HTTPURLResponse else { throw MemoryError.invalidResponse }
        if http.statusCode == 401 { throw MemoryError.signedOut }
        guard accepted.contains(http.statusCode) else { throw MemoryError.unavailable }
        return data
    }

    struct DataSummary: Codable {
        let userId: Int
        let dataCounts: DataCounts
        let message: String

        enum CodingKeys: String, CodingKey {
            case userId = "user_id"
            case dataCounts = "data_counts"
            case message
        }

        struct DataCounts: Codable {
            let savedItems: Int
            let memories: Int
            let conversations: Int
            let aiRequests: Int

            enum CodingKeys: String, CodingKey {
                case savedItems = "saved_items"
                case memories
                case conversations
                case aiRequests = "ai_requests"
            }
        }
    }

    struct DeleteResponse: Codable {
        let success: Bool
        let message: String
    }

    /// Fetch summary of user's data before deletion
    func getDataSummary() async throws -> DataSummary {
        guard let jwt = AppSession.shared.jwt else {
            throw NSError(domain: "AccountClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        var request = URLRequest(url: AppConfig.baseURL.appendingPathComponent("/v1/account/data-summary"))
        request.httpMethod = "GET"
        request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "AccountClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        guard httpResponse.statusCode == 200 else {
            throw NSError(domain: "AccountClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to fetch data summary"])
        }

        let decoder = JSONDecoder()
        return try decoder.decode(DataSummary.self, from: data)
    }

    /// Permanently delete user account and all data
    func deleteAccount() async throws {
        guard let jwt = AppSession.shared.jwt else {
            throw NSError(domain: "AccountClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        var request = URLRequest(url: AppConfig.baseURL.appendingPathComponent("/v1/account/delete"))
        request.httpMethod = "DELETE"
        request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "AccountClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        guard httpResponse.statusCode == 200 else {
            let errorMessage = String(data: data, encoding: .utf8) ?? "Unknown error"
            throw NSError(domain: "AccountClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: errorMessage])
        }

        // Account deleted successfully - sign out locally
        AppSession.shared.signOut()
    }
}
