import Foundation

enum AppConfig {
    // Default cloud API host (same for DEBUG/RELEASE unless override set)
    private static let defaultHost = "https://parenting-assistant-platform-39b47.ondigitalocean.app"
    private static let overrideKey = "apiHostOverride"

    static var baseURL: URL {
        if let s = UserDefaults.standard.string(forKey: overrideKey),
           let u = URL(string: s), !s.isEmpty { return u }
        return URL(string: defaultHost)!
    }

    static func setAPIHostOverride(_ value: String?) {
        if let value, !value.isEmpty {
            UserDefaults.standard.set(value, forKey: overrideKey)
        } else {
            UserDefaults.standard.removeObject(forKey: overrideKey)
        }
    }

    static func resetAPIHost() { setAPIHostOverride(nil) }

    static let sseAssistPath = "/v1/assist/stream"
    static let usersUpsertPath = "/v1/users/upsert"
    static let householdsUpsertPath = "/v1/households/upsert"
    static let householdsGetPath = "/v1/households/by_user"
    static let authApplePath = "/v1/auth/apple"
}
