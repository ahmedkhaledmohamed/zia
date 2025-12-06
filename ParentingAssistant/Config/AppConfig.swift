import Foundation

enum AppConfig {
    // Default cloud API host
    private static let defaultHost = "https://parenting-assistant-platform-39b47.ondigitalocean.app"

    #if DEBUG
    private static let overrideKey = "apiHostOverride"
    #endif

    static var baseURL: URL {
        #if DEBUG
        // Only allow API host override in DEBUG builds
        if let s = UserDefaults.standard.string(forKey: overrideKey),
           let u = URL(string: s), !s.isEmpty { return u }
        #endif
        return URL(string: defaultHost)!
    }

    #if DEBUG
    static func setAPIHostOverride(_ value: String?) {
        if let value, !value.isEmpty {
            UserDefaults.standard.set(value, forKey: overrideKey)
        } else {
            UserDefaults.standard.removeObject(forKey: overrideKey)
        }
    }

    static func resetAPIHost() { setAPIHostOverride(nil) }
    #endif

    static let sseAssistPath = "/v1/assist/stream"
    static let usersUpsertPath = "/v1/users/upsert"
    static let householdsUpsertPath = "/v1/households/upsert"
    static let householdsGetPath = "/v1/households/me"  // Changed: now uses JWT auth, no user_id in path
    static let authApplePath = "/v1/auth/apple"
}
