// Example update for RootView.swift after adding PantryView to Xcode project
// Replace the placeholder section (lines 22-40) with this:

            NavigationStack {
                PantryView()
            }
            .tabItem {
                Label("Pantry", systemImage: "basket.fill")
            }
            .tag(2)

// This ensures PantryView is properly wrapped in NavigationStack
// which allows the toolbar items to display correctly