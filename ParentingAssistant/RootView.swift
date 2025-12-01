import SwiftUI

/// Main tab-based navigation for the app
/// Contains 3 tabs: Home, Chat, and Profile
struct RootView: View {
    @State private var selectedTab = 0  // Start on Home tab

    // Navigation bindings from onboarding handoff
    @Binding var navigateToMeals: Bool
    @Binding var navigateToRoutines: Bool

    // Default initializer for previews and non-onboarding use
    init(navigateToMeals: Binding<Bool> = .constant(false),
         navigateToRoutines: Binding<Bool> = .constant(false)) {
        self._navigateToMeals = navigateToMeals
        self._navigateToRoutines = navigateToRoutines
    }

    var body: some View {
        TabView(selection: $selectedTab) {
            HomeView(
                navigateToMeals: $navigateToMeals,
                navigateToRoutines: $navigateToRoutines
            )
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
    }
}

#Preview {
    RootView()
}
