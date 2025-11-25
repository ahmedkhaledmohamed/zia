import SwiftUI
import UserNotifications

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared
    @StateObject private var tokenRefresh = TokenRefreshService.shared

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    RootView()
                        .task {
                            _ = await Notifier.requestPermission()
                            // Check token on app launch
                            tokenRefresh.checkAndRefreshIfNeeded()
                        }
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}
