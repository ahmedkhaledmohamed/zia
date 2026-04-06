import SwiftUI
import UserNotifications
import UIKit
import RevenueCat

// MARK: - App Delegate for Push Notifications

class AppDelegate: NSObject, UIApplicationDelegate {
    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        // Handle any notification that launched the app
        if let notification = launchOptions?[.remoteNotification] as? [AnyHashable: Any] {
            Task { @MainActor in
                NotificationManager.shared.handlePushNotification(userInfo: notification)
            }
        }
        return true
    }

    func application(
        _ application: UIApplication,
        didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data
    ) {
        Task { @MainActor in
            NotificationManager.shared.didRegisterForRemoteNotifications(deviceToken: deviceToken)
        }
    }

    func application(
        _ application: UIApplication,
        didFailToRegisterForRemoteNotificationsWithError error: Error
    ) {
        Task { @MainActor in
            NotificationManager.shared.didFailToRegisterForRemoteNotifications(error: error)
        }
    }

    func application(
        _ application: UIApplication,
        didReceiveRemoteNotification userInfo: [AnyHashable: Any],
        fetchCompletionHandler completionHandler: @escaping (UIBackgroundFetchResult) -> Void
    ) {
        // Handle background/silent notifications
        Task { @MainActor in
            NotificationManager.shared.handlePushNotification(userInfo: userInfo)
        }
        completionHandler(.newData)
    }
}

// MARK: - Main App

@main
struct ParentingAssistantApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) var appDelegate
    @StateObject private var session = AppSession.shared
    @StateObject private var tokenRefresh = TokenRefreshService.shared
    @StateObject private var notificationManager = NotificationManager.shared
    @StateObject private var onboardingState = OnboardingStateManager.shared
    @StateObject private var deepLinkManager = DeepLinkManager.shared
    @StateObject private var syncService = SyncService.shared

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

        Analytics.configure()
        ErrorTracking.configure()
        SubscriptionService.shared.configure()
    }

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    AuthenticatedRootView()
                        .environmentObject(notificationManager)
                        .environmentObject(onboardingState)
                        .environmentObject(deepLinkManager)
                } else {
                    SignInWithAppleButtonView()
                }
            }
            .onOpenURL { url in
                // Handle deep links from Siri or URL schemes
                _ = deepLinkManager.handleURL(url)
            }
        }
    }
}

/// Wrapper view that handles onboarding check for authenticated users
struct AuthenticatedRootView: View {
    @EnvironmentObject var onboardingState: OnboardingStateManager
    @EnvironmentObject var deepLinkManager: DeepLinkManager
    @State private var showOnboarding = false
    @State private var navigateToMeals = false
    @State private var navigateToRoutines = false
    @State private var navigateToChores = false
    @State private var siriQuestion: String?
    @State private var splashMinTimeElapsed = false

    private var showSplash: Bool {
        onboardingState.isCheckingOnboarding || !splashMinTimeElapsed
    }

    var body: some View {
        Group {
            if showSplash {
                SplashScreenView()
            } else {
                RootView(
                    navigateToMeals: $navigateToMeals,
                    navigateToRoutines: $navigateToRoutines,
                    navigateToChores: $navigateToChores,
                    siriQuestion: $siriQuestion
                )
                .environmentObject(deepLinkManager)
                .fullScreenCover(isPresented: $showOnboarding) {
                    OnboardingFlowView(isPresented: $showOnboarding) { choice in
                        onboardingState.markOnboardingComplete()
                        handleOnboardingChoice(choice)
                    }
                }
            }
        }
        .task {
            // Minimum splash screen duration (1.5 seconds)
            async let minDelay: Void = Task.sleep(nanoseconds: 1_500_000_000)

            await onboardingState.checkOnboardingStatus()
            if onboardingState.shouldShowOnboarding {
                showOnboarding = true
            }

            // Step 44: Sync timezone to backend for time-aware context
            let profileClient = ProfileClient()
            do {
                _ = try await profileClient.syncTimezone()
            } catch {
                // Silently ignore - timezone sync is not critical
                print("Timezone sync failed: \(error)")
            }

            // Sync subscription tier from RevenueCat (falls back to backend)
            if let userId = AppSession.shared.userId {
                SubscriptionService.shared.identifyUser(userId)
            }
            await SubscriptionService.shared.syncTier()
            await SubscriptionService.shared.fetchPreflight()

            // Request push notification permissions after authentication
            let granted = await NotificationManager.shared.requestPushNotificationAuthorization()
            print("Push notification authorization: \(granted ? "granted" : "denied")")

            // Sync cached data from backend
            await SyncService.shared.sync()

            // Wait for minimum splash duration before dismissing
            try? await minDelay
            withAnimation(.easeOut(duration: 0.3)) {
                splashMinTimeElapsed = true
            }
        }
        .onChange(of: deepLinkManager.pendingDestination) { _, destination in
            handleDeepLink(destination)
        }
        .onAppear {
            // Check for pending deep link on appear
            if let destination = deepLinkManager.pendingDestination {
                handleDeepLink(destination)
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

    private func handleDeepLink(_ destination: DeepLinkDestination?) {
        guard let destination = destination else { return }
        // Clear immediately to prevent double-processing
        deepLinkManager.pendingDestination = nil

        switch destination {
        case .mealPlanner:
            navigateToMeals = true
        case .bedtimeRoutine:
            navigateToRoutines = true
        case .chores:
            navigateToChores = true
        case .chat(let question):
            siriQuestion = question
        case .home, .groceryList, .profile, .briefing, .weeklyReview, .savedArtifacts:
            // These are handled by tab selection in RootView
            break
        }
    }
}

// MARK: - Splash Screen

struct SplashScreenView: View {
    var body: some View {
        ZStack {
            // Background - matches launch screen
            Color("LaunchBackground")
                .ignoresSafeArea()

            VStack(spacing: DS.Spacing.md) {
                Spacer()

                // Logo
                Image("AppIconImage")
                    .resizable()
                    .scaledToFit()
                    .frame(width: 240, height: 240)

                // Text below logo
                Text("Zia")
                    .font(.system(size: 42, weight: .bold, design: .rounded))
                    .foregroundColor(DS.Colors.textPrimary)

                Text("Your Family Assistant")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)

                Spacer()

                ProgressView()
                    .scaleEffect(1.2)
                    .tint(DS.Colors.primary)
                    .padding(.bottom, 60)
            }
        }
    }
}
