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
            Text("Parenting Assistant").font(.largeTitle.bold())
            Text("Sign in to save your family profile and plans.")
                .foregroundStyle(.secondary)

            Button {
                Task {
                    print("[SignInView] Button tapped")
                    isLoading = true
                    do {
                        print("[SignInView] Calling auth.signInWithApple()")
                        let result = try await auth.signInWithApple()
                        print("[SignInView] Got result - userId: \(result.userId), jwt length: \(result.jwt.count)")
                        session.signIn(userId: result.userId, jwt: result.jwt)
                        print("[SignInView] Called session.signIn()")
                    } catch {
                        print("[SignInView] Sign in error: \(error.localizedDescription)")
                        let nsError = error as NSError
                        if nsError.domain == "com.apple.AuthenticationServices.AuthorizationError" && nsError.code == 1001 {
                            errorMessage = "Sign in was canceled. Please try again or use Dev Mode below for testing."
                        } else {
                            errorMessage = error.localizedDescription
                        }
                        showError = true
                    }
                    isLoading = false
                    print("[SignInView] isLoading set to false")
                }
            } label: {
                SignInWithAppleButton(.continue) { _ in } onCompletion: { _ in }
                    .frame(height: 50)
                    .allowsHitTesting(false)
            }
            .padding(.horizontal, 24)
            .disabled(isLoading)

            #if DEBUG
            Button {
                print("[SignInView] Dev Mode - bypassing Apple Sign In, disabling AI for offline mode")
                FeatureFlags.aiAssistEnabled = false
                session.signIn(userId: 999, jwt: "dev-mode-jwt-token")
            } label: {
                Text("Dev Mode (Skip Sign In)")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            .padding(.top, 8)
            #endif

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
            Text(errorMessage ?? "An unknown error occurred. Try Dev Mode instead.")
        }
    }
}
