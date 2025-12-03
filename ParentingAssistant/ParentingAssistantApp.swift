import SwiftUI
import UserNotifications

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared
    @StateObject private var tokenRefresh = TokenRefreshService.shared
    @StateObject private var notificationManager = NotificationManager.shared
    @StateObject private var onboardingState = OnboardingStateManager.shared

    init() {
        // Configure global navigation bar appearance with dark mode support
        let appearance = UINavigationBarAppearance()
        appearance.configureWithDefaultBackground()

        // Dynamic colors for dark mode support
        let bgColor = UIColor { traitCollection in
            traitCollection.userInterfaceStyle == .dark
                ? UIColor(red: 28/255, green: 28/255, blue: 30/255, alpha: 1) // #1C1C1E
                : UIColor(red: 1, green: 1, blue: 1, alpha: 1) // #FFFFFF
        }
        let textColor = UIColor { traitCollection in
            traitCollection.userInterfaceStyle == .dark
                ? UIColor(red: 249/255, green: 250/255, blue: 251/255, alpha: 1) // #F9FAFB
                : UIColor(red: 17/255, green: 24/255, blue: 39/255, alpha: 1) // #111827
        }

        appearance.backgroundColor = bgColor
        appearance.titleTextAttributes = [.foregroundColor: textColor]
        appearance.largeTitleTextAttributes = [.foregroundColor: textColor]

        UINavigationBar.appearance().standardAppearance = appearance
        UINavigationBar.appearance().scrollEdgeAppearance = appearance
        UINavigationBar.appearance().compactAppearance = appearance
        UINavigationBar.appearance().tintColor = UIColor(Color(hex: "#2563EB")) // Primary blue
    }

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    AuthenticatedRootView()
                        .environmentObject(notificationManager)
                        .environmentObject(onboardingState)
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}

/// Wrapper view that handles onboarding check for authenticated users
struct AuthenticatedRootView: View {
    @EnvironmentObject var onboardingState: OnboardingStateManager
    @State private var showOnboarding = false
    @State private var navigateToMeals = false
    @State private var navigateToRoutines = false

    var body: some View {
        Group {
            if onboardingState.isCheckingOnboarding {
                // Loading state while checking onboarding status
                VStack(spacing: DS.Spacing.md) {
                    ProgressView()
                        .scaleEffect(1.5)
                    Text("Loading your profile...")
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }
            } else {
                RootView(
                    navigateToMeals: $navigateToMeals,
                    navigateToRoutines: $navigateToRoutines
                )
                .fullScreenCover(isPresented: $showOnboarding) {
                    OnboardingFlowView(isPresented: $showOnboarding) { choice in
                        onboardingState.markOnboardingComplete()
                        handleOnboardingChoice(choice)
                    }
                }
            }
        }
        .task {
            await onboardingState.checkOnboardingStatus()
            if onboardingState.shouldShowOnboarding {
                showOnboarding = true
            }
        }
    }

    private func handleOnboardingChoice(_ choice: OnboardingChoice) {
        switch choice {
        case .mealPlan:
            navigateToMeals = true
        case .bedtimeRoutine:
            navigateToRoutines = true
        }
    }
}
