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
        print("[AppSession] signIn called with userId: \(userId)")
        self.userId = userId
        self.jwt = jwt
        self.isAuthenticated = true
        Keychain.set(Data("\(userId)".utf8), for: "userId")
        Keychain.set(Data(jwt.utf8), for: "jwt")
        print("[AppSession] After signIn - isAuthenticated: \(isAuthenticated), userId: \(String(describing: userId))")
    }

    func signOut() {
        self.userId = nil
        self.jwt = nil
        self.isAuthenticated = false
        Keychain.remove("userId")
        Keychain.remove("jwt")
    }
}
