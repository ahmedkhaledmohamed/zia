import Foundation
import UserNotifications
import UIKit

/// Notification categories for different reminder types
enum NotificationCategory: String {
    case bedtimeReminder = "bedtime_reminder"
    case mealReminder = "meal_reminder"
    case choreReminder = "chore_reminder"
    case morningBriefing = "morning_briefing"
    case eveningReminder = "evening_reminder"
    case dinnerReminder = "dinner_reminder"
    case groceryReminder = "grocery_reminder"
    case weeklyPlanning = "weekly_planning"
    case proactiveTip = "proactive_tip"
}

/// Manages local and push notifications for the app
@MainActor
class NotificationManager: NSObject, ObservableObject {
    static let shared = NotificationManager()

    @Published var authorizationStatus: UNAuthorizationStatus = .notDetermined
    @Published var isAuthorized: Bool = false
    @Published var deviceToken: String?
    @Published var isTokenRegistered: Bool = false

    private let center = UNUserNotificationCenter.current()

    override private init() {
        super.init()
        // Set up notification delegate for handling notifications while app is in foreground
        center.delegate = self
    }

    // MARK: - Authorization

    /// Request notification permissions from the user
    func requestAuthorization() async -> Bool {
        do {
            let granted = try await center.requestAuthorization(options: [.alert, .sound, .badge])
            await checkAuthorizationStatus()
            return granted
        } catch {
            print("Failed to request notification authorization: \(error)")
            return false
        }
    }

    /// Check current authorization status
    func checkAuthorizationStatus() async {
        let settings = await center.notificationSettings()
        authorizationStatus = settings.authorizationStatus
        isAuthorized = settings.authorizationStatus == .authorized
    }

    /// Request authorization only if not yet determined
    func requestAuthorizationIfNeeded() async -> Bool {
        await checkAuthorizationStatus()

        if authorizationStatus == .notDetermined {
            return await requestAuthorization()
        }

        return isAuthorized
    }

    // MARK: - Bedtime Reminders

    /// Schedule a daily bedtime reminder
    /// - Parameters:
    ///   - hour: Hour in 24-hour format (0-23)
    ///   - minute: Minute (0-59)
    ///   - title: Notification title
    ///   - body: Notification body
    ///   - weekdaysOnly: If true, only fires on weekdays (Mon-Fri)
    func scheduleBedtimeReminder(
        hour: Int,
        minute: Int,
        title: String = "Time for Bedtime Routine",
        body: String = "Start winding down for a peaceful bedtime.",
        weekdaysOnly: Bool = false
    ) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        content.sound = .default
        content.categoryIdentifier = NotificationCategory.bedtimeReminder.rawValue

        if weekdaysOnly {
            // Schedule for each weekday (Mon-Fri)
            for weekday in 2...6 { // 1=Sunday, 2=Monday, ..., 7=Saturday
                var dateComponents = DateComponents()
                dateComponents.hour = hour
                dateComponents.minute = minute
                dateComponents.weekday = weekday

                let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
                let id = "bedtime_weekday_\(weekday)"
                let request = UNNotificationRequest(identifier: id, content: content, trigger: trigger)

                center.add(request) { error in
                    if let error = error {
                        print("Failed to schedule bedtime reminder for weekday \(weekday): \(error)")
                    }
                }
            }
        } else {
            // Schedule for every day
            var dateComponents = DateComponents()
            dateComponents.hour = hour
            dateComponents.minute = minute

            let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
            let request = UNNotificationRequest(identifier: "bedtime_daily", content: content, trigger: trigger)

            center.add(request) { error in
                if let error = error {
                    print("Failed to schedule bedtime reminder: \(error)")
                }
            }
        }
    }

    /// Cancel bedtime reminders
    func cancelBedtimeReminder() {
        let identifiers = ["bedtime_daily"] + (2...6).map { "bedtime_weekday_\($0)" }
        center.removePendingNotificationRequests(withIdentifiers: identifiers)
    }

    // MARK: - Meal Reminders

    /// Schedule a weekday dinner prep reminder
    /// - Parameters:
    ///   - hour: Hour in 24-hour format (0-23)
    ///   - minute: Minute (0-59)
    ///   - title: Notification title
    ///   - body: Notification body
    func scheduleMealReminder(
        hour: Int,
        minute: Int,
        title: String = "Start Dinner Prep",
        body: String = "Time to start preparing tonight's dinner."
    ) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        content.sound = .default
        content.categoryIdentifier = NotificationCategory.mealReminder.rawValue

        // Schedule for each weekday (Mon-Fri)
        for weekday in 2...6 {
            var dateComponents = DateComponents()
            dateComponents.hour = hour
            dateComponents.minute = minute
            dateComponents.weekday = weekday

            let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
            let id = "meal_weekday_\(weekday)"
            let request = UNNotificationRequest(identifier: id, content: content, trigger: trigger)

            center.add(request) { error in
                if let error = error {
                    print("Failed to schedule meal reminder for weekday \(weekday): \(error)")
                }
            }
        }
    }

    /// Cancel meal reminders
    func cancelMealReminder() {
        let identifiers = (2...6).map { "meal_weekday_\($0)" }
        center.removePendingNotificationRequests(withIdentifiers: identifiers)
    }

    // MARK: - Chore Reminders

    /// Schedule a daily chore check-in reminder
    /// - Parameters:
    ///   - hour: Hour in 24-hour format (0-23)
    ///   - minute: Minute (0-59)
    ///   - title: Notification title
    ///   - body: Notification body
    func scheduleChoreReminder(
        hour: Int,
        minute: Int,
        title: String = "Chore Check-In",
        body: String = "Quick reminder about today's household tasks."
    ) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        content.sound = .default
        content.categoryIdentifier = NotificationCategory.choreReminder.rawValue

        var dateComponents = DateComponents()
        dateComponents.hour = hour
        dateComponents.minute = minute

        let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
        let request = UNNotificationRequest(identifier: "chore_daily", content: content, trigger: trigger)

        center.add(request) { error in
            if let error = error {
                print("Failed to schedule chore reminder: \(error)")
            }
        }
    }

    /// Cancel chore reminders
    func cancelChoreReminder() {
        center.removePendingNotificationRequests(withIdentifiers: ["chore_daily"])
    }

    // MARK: - Morning Briefing

    /// Schedule a daily morning briefing notification
    /// - Parameters:
    ///   - hour: Hour in 24-hour format (0-23), default 7am
    ///   - minute: Minute (0-59), default 0
    ///   - title: Notification title
    ///   - body: Notification body
    func scheduleMorningBriefing(
        hour: Int = 7,
        minute: Int = 0,
        title: String = "Good Morning!",
        body: String = "Here's your family's plan for today."
    ) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        content.sound = .default
        content.categoryIdentifier = NotificationCategory.morningBriefing.rawValue
        // Include deep link and notification type for handling
        content.userInfo = [
            "deep_link": "zia://briefing",
            "data": ["type": "morning_briefing"]
        ]

        var dateComponents = DateComponents()
        dateComponents.hour = hour
        dateComponents.minute = minute

        let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
        let request = UNNotificationRequest(identifier: "morning_briefing", content: content, trigger: trigger)

        center.add(request) { error in
            if let error = error {
                print("Failed to schedule morning briefing: \(error)")
            }
        }
    }

    /// Cancel morning briefing notifications
    func cancelMorningBriefing() {
        center.removePendingNotificationRequests(withIdentifiers: ["morning_briefing"])
    }

    // MARK: - Evening Reminder

    /// Schedule a daily evening reminder notification
    /// - Parameters:
    ///   - hour: Hour in 24-hour format (0-23), default 6pm
    ///   - minute: Minute (0-59), default 0
    ///   - title: Notification title
    ///   - body: Notification body
    func scheduleEveningReminder(
        hour: Int = 18,
        minute: Int = 0,
        title: String = "Evening Check-In",
        body: String = "Review tonight's bedtime routine and tomorrow's prep."
    ) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        content.sound = .default
        content.categoryIdentifier = NotificationCategory.eveningReminder.rawValue
        // Include deep link for evening briefing
        content.userInfo = [
            "deep_link": "zia://briefing",
            "data": ["type": "evening_reminder"]
        ]

        var dateComponents = DateComponents()
        dateComponents.hour = hour
        dateComponents.minute = minute

        let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
        let request = UNNotificationRequest(identifier: "evening_reminder", content: content, trigger: trigger)

        center.add(request) { error in
            if let error = error {
                print("Failed to schedule evening reminder: \(error)")
            }
        }
    }

    /// Cancel evening reminder notifications
    func cancelEveningReminder() {
        center.removePendingNotificationRequests(withIdentifiers: ["evening_reminder"])
    }

    // MARK: - Utilities

    /// Cancel a specific reminder by ID
    func cancelReminder(id: String) {
        center.removePendingNotificationRequests(withIdentifiers: [id])
    }

    /// Cancel all pending notifications
    func cancelAllReminders() {
        center.removeAllPendingNotificationRequests()
    }

    /// Get all pending notification requests (for debugging)
    func getPendingNotifications() async -> [UNNotificationRequest] {
        return await center.pendingNotificationRequests()
    }

    /// Parse time string (HH:MM) into hour and minute components
    static func parseTime(_ timeString: String) -> (hour: Int, minute: Int)? {
        let components = timeString.split(separator: ":").compactMap { Int($0) }
        guard components.count == 2 else { return nil }
        return (hour: components[0], minute: components[1])
    }

    // MARK: - Push Notifications

    /// Request push notification authorization and register for remote notifications
    func requestPushNotificationAuthorization() async -> Bool {
        let granted = await requestAuthorization()

        if granted {
            // Register for remote notifications on the main thread
            await MainActor.run {
                UIApplication.shared.registerForRemoteNotifications()
            }
        }

        return granted
    }

    /// Called when APNs returns a device token
    func didRegisterForRemoteNotifications(deviceToken data: Data) {
        let token = data.map { String(format: "%02.2hhx", $0) }.joined()
        self.deviceToken = token
        #if DEBUG
        print("APNs device token: \(token)")
        #endif

        // Register with backend
        Task {
            await registerTokenWithBackend(token: token)
        }
    }

    /// Called when APNs registration fails
    func didFailToRegisterForRemoteNotifications(error: Error) {
        #if DEBUG
        print("Failed to register for remote notifications: \(error.localizedDescription)")
        #endif
        self.deviceToken = nil
        self.isTokenRegistered = false
    }

    /// Register the device token with our backend
    func registerTokenWithBackend(token: String) async {
        guard let jwt = AppSession.shared.jwt else {
            #if DEBUG
            print("Cannot register push token: user not authenticated")
            #endif
            return
        }

        guard let url = URL(string: "\(AppConfig.baseURL.absoluteString)/v1/push/register") else {
            #if DEBUG
            print("Invalid URL for push token registration")
            #endif
            return
        }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let appVersion = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String

        let body: [String: Any] = [
            "device_token": token,
            "platform": "ios",
            "app_version": appVersion ?? "unknown"
        ]

        do {
            request.httpBody = try JSONSerialization.data(withJSONObject: body)
            let (data, response) = try await URLSession.shared.data(for: request)

            if let httpResponse = response as? HTTPURLResponse, httpResponse.statusCode == 200 {
                isTokenRegistered = true
                #if DEBUG
                print("Push token registered with backend successfully")
                #endif
            } else {
                isTokenRegistered = false
                #if DEBUG
                if let responseString = String(data: data, encoding: .utf8) {
                    print("Failed to register push token: \(responseString)")
                }
                #endif
            }
        } catch {
            isTokenRegistered = false
            #if DEBUG
            print("Error registering push token: \(error.localizedDescription)")
            #endif
        }
    }

    /// Unregister the device token from our backend
    func unregisterTokenFromBackend() async {
        guard let token = deviceToken,
              let jwt = AppSession.shared.jwt else {
            return
        }

        guard let url = URL(string: "\(AppConfig.baseURL.absoluteString)/v1/push/unregister") else {
            return
        }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let body: [String: Any] = ["device_token": token]

        do {
            request.httpBody = try JSONSerialization.data(withJSONObject: body)
            _ = try await URLSession.shared.data(for: request)
            isTokenRegistered = false
            #if DEBUG
            print("Push token unregistered from backend")
            #endif
        } catch {
            #if DEBUG
            print("Error unregistering push token: \(error.localizedDescription)")
            #endif
        }
    }

    /// Handle incoming push notification
    func handlePushNotification(userInfo: [AnyHashable: Any]) {
        #if DEBUG
        print("Received push notification: \(userInfo)")
        #endif

        // Extract deep link if present
        if let deepLink = userInfo["deep_link"] as? String {
            handleDeepLink(deepLink)
        }

        // Extract notification data
        if let data = userInfo["data"] as? [String: Any],
           let notificationType = data["type"] as? String {
            handleNotificationType(notificationType, data: data)
        }
    }

    /// Handle deep link from push notification
    private func handleDeepLink(_ deepLink: String) {
        guard let url = URL(string: deepLink) else { return }

        // Post notification for DeepLinkManager to handle
        NotificationCenter.default.post(
            name: Notification.Name("HandleDeepLink"),
            object: nil,
            userInfo: ["url": url]
        )
    }

    /// Handle specific notification types
    private func handleNotificationType(_ type: String, data: [String: Any]) {
        switch type {
        case "morning_briefing", "evening_reminder":
            // Navigate to home with briefing detail shown
            DeepLinkManager.shared.pendingDestination = .briefing
            NotificationCenter.default.post(
                name: Notification.Name("ShowMorningBriefing"),
                object: nil
            )

        case "dinner_reminder":
            // Navigate to meal planner
            DeepLinkManager.shared.pendingDestination = .mealPlanner
            NotificationCenter.default.post(
                name: Notification.Name("NavigateToMeals"),
                object: nil
            )

        case "bedtime_reminder":
            // Navigate to routines with run mode if has routine
            let hasRoutine = data["has_routine"] as? Bool ?? false
            DeepLinkManager.shared.pendingDestination = .bedtimeRoutine
            NotificationCenter.default.post(
                name: Notification.Name("NavigateToRoutines"),
                object: nil,
                userInfo: ["startRun": hasRoutine]
            )

        case "grocery_reminder":
            // Navigate to grocery list
            DeepLinkManager.shared.pendingDestination = .groceryList
            NotificationCenter.default.post(
                name: Notification.Name("NavigateToGrocery"),
                object: nil
            )

        case "weekly_planning":
            // Open chat with planning prompt
            DeepLinkManager.shared.pendingDestination = .chat(question: "Help me plan the week")
            NotificationCenter.default.post(
                name: Notification.Name("OpenChatWithPrompt"),
                object: nil,
                userInfo: ["prompt": "Help me plan the week"]
            )

        default:
            #if DEBUG
            print("Unknown notification type: \(type)")
            #endif
        }
    }
}

// MARK: - UNUserNotificationCenterDelegate

extension NotificationManager: UNUserNotificationCenterDelegate {
    /// Called when notification is received while app is in foreground
    nonisolated func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        willPresent notification: UNNotification,
        withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void
    ) {
        // Show banner and play sound even when in foreground
        completionHandler([.banner, .sound, .badge])
    }

    /// Called when user interacts with a notification
    nonisolated func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        didReceive response: UNNotificationResponse,
        withCompletionHandler completionHandler: @escaping () -> Void
    ) {
        let userInfo = response.notification.request.content.userInfo

        Task { @MainActor in
            // Handle the notification tap
            self.handlePushNotification(userInfo: userInfo)
        }

        completionHandler()
    }
}
