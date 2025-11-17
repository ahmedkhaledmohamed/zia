import SwiftUI

/// Main tab-based navigation for the app
/// Contains 4 tabs: Home, Chat, Meals, and Routine
struct RootView: View {
    @State private var selectedTab = 0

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

            MealPlannerView()
                .tabItem {
                    Label("Meals", systemImage: "fork.knife")
                }
                .tag(2)

            BedtimeRoutineView()
                .tabItem {
                    Label("Routine", systemImage: "moon.fill")
                }
                .tag(3)
        }
        .tint(DS.Colors.primary)
    }
}

#Preview {
    RootView()
}
