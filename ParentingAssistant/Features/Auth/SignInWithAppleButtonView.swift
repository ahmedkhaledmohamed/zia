import SwiftUI
import AuthenticationServices

struct SignInWithAppleButtonView: View {
    @StateObject private var session = AppSession.shared
    private let auth = AuthService()
<<<<<<< HEAD
    @State private var err: String?
=======
    @State private var isLoading = false
    @State private var errorMessage: String?
    @State private var showError = false
>>>>>>> origin/feature/chores-routines-notifications

    var body: some View {
        VStack(spacing: 24) {
            Spacer()
            Text("Parenting Assistant").font(.largeTitle.bold())
            Text("Sign in to save your family profile and plans.")
                .foregroundStyle(.secondary)

            SignInWithAppleButton(.continue) { _ in } onCompletion: { _ in }
                .frame(height: 50)
                .onTapGesture {
                    Task {
                        isLoading = true
                        do {
                            let result = try await auth.signInWithApple()
                            session.signIn(userId: result.userId, jwt: result.jwt)
                        } catch {
<<<<<<< HEAD
                            err = (error as NSError).localizedDescription
=======
                            print("Sign in error: \(error.localizedDescription)")
                            errorMessage = error.localizedDescription
                            showError = true
>>>>>>> origin/feature/chores-routines-notifications
                        }
                        isLoading = false
                    }
                }
                .padding(.horizontal, 24)
                .disabled(isLoading)

            if let err {
                Text(err).font(.footnote).foregroundStyle(.red)
                    .multilineTextAlignment(.center)
                    .padding(.horizontal)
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
