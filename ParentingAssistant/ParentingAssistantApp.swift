import SwiftUI
import UserNotifications

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared
    @StateObject private var tokenRefresh = TokenRefreshService.shared
    @StateObject private var notificationManager = NotificationManager.shared

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    RootView()
                        .environmentObject(notificationManager)
                        .task {
                            // Request notification permissions if needed
                            _ = await notificationManager.requestAuthorizationIfNeeded()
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
