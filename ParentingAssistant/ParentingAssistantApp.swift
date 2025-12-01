import SwiftUI
import UserNotifications

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared
    @StateObject private var tokenRefresh = TokenRefreshService.shared
    @StateObject private var notificationManager = NotificationManager.shared
    @StateObject private var onboardingState = OnboardingStateManager.shared

    init() {
        // Configure global navigation bar appearance
        let appearance = UINavigationBarAppearance()
        appearance.configureWithOpaqueBackground()
        appearance.backgroundColor = UIColor(Color(hex: "#FFFFFF"))
        appearance.titleTextAttributes = [.foregroundColor: UIColor(Color(hex: "#111827"))]
        appearance.largeTitleTextAttributes = [.foregroundColor: UIColor(Color(hex: "#111827"))]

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
