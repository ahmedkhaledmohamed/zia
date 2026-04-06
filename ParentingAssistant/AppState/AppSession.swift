import Foundation
import Combine

@MainActor
final class AppSession: ObservableObject {
    @Published var isAuthenticated: Bool = false
    @Published var userId: Int?
    @Published var jwt: String?

    static let shared = AppSession()
    private init() {
        if let data = Keychain.get("jwt"), let token = String(data: data, encoding: .utf8) {
            self.jwt = token
            self.isAuthenticated = true
        }
        if let data = Keychain.get("userId"), let s = String(data: data, encoding: .utf8), let id = Int(s) {
            self.userId = id
        }
    }

    func signIn(userId: Int, jwt: String) {
        self.userId = userId
        self.jwt = jwt
        self.isAuthenticated = true
        _ = Keychain.set(Data("\(userId)".utf8), for: "userId")
        _ = Keychain.set(Data(jwt.utf8), for: "jwt")
        Analytics.identify(userId: userId)
        ErrorTracking.setUser(userId: userId)
        SubscriptionService.shared.identifyUser(userId)
    }

    func signOut() {
        Analytics.reset()
        ErrorTracking.clearUser()
        SubscriptionService.shared.logout()
        CacheManager.shared.clearAll()
        DeepLinkManager.shared.pendingDestination = nil
        self.userId = nil
        self.jwt = nil
        self.isAuthenticated = false
        Keychain.remove("userId")
        Keychain.remove("jwt")
    }

    #if DEBUG
    // DEBUG: Print current JWT token for testing
    func printAuthToken() {
        print("🔐 CURRENT AUTH TOKEN")
        print("═══════════════════════════════════════════════════════════")
        if let userId = self.userId {
            print("User ID: \(userId)")
        } else {
            print("User ID: Not authenticated")
        }
        if let jwt = self.jwt {
            print("JWT Token:")
            print(jwt)
            print("═══════════════════════════════════════════════════════════")
            print("To use with production tests, run:")
            print("export AUTH_TOKEN=\"\(jwt)\"")
            print("./test_production.sh production")
        } else {
            print("JWT Token: Not available (not signed in)")
        }
        print("═══════════════════════════════════════════════════════════")
    }
    #endif
}
