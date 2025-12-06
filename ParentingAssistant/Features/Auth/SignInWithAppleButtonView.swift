import SwiftUI
import AuthenticationServices

struct SignInWithAppleButtonView: View {
    @ObservedObject private var session = AppSession.shared
    @StateObject private var auth = AuthService()
    @State private var isLoading = false
    @State private var errorMessage: String?
    @State private var showError = false

    var body: some View {
        VStack(spacing: 24) {
            Spacer()
            Text("Zia").font(.largeTitle.bold())
            Text("Sign in to save your family profile and plans.")
                .foregroundStyle(.secondary)

            Button {
                Task {
                    isLoading = true
                    do {
                        let result = try await auth.signInWithApple()
                        session.signIn(userId: result.userId, jwt: result.jwt)
                    } catch {
                        let nsError = error as NSError
                        if nsError.domain == "com.apple.AuthenticationServices.AuthorizationError" && nsError.code == 1001 {
                            errorMessage = "Sign in was canceled. Please try again."
                        } else {
                            errorMessage = error.localizedDescription
                        }
                        showError = true
                    }
                    isLoading = false
                }
            } label: {
                SignInWithAppleButton(.continue) { _ in } onCompletion: { _ in }
                    .frame(height: 50)
                    .allowsHitTesting(false)
            }
            .padding(.horizontal, 24)
            .disabled(isLoading)

            if isLoading {
                ProgressView()
            }

            Spacer()
            Text("We never share your data without consent.")
                .font(.footnote).foregroundStyle(.secondary)
        }
        .padding()
        .alert("Sign In Error", isPresented: $showError) {
            Button("OK") { showError = false }
        } message: {
            Text(errorMessage ?? "An unknown error occurred. Please try again.")
        }
    }
}
