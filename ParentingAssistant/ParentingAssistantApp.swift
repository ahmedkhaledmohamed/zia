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
                        .onAppear {
                            // Run background tasks asynchronously
                            Task.detached(priority: .background) {
                                _ = await notificationManager.requestAuthorizationIfNeeded()
                            }
                            // Check token (lightweight, synchronous)
                            tokenRefresh.checkAndRefreshIfNeeded()
                        }
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}
