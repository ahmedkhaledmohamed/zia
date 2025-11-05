import SwiftUI
import UserNotifications

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared

    var body: some Scene {
        WindowGroup {
            Group {
                let _ = print("[App] isAuthenticated: \(session.isAuthenticated), userId: \(String(describing: session.userId))")
                if session.isAuthenticated && session.userId != nil {
                    TabView {
                        MealsView()
                            .tabItem { Label("Meals", systemImage: "fork.knife") }
                        ChoresView()
                            .tabItem { Label("Chores", systemImage: "checklist") }
                        RoutinesView()
                            .tabItem { Label("Routines", systemImage: "figure.walk") }
                        AboutView()
                            .tabItem { Label("Settings", systemImage: "gearshape") }
                    }
                    .task { _ = await Notifier.requestPermission() }
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}
