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
    private var dinnerScheduleGeneration = 0
    private var legacyDinnerCleanupScheduled = false
    private let reminderCleanupQueue = DispatchQueue(label: "zia.notifications.cleanup", qos: .utility)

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
        clearLegacyDinnerReminders()
    }

    /// Request authorization only if not yet determined
    func requestAuthorizationIfNeeded() async -> Bool {
        await checkAuthorizationStatus()

        if authorizationStatus == .notDetermined {
            return await requestAuthorization()
        }

        return isAuthorized
    }

    // MARK: - Setup (Notification Categories)

    /// Register notification action categories for interactive notifications
    func setupCategories() {
        // Meal reminder actions
        let showRecipeAction = UNNotificationAction(
            identifier: "SHOW_RECIPE",
            title: "Show Recipe",
            options: [.foreground]
        )
        let skipDinnerAction = UNNotificationAction(
            identifier: "SKIP_DINNER",
            title: "Skip Tonight",
            options: [.destructive]
        )
        let mealCategory = UNNotificationCategory(
            identifier: NotificationCategory.dinnerReminder.rawValue,
            actions: [showRecipeAction, skipDinnerAction],
            intentIdentifiers: [],
            options: []
        )

        // Routine reminder actions
        let startNowAction = UNNotificationAction(
            identifier: "START_ROUTINE",
            title: "Start Now",
            options: [.foreground]
        )
        let snoozeAction = UNNotificationAction(
            identifier: "SNOOZE_ROUTINE",
            title: "Snooze 30 min",
            options: []
        )
        let routineCategory = UNNotificationCategory(
            identifier: NotificationCategory.bedtimeReminder.rawValue,
            actions: [startNowAction, snoozeAction],
            intentIdentifiers: [],
            options: []
        )

        center.setNotificationCategories([mealCategory, routineCategory])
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
        title: String = "Wind Down Time",
        body: String = "Time to start winding down for bed.",
        weekdaysOnly: Bool = false
    ) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        content.sound = .default
        content.categoryIdentifier = NotificationCategory.bedtimeReminder.rawValue
        content.threadIdentifier = "routines"
        content.userInfo = ["deep_link": "zia://bedtime", "data": ["type": "bedtime_reminder"]]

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

    /// Schedule a streak-aware bedtime reminder
    /// - Parameters:
    ///   - hour: Hour in 24-hour format (0-23)
    ///   - minute: Minute (0-59)
    ///   - streak: Current routine streak count
    func scheduleBedtimeReminder(hour: Int, minute: Int, streak: Int) {
        let body: String
        if streak >= 2 {
            body = "Bedtime routine time! You're on a \(streak)-day streak — keep it going tonight."
        } else if streak == 1 {
            body = "Bedtime routine time! You started yesterday — let's make it two in a row."
        } else {
            body = "Start tonight's bedtime routine — a great habit begins now."
        }
        scheduleBedtimeReminder(hour: hour, minute: minute, title: "Bedtime Routine", body: body)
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
        title: String = "Dinner Time",
        body: String = "Time to start cooking."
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

    // MARK: - Content-Aware Dinner Reminder

    /// One dated reminder per assigned dinner; never repeat a meal name on other dates.
    @discardableResult
    func scheduleDinnerReminder(hour: Int, minute: Int) async -> Int {
        dinnerScheduleGeneration += 1
        let generation = dinnerScheduleGeneration
        let owner = AppSession.shared.userId
        let pending = await center.pendingNotificationRequests()
        guard generation == dinnerScheduleGeneration, owner == AppSession.shared.userId else { return 0 }
        center.removePendingNotificationRequests(withIdentifiers: pending.filter { Self.isDinnerRequest($0.identifier) }.map(\.identifier))
        guard let owner, let calendar = DatedDinnerCalendar.read(owner: owner) else { return 0 }
        let scope = UUID().uuidString
        var added: [String] = []
        for (dinner, fireDate) in calendar.reminders(hour: hour, minute: minute, after: Date(), owner: owner) {
            guard generation == dinnerScheduleGeneration, owner == AppSession.shared.userId else {
                center.removePendingNotificationRequests(withIdentifiers: added); return 0
            }
            let content = UNMutableNotificationContent()
            content.title = "Tonight: \(dinner.title)"
            content.body = "Open your saved dinner and recipe."
            content.sound = .default
            content.categoryIdentifier = NotificationCategory.dinnerReminder.rawValue
            content.threadIdentifier = "meals"
            content.userInfo = ["deep_link": "zia://home", "data": ["type": "dinner_reminder"]]
            var clock = Calendar(identifier: .gregorian)
            clock.timeZone = TimeZone(identifier: calendar.timezone) ?? .current
            var components = clock.dateComponents([.year, .month, .day, .hour, .minute, .second], from: fireDate)
            components.timeZone = clock.timeZone
            let identifier = "dinner_date_\(scope)_\(dinner.date)"
            let request = UNNotificationRequest(identifier: identifier, content: content,
                trigger: UNCalendarNotificationTrigger(dateMatching: components, repeats: false))
            do { try await center.add(request); added.append(identifier) } catch { continue }
            if generation != dinnerScheduleGeneration || owner != AppSession.shared.userId {
                center.removePendingNotificationRequests(withIdentifiers: added); return 0
            }
        }
        return added.count
    }

    private static func isDinnerRequest(_ id: String) -> Bool {
        id.hasPrefix("dinner_date_") || id.hasPrefix("dinner_weekday_") || id.hasPrefix("meal_weekday_")
    }

    func clearLegacyDinnerReminders() {
        // Do not overlap first-run authorization or block the main actor on system XPC.
        guard authorizationStatus != .notDetermined, !legacyDinnerCleanupScheduled else { return }
        legacyDinnerCleanupScheduled = true
        let ids = (2...6).flatMap { ["meal_weekday_\($0)", "dinner_weekday_\($0)"] }
        reminderCleanupQueue.async {
            UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: ids)
        }
    }

    func cancelDinnerReminder() {
        dinnerScheduleGeneration += 1
        let generation = dinnerScheduleGeneration
        Task {
            let pending = await center.pendingNotificationRequests()
            guard generation == dinnerScheduleGeneration else { return }
            center.removePendingNotificationRequests(withIdentifiers: pending.filter { Self.isDinnerRequest($0.identifier) }.map(\.identifier))
        }
    }

    func clearUserNotifications() {
        dinnerScheduleGeneration += 1
        center.removeAllPendingNotificationRequests()
        center.removeAllDeliveredNotifications()
    }

    // MARK: - Streak Protection

    /// Schedule a streak protection notification 2 hours before routine time
    /// Only fires if streak >= 3
    /// - Parameters:
    ///   - routineTime: The scheduled routine time (hour/minute used for next day)
    ///   - currentStreak: Current streak count
    func scheduleStreakProtection(routineTime: Date, currentStreak: Int) {
        guard currentStreak >= 3 else { return }

        let calendar = Calendar.current
        let routineHour = calendar.component(.hour, from: routineTime)
        let routineMinute = calendar.component(.minute, from: routineTime)

        // Calculate 2 hours before routine time
        var protectionHour = routineHour - 2
        var protectionMinute = routineMinute
        if protectionHour < 0 {
            protectionHour += 24
        }

        let content = UNMutableNotificationContent()
        content.title = "Don't Break Your Streak!"
        content.body = "Don't break your \(currentStreak)-day streak! Bedtime routine starts in 2 hours."
        content.sound = .default
        content.categoryIdentifier = NotificationCategory.bedtimeReminder.rawValue
        content.threadIdentifier = "routines"
        content.userInfo = ["deep_link": "zia://bedtime", "data": ["type": "streak_protection"]]

        var dateComponents = DateComponents()
        dateComponents.hour = protectionHour
        dateComponents.minute = protectionMinute

        let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
        let request = UNNotificationRequest(identifier: "streak_protection", content: content, trigger: trigger)

        center.add(request) { error in
            if let error = error {
                print("Failed to schedule streak protection: \(error)")
            }
        }
    }

    /// Cancel streak protection notification (e.g. when routine is started)
    func cancelStreakProtection() {
        center.removePendingNotificationRequests(withIdentifiers: ["streak_protection"])
    }

    // MARK: - Weekly Planning Reminder

    /// Schedule a weekly planning reminder on Sundays
    /// - Parameter lastWeekCount: Number of meal plans from last week
    func scheduleWeeklyPlanning(lastWeekCount: Int) {
        let content = UNMutableNotificationContent()
        content.title = "Plan This Week's Meals"

        if lastWeekCount > 0 {
            content.body = "Ready to plan this week's meals? Last week you made \(lastWeekCount) great dinner\(lastWeekCount == 1 ? "" : "s")."
        } else {
            content.body = "Start fresh — plan this week's dinners in 2 minutes."
        }

        content.sound = .default
        content.categoryIdentifier = NotificationCategory.weeklyPlanning.rawValue
        content.threadIdentifier = "meals"
        content.userInfo = ["deep_link": "zia://meals", "data": ["type": "weekly_planning"]]

        // Sunday at 10am
        var dateComponents = DateComponents()
        dateComponents.weekday = 1 // Sunday
        dateComponents.hour = 10
        dateComponents.minute = 0

        let trigger = UNCalendarNotificationTrigger(dateMatching: dateComponents, repeats: true)
        let request = UNNotificationRequest(identifier: "weekly_planning", content: content, trigger: trigger)

        center.add(request) { error in
            if let error = error {
                print("Failed to schedule weekly planning: \(error)")
            }
        }
    }

    /// Cancel weekly planning reminder
    func cancelWeeklyPlanning() {
        center.removePendingNotificationRequests(withIdentifiers: ["weekly_planning"])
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
        title: String = "Chore Time",
        body: String = "Time to tackle today's tasks."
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
        title: String = "Good Morning",
        body: String = "Ready to plan today?"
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
        title: String = "Good Evening",
        body: String = "Time to start winding down."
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
            DeepLinkManager.shared.pendingDestination = .home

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
        let actionIdentifier = response.actionIdentifier

        Task { @MainActor in
            switch actionIdentifier {
            case "SHOW_RECIPE":
                // Deep link to meal detail
                DeepLinkManager.shared.pendingDestination = .mealPlanner
                NotificationCenter.default.post(name: Notification.Name("NavigateToMeals"), object: nil)

            case "SKIP_DINNER":
                // Dismiss — no action needed
                break

            case "START_ROUTINE":
                // Deep link to routine run
                DeepLinkManager.shared.pendingDestination = .bedtimeRoutine
                NotificationCenter.default.post(
                    name: Notification.Name("NavigateToRoutines"),
                    object: nil,
                    userInfo: ["startRun": true]
                )

            case "SNOOZE_ROUTINE":
                // Reschedule bedtime reminder 30 minutes from now
                let snoozeDate = Date().addingTimeInterval(30 * 60)
                let calendar = Calendar.current
                let hour = calendar.component(.hour, from: snoozeDate)
                let minute = calendar.component(.minute, from: snoozeDate)

                let content = UNMutableNotificationContent()
                content.title = "Bedtime Routine"
                content.body = "Snoozed reminder — time to start your routine!"
                content.sound = .default
                content.categoryIdentifier = NotificationCategory.bedtimeReminder.rawValue
                content.threadIdentifier = "routines"
                content.userInfo = ["deep_link": "zia://bedtime", "data": ["type": "bedtime_reminder"]]

                let trigger = UNTimeIntervalNotificationTrigger(timeInterval: 30 * 60, repeats: false)
                let request = UNNotificationRequest(identifier: "bedtime_snoozed", content: content, trigger: trigger)
                center.add(request)

            case UNNotificationDefaultActionIdentifier:
                // User tapped the notification itself
                self.handlePushNotification(userInfo: userInfo)

            default:
                self.handlePushNotification(userInfo: userInfo)
            }
        }

        completionHandler()
    }
}
