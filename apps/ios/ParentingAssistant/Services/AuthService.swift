import Foundation
import AuthenticationServices
import UIKit

struct AppleAuthIn: Codable { let id_token: String }
struct AuthOut: Codable { let user_id: Int; let jwt: String }

@MainActor
final class AuthService: NSObject, ObservableObject, ASAuthorizationControllerDelegate, ASAuthorizationControllerPresentationContextProviding {
    private var continuation: CheckedContinuation<(userId: Int, jwt: String), Error>?

    func signInWithApple() async throws -> (userId: Int, jwt: String) {
        return try await withCheckedThrowingContinuation { cont in
            self.continuation = cont
            let provider = ASAuthorizationAppleIDProvider()
            let request = provider.createRequest()
            request.requestedScopes = [.fullName, .email]
            let controller = ASAuthorizationController(authorizationRequests: [request])
            controller.delegate = self
            controller.presentationContextProvider = self
            controller.performRequests()
        }
    }

    func presentationAnchor(for controller: ASAuthorizationController) -> ASPresentationAnchor {
        guard let windowScene = UIApplication.shared.connectedScenes.first as? UIWindowScene,
              let window = windowScene.windows.first(where: { $0.isKeyWindow }) ?? windowScene.windows.first else {
            return UIWindow()
        }
        return window
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithAuthorization authorization: ASAuthorization) {
        Task {
            do {
                guard let credential = authorization.credential as? ASAuthorizationAppleIDCredential,
                      let tokenData = credential.identityToken,
                      let idToken = String(data: tokenData, encoding: .utf8) else {
                    throw NSError(domain: "auth", code: 100, userInfo: [NSLocalizedDescriptionKey: "Missing identity token"])
                }

                let url = AppConfig.baseURL.appendingPathComponent(AppConfig.authApplePath)
                var req = URLRequest(url: url)
                req.httpMethod = "POST"
                req.addValue("application/json", forHTTPHeaderField: "Content-Type")
                req.httpBody = try JSONEncoder().encode(AppleAuthIn(id_token: idToken))

                let (data, resp) = try await URLSession.shared.data(for: req)
                guard let http = resp as? HTTPURLResponse else {
                    throw NSError(domain: "auth", code: 101, userInfo: [NSLocalizedDescriptionKey: "No HTTP response"])
                }
                guard (200..<300).contains(http.statusCode) else {
                    let msg = String(data: data, encoding: .utf8) ?? "Auth failed"
                    throw NSError(domain: "auth", code: http.statusCode, userInfo: [NSLocalizedDescriptionKey: msg])
                }

                let out = try JSONDecoder().decode(AuthOut.self, from: data)

                #if DEBUG
                // DEBUG: Print JWT token for testing
                print("🔐 AUTH TOKEN RECEIVED")
                print("═══════════════════════════════════════════════════════════")
                print("User ID: \(out.user_id)")
                print("JWT Token:")
                print(out.jwt)
                print("═══════════════════════════════════════════════════════════")
                print("To use with production tests, run:")
                print("export AUTH_TOKEN=\"\(out.jwt)\"")
                print("./test_production.sh production")
                print("═══════════════════════════════════════════════════════════")
                #endif

                continuation?.resume(returning: (userId: out.user_id, jwt: out.jwt))
                continuation = nil
            } catch {
                continuation?.resume(throwing: error)
                continuation = nil
            }
        }
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithError error: Error) {
        continuation?.resume(throwing: error)
        continuation = nil
    }
}
