import Foundation
import AuthenticationServices
import UIKit

struct AppleAuthIn: Codable { let id_token: String }
struct AuthOut: Codable { let user_id: Int; let jwt: String }

@MainActor
final class AuthService: NSObject, ObservableObject, ASAuthorizationControllerDelegate, ASAuthorizationControllerPresentationContextProviding {
    private var continuation: CheckedContinuation<(userId: Int, jwt: String), Error>?

    func signInWithApple() async throws -> (userId: Int, jwt: String) {
        print("[AuthService] signInWithApple() started")
        #if targetEnvironment(simulator)
        print("[AuthService] Running on simulator")
        #else
        print("[AuthService] Running on device")
        #endif
        return try await withCheckedThrowingContinuation { cont in
            self.continuation = cont
            let provider = ASAuthorizationAppleIDProvider()
            let request = provider.createRequest()
            request.requestedScopes = [.fullName, .email]
            let controller = ASAuthorizationController(authorizationRequests: [request])
            controller.delegate = self
            controller.presentationContextProvider = self
            print("[AuthService] Controller configured - delegate: \(controller.delegate != nil), presentationProvider: \(controller.presentationContextProvider != nil)")
            print("[AuthService] Calling controller.performRequests()")
            controller.performRequests()
            print("[AuthService] controller.performRequests() returned")
        }
    }

    func presentationAnchor(for controller: ASAuthorizationController) -> ASPresentationAnchor {
        print("[AuthService] presentationAnchor requested")
        guard let windowScene = UIApplication.shared.connectedScenes.first as? UIWindowScene,
              let window = windowScene.windows.first(where: { $0.isKeyWindow }) ?? windowScene.windows.first else {
            print("[AuthService] WARNING: Could not find key window, creating fallback")
            return UIWindow()
        }
        print("[AuthService] Returning window: \(window)")
        return window
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithAuthorization authorization: ASAuthorization) {
        print("[AuthService] didCompleteWithAuthorization called")
        Task {
            do {
                guard let credential = authorization.credential as? ASAuthorizationAppleIDCredential,
                      let tokenData = credential.identityToken,
                      let idToken = String(data: tokenData, encoding: .utf8) else {
                    print("[AuthService] Failed to get identity token")
                    throw NSError(domain: "auth", code: 100, userInfo: [NSLocalizedDescriptionKey: "Missing identity token"])
                }
                print("[AuthService] Got identity token, sending to backend")

                // Send the Apple identity token to backend for verification → returns (user_id, jwt)
                let url = AppConfig.baseURL.appendingPathComponent(AppConfig.authApplePath)
                var req = URLRequest(url: url)
                req.httpMethod = "POST"
                req.addValue("application/json", forHTTPHeaderField: "Content-Type")
                req.httpBody = try JSONEncoder().encode(AppleAuthIn(id_token: idToken))

                let (data, resp) = try await URLSession.shared.data(for: req)
                guard let http = resp as? HTTPURLResponse else {
                    print("[AuthService] No HTTP response")
                    throw NSError(domain: "auth", code: 101, userInfo: [NSLocalizedDescriptionKey: "No HTTP response"])
                }
                print("[AuthService] Got HTTP response: \(http.statusCode)")
                guard (200..<300).contains(http.statusCode) else {
                    let msg = String(data: data, encoding: .utf8) ?? "Auth failed"
                    print("[AuthService] Auth failed: \(msg)")
                    throw NSError(domain: "auth", code: http.statusCode, userInfo: [NSLocalizedDescriptionKey: msg])
                }

                let out = try JSONDecoder().decode(AuthOut.self, from: data)
                print("[AuthService] Successfully decoded AuthOut - userId: \(out.user_id)")
                continuation?.resume(returning: (userId: out.user_id, jwt: out.jwt))
                continuation = nil
            } catch {
                continuation?.resume(throwing: error)
                continuation = nil
            }
        }
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithError error: Error) {
        print("[AuthService] didCompleteWithError: \(error.localizedDescription)")
        continuation?.resume(throwing: error)
        continuation = nil
    }
}
