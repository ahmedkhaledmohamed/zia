import SwiftUI
import UserNotifications

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    RootView()
                        .task { _ = await Notifier.requestPermission() }
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}
