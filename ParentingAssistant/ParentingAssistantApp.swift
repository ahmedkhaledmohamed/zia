import SwiftUI
import UserNotifications

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared
    @StateObject private var tokenRefresh = TokenRefreshService.shared
    @StateObject private var notificationManager = NotificationManager.shared

    init() {
        // Configure global navigation bar appearance
        let appearance = UINavigationBarAppearance()
        appearance.configureWithOpaqueBackground()
        appearance.backgroundColor = UIColor(Color(hex: "#FFFFFF"))
        appearance.titleTextAttributes = [.foregroundColor: UIColor(Color(hex: "#111827"))]
        appearance.largeTitleTextAttributes = [.foregroundColor: UIColor(Color(hex: "#111827"))]

        UINavigationBar.appearance().standardAppearance = appearance
        UINavigationBar.appearance().scrollEdgeAppearance = appearance
        UINavigationBar.appearance().compactAppearance = appearance
        UINavigationBar.appearance().tintColor = UIColor(Color(hex: "#2563EB")) // Primary blue
    }

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    RootView()
                        .environmentObject(notificationManager)
                        .task(priority: .background) {
                            // Defer background tasks to avoid blocking UI on launch
                            try? await Task.sleep(nanoseconds: 500_000_000) // 0.5 second delay

                            // Request notification permissions if needed (async, non-blocking)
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
