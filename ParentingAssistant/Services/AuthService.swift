import Foundation
import AuthenticationServices

struct UpsertUserIn: Codable { let apple_sub: String }
struct UserOut: Codable { let id: Int; let apple_sub: String }

@MainActor
final class AuthService: NSObject, ASAuthorizationControllerDelegate, ASAuthorizationControllerPresentationContextProviding {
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
        return UIApplication.shared.connectedScenes
            .compactMap { $0 as? UIWindowScene }
            .first?.keyWindow ?? UIWindow()
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithAuthorization authorization: ASAuthorization) {
        Task {
            do {
                guard let credential = authorization.credential as? ASAuthorizationAppleIDCredential,
                      let user = credential.user as String? else {
                    throw NSError(domain: "auth", code: 1, userInfo: [NSLocalizedDescriptionKey: "Missing Apple credential"])
                }

                // In a real app, send identityToken to backend for verification.
                let appleSub = user
                // Upsert user on backend
                let input = UpsertUserIn(apple_sub: appleSub)
                let url = AppConfig.baseURL.appendingPathComponent(AppConfig.usersUpsertPath)
                var req = URLRequest(url: url)
                req.httpMethod = "POST"
                req.addValue("application/json", forHTTPHeaderField: "Content-Type")
                req.httpBody = try JSONEncoder().encode(input)
                let (data, resp) = try await URLSession.shared.data(for: req)
                guard (resp as? HTTPURLResponse)?.statusCode == 200 else {
                    throw NSError(domain: "auth", code: 2, userInfo: [NSLocalizedDescriptionKey: "Upsert failed"])
                }
                let u = try JSONDecoder().decode(UserOut.self, from: data)

                // For now, we fabricate a local JWT placeholder (your backend can mint a real JWT later).
                let fakeJWT = "local-demo-jwt-user-\(u.id)"

                continuation?.resume(returning: (userId: u.id, jwt: fakeJWT))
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
