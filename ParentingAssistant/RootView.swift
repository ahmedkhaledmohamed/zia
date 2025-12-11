import SwiftUI

/// Main tab-based navigation for the app
/// Contains 3 tabs: Home, Chat, and Profile
struct RootView: View {
    @State private var selectedTab = 0  // Start on Home tab
    @State private var showBriefingFromNotification = false  // Trigger for briefing deep link
    @State private var showWeeklyReviewFromDeepLink = false  // Trigger for weekly review deep link
    @EnvironmentObject var deepLinkManager: DeepLinkManager

    // Navigation bindings from onboarding handoff and Siri
    @Binding var navigateToMeals: Bool
    @Binding var navigateToRoutines: Bool
    @Binding var navigateToChores: Bool
    @Binding var siriQuestion: String?

    // Default initializer for previews and non-onboarding use
    init(navigateToMeals: Binding<Bool> = .constant(false),
         navigateToRoutines: Binding<Bool> = .constant(false),
         navigateToChores: Binding<Bool> = .constant(false),
         siriQuestion: Binding<String?> = .constant(nil)) {
        self._navigateToMeals = navigateToMeals
        self._navigateToRoutines = navigateToRoutines
        self._navigateToChores = navigateToChores
        self._siriQuestion = siriQuestion
    }

    var body: some View {
        TabView(selection: $selectedTab) {
            HomeView(
                navigateToMeals: $navigateToMeals,
                navigateToRoutines: $navigateToRoutines,
                navigateToChores: $navigateToChores,
                showBriefingFromNotification: $showBriefingFromNotification
            )
                .tabItem {
                    Label("Home", systemImage: "house.fill")
                }
                .tag(0)

            ChatView(siriQuestion: siriQuestion)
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
        .onChange(of: siriQuestion) { _, question in
            // Switch to Chat tab when a Siri question comes in
            if question != nil {
                selectedTab = 1
            }
        }
        .onChange(of: deepLinkManager.pendingDestination) { _, destination in
            handleTabDeepLink(destination)
        }
        .onAppear {
            // Handle any pending deep link on appear
            if let destination = deepLinkManager.pendingDestination {
                handleTabDeepLink(destination)
            }
        }
        .sheet(isPresented: $showWeeklyReviewFromDeepLink) {
            WeeklyReviewView()
        }
    }

    private func handleTabDeepLink(_ destination: DeepLinkDestination?) {
        guard let destination = destination else { return }

        switch destination {
        case .home:
            selectedTab = 0
        case .chat:
            selectedTab = 1
        case .profile:
            selectedTab = 2
        case .mealPlanner:
            // Navigate to home and trigger meal planner navigation
            selectedTab = 0
            navigateToMeals = true
        case .bedtimeRoutine:
            // Navigate to home and trigger bedtime routine navigation
            selectedTab = 0
            navigateToRoutines = true
        case .chores:
            // Navigate to home and trigger chores navigation
            selectedTab = 0
            navigateToChores = true
        case .groceryList:
            // Navigate to home then open grocery list (via meals)
            selectedTab = 0
            navigateToMeals = true
        case .briefing:
            // Navigate to home and show briefing detail
            selectedTab = 0
            showBriefingFromNotification = true
        case .weeklyReview:
            // Navigate to home and show weekly review
            selectedTab = 0
            showWeeklyReviewFromDeepLink = true
        case .savedArtifacts:
            // Navigate to home (saved artifacts accessed from profile)
            selectedTab = 0
        }

        // Clear the destination after handling
        deepLinkManager.pendingDestination = nil
    }
}

#Preview {
    RootView()
        .environmentObject(DeepLinkManager.shared)
}
