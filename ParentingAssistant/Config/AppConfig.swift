import Foundation

enum AppConfig {
    #if DEBUG
    // For local testing you may flip this to http://127.0.0.1:8000
    static var baseURL: URL = URL(string: "https://parenting-assistant-platform-39b47.ondigitalocean.app")!
    #else
    static var baseURL: URL = URL(string: "https://parenting-assistant-platform-39b47.ondigitalocean.app")!
    #endif

    static let sseAssistPath = "/v1/assist/stream"
    static let usersUpsertPath = "/v1/users/upsert"            // (kept for legacy ops if needed)
    static let householdsUpsertPath = "/v1/households/upsert"
    static let householdsGetPath = "/v1/households/by_user"

    // New in Step 10
    static let authApplePath = "/v1/auth/apple"
}
