import Foundation

enum AppConfig {
    /// Point to your local or deployed API. For iOS simulator, use Mac host IP if needed.
    static var baseURL: URL = URL(string: "http://localhost:8000")!
    static let sseAssistPath = "/v1/assist/stream"
    static let usersUpsertPath = "/v1/users/upsert"
    static let householdsUpsertPath = "/v1/households/upsert"
    static let householdsGetPath = "/v1/households/by_user"

    /// Set to true to bypass Sign in with Apple (for simulator testing without iCloud)
    static let useDevelopmentAuth = true
}
