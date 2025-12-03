import Foundation
import UserNotifications

/// Notification categories for different reminder types
enum NotificationCategory: String {
    case bedtimeReminder = "bedtime_reminder"
    case mealReminder = "meal_reminder"
    case choreReminder = "chore_reminder"
    case morningBriefing = "morning_briefing"
    case eveningReminder = "evening_reminder"
}

/// Manages local notifications for routines, meals, and chores
@MainActor
class NotificationManager: ObservableObject {
    static let shared = NotificationManager()

    @Published var authorizationStatus: UNAuthorizationStatus = .notDetermined
    @Published var isAuthorized: Bool = false

    private let center = UNUserNotificationCenter.current()

    private init() {
        // Don't check authorization on init - do it lazily when needed
        // This prevents blocking UI during app launch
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
}
