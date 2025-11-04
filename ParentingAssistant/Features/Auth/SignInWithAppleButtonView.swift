import SwiftUI
import AuthenticationServices

struct SignInWithAppleButtonView: View {
    @StateObject private var session = AppSession.shared
    private let auth = AuthService()
    @State private var isLoading = false
    @State private var errorMessage: String?
    @State private var showError = false

    var body: some View {
        VStack(spacing: 24) {
            Spacer()
            Text("Parenting Assistant")
                .font(.largeTitle.bold())
            Text("Sign in to save your family profile and plans.")
                .foregroundStyle(.secondary)

            // Real Sign in with Apple (always show)
            SignInWithAppleButton(.continue) { _ in } onCompletion: { _ in }
                .frame(height: 50)
                .onTapGesture {
                    Task {
                        isLoading = true
                        do {
                            let result = try await auth.signInWithApple()
                            session.signIn(userId: result.userId, jwt: result.jwt)
                        } catch {
                            print("Sign in error: \(error.localizedDescription)")
                            errorMessage = error.localizedDescription
                            showError = true
                        }
                        isLoading = false
                    }
                }
                .padding(.horizontal, 24)
                .disabled(isLoading)

            if AppConfig.useDevelopmentAuth {
                // Development mode: also show dev bypass option
                Button(action: {
                    Task {
                        isLoading = true
                        await signInDevelopment()
                        isLoading = false
                    }
                }) {
                    HStack {
                        if isLoading {
                            ProgressView()
                                .progressViewStyle(CircularProgressViewStyle(tint: .white))
                        }
                        Text(isLoading ? "Signing in..." : "Continue (Dev Mode)")
                    }
                    .frame(maxWidth: .infinity)
                    .frame(height: 50)
                    .background(Color.blue)
                    .foregroundColor(.white)
                    .cornerRadius(8)
                }
                .disabled(isLoading)
                .padding(.horizontal, 24)
            }

            Spacer()
            Text(AppConfig.useDevelopmentAuth ? "Development Mode - No Apple ID Required" : "We never share your data without consent.")
                .font(.footnote).foregroundStyle(.secondary)
        }
        .padding()
        .alert("Sign In Error", isPresented: $showError) {
            Button("OK") { showError = false }
        } message: {
            Text(errorMessage ?? "An unknown error occurred. Try Dev Mode instead.")
        }
    }

    @MainActor
    private func signInDevelopment() async {
        do {
            // Create a test user directly
            let appleSub = "dev-user-\(UUID().uuidString)"
            let input = UpsertUserIn(apple_sub: appleSub)
            let url = AppConfig.baseURL.appendingPathComponent(AppConfig.usersUpsertPath)
            var req = URLRequest(url: url)
            req.httpMethod = "POST"
            req.addValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONEncoder().encode(input)
            let (data, resp) = try await URLSession.shared.data(for: req)
            guard (resp as? HTTPURLResponse)?.statusCode == 200 else {
                print("Upsert failed")
                return
            }
            let user = try JSONDecoder().decode(UserOut.self, from: data)
            let jwt = "dev-jwt-user-\(user.id)"
            session.signIn(userId: user.id, jwt: jwt)
        } catch {
            print("Development sign in error: \(error.localizedDescription)")
        }
    }
}
