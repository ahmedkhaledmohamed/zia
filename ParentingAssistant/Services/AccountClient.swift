import Foundation

/// Client for account management operations
@MainActor
final class AccountClient: ObservableObject {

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
