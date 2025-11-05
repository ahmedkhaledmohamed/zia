import SwiftUI
import AuthenticationServices

struct SignInWithAppleButtonView: View {
    @StateObject private var session = AppSession.shared
    private let auth = AuthService()
    @State private var err: String?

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
                        do {
                            let result = try await auth.signInWithApple()
                            session.signIn(userId: result.userId, jwt: result.jwt)
                        } catch {
                            err = (error as NSError).localizedDescription
                        }
                    }
                }
                .padding(.horizontal, 24)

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
    }
}
