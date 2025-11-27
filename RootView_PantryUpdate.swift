// Example update for RootView.swift after adding PantryView to Xcode project
// Replace the placeholder section (lines 22-40) with this:

            PantryView()
            .tabItem {
                Label("Pantry", systemImage: "basket.fill")
            }
            .tag(2)

// NOTE: PantryView has its own NavigationStack like HomeView and ProfileView
// So it should NOT be wrapped in an additional NavigationStack here