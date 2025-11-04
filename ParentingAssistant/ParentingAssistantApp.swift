import SwiftUI

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    TabView {
                        MealsView()
                            .tabItem { Label("Meals", systemImage: "fork.knife") }
                        AboutView()
                            .tabItem { Label("Settings", systemImage: "gearshape") }
                    }
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}
