import SwiftUI

/// Main tab-based navigation for the app
/// Contains 3 tabs: Home, Chat, and Profile
struct RootView: View {
    @State private var selectedTab = 0  // Start on Home tab

    var body: some View {
        TabView(selection: $selectedTab) {
            HomeView()
                .tabItem {
                    Label("Home", systemImage: "house.fill")
                }
                .tag(0)

            ChatView()
                .tabItem {
                    Label("Chat", systemImage: "bubble.left.fill")
                }
                .tag(1)

            ProfileView()
                .tabItem {
                    Label("Profile", systemImage: "person.fill")
                }
                .tag(2)
        }
        .tint(DS.Colors.primary)
        .animation(nil, value: selectedTab) // Disable tab switch animation
    }
}

#Preview {
    RootView()
}
