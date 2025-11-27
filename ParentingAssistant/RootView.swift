import SwiftUI

/// Main tab-based navigation for the app
/// Contains 4 tabs: Home, Chat, Pantry, and Profile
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

            // TODO: Add PantryView to Xcode project
            // For now, using a placeholder
            NavigationStack {
                VStack {
                    Image(systemName: "basket.fill")
                        .font(.system(size: 60))
                        .foregroundColor(DS.Colors.textTertiary)
                    Text("Pantry")
                        .font(DS.Typography.title.font)
                    Text("Pantry feature coming soon")
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }
                .padding()
            }
            .tabItem {
                Label("Pantry", systemImage: "basket.fill")
            }
            .tag(2)

            ProfileView()
                .tabItem {
                    Label("Profile", systemImage: "person.fill")
                }
                .tag(3)
        }
        .tint(DS.Colors.primary)
    }
}

#Preview {
    RootView()
}
