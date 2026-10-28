import Foundation
import EventKit

/// Schedule hint for creating calendar events
struct ScheduleHint {
    let date: Date
    let startTime: DateComponents  // hour and minute
    let durationMinutes: Int
}

/// Manages calendar integration using EventKit
@MainActor
class CalendarManager: ObservableObject {
    static let shared = CalendarManager()

    @Published var authorizationStatus: EKAuthorizationStatus = .notDetermined
    @Published var isAuthorized: Bool = false

    private let eventStore = EKEventStore()

    private init() {
        // Don't check authorization on init to avoid blocking UI
    }

    // MARK: - Authorization

    /// Request calendar access if not yet determined
    func requestAccessIfNeeded() async -> Bool {
        // Check current status first
        authorizationStatus = EKEventStore.authorizationStatus(for: .event)
        isAuthorized = authorizationStatus == .fullAccess

        // If already determined, return current state
        if authorizationStatus != .notDetermined {
            return isAuthorized
        }

        // Request full access for iOS 17+
        do {
            let granted = try await eventStore.requestFullAccessToEvents()
            authorizationStatus = EKEventStore.authorizationStatus(for: .event)
            isAuthorized = granted
            return granted
        } catch {
            print("Failed to request calendar access: \(error)")
            return false
        }
    }

    /// Check current authorization status
    func checkAuthorizationStatus() {
        authorizationStatus = EKEventStore.authorizationStatus(for: .event)
        isAuthorized = authorizationStatus == .fullAccess
    }

    // MARK: - Event Creation

    /// Create a calendar event for a meal plan
    func createMealEvent(title: String, planText: String, hint: ScheduleHint? = nil) async throws {
        guard isAuthorized else {
            throw CalendarError.unauthorized
        }

        let event = EKEvent(eventStore: eventStore)
        event.title = title
        event.notes = planText.prefix(1000).description  // Limit notes length
        event.calendar = eventStore.defaultCalendarForNewEvents

        // Use hint or default to today at 6:00 PM for 1 hour
        let calendar = Calendar.current
        let startDate: Date
        let endDate: Date

        if let hint = hint {
            var components = calendar.dateComponents([.year, .month, .day], from: hint.date)
            components.hour = hint.startTime.hour ?? 18
            components.minute = hint.startTime.minute ?? 0
            startDate = calendar.date(from: components) ?? Date()
            endDate = startDate.addingTimeInterval(TimeInterval(hint.durationMinutes * 60))
        } else {
            // Default: today at 6:00 PM for 1 hour
            var components = calendar.dateComponents([.year, .month, .day], from: Date())
            components.hour = 18
            components.minute = 0
            startDate = calendar.date(from: components) ?? Date()
            endDate = startDate.addingTimeInterval(3600)  // 1 hour
        }

        event.startDate = startDate
        event.endDate = endDate

        try eventStore.save(event, span: .thisEvent)
    }

    /// Create a calendar event for a bedtime routine
    func createBedtimeEvent(title: String, planText: String, hint: ScheduleHint? = nil, recurring: Bool = false) async throws {
        guard isAuthorized else {
            throw CalendarError.unauthorized
        }

        let event = EKEvent(eventStore: eventStore)
        event.title = title
        event.notes = planText.prefix(1000).description
        event.calendar = eventStore.defaultCalendarForNewEvents

        // Use hint or default to today at 8:00 PM for 30 minutes
        let calendar = Calendar.current
        let startDate: Date
        let endDate: Date

        if let hint = hint {
            var components = calendar.dateComponents([.year, .month, .day], from: hint.date)
            components.hour = hint.startTime.hour ?? 20
            components.minute = hint.startTime.minute ?? 0
            startDate = calendar.date(from: components) ?? Date()
            endDate = startDate.addingTimeInterval(TimeInterval(hint.durationMinutes * 60))
        } else {
            // Default: today at 8:00 PM for 30 minutes
            var components = calendar.dateComponents([.year, .month, .day], from: Date())
            components.hour = 20
            components.minute = 0
            startDate = calendar.date(from: components) ?? Date()
            endDate = startDate.addingTimeInterval(1800)  // 30 minutes
        }

        event.startDate = startDate
        event.endDate = endDate

        // Add daily recurrence if requested
        if recurring {
            let recurrenceRule = EKRecurrenceRule(
                recurrenceWith: .daily,
                interval: 1,
                end: nil  // No end date
            )
            event.addRecurrenceRule(recurrenceRule)
        }

        try eventStore.save(event, span: .thisEvent)
    }

    /// Create a calendar event for chore schedule
    func createChoreEvent(title: String, planText: String, hint: ScheduleHint? = nil, recurring: Bool = false) async throws {
        guard isAuthorized else {
            throw CalendarError.unauthorized
        }

        let event = EKEvent(eventStore: eventStore)
        event.title = title
        event.notes = planText.prefix(1000).description
        event.calendar = eventStore.defaultCalendarForNewEvents

        // Use hint or default to next Sunday at 10:00 AM for 2 hours
        let calendar = Calendar.current
        let startDate: Date
        let endDate: Date

        if let hint = hint {
            var components = calendar.dateComponents([.year, .month, .day], from: hint.date)
            components.hour = hint.startTime.hour ?? 10
            components.minute = hint.startTime.minute ?? 0
            startDate = calendar.date(from: components) ?? Date()
            endDate = startDate.addingTimeInterval(TimeInterval(hint.durationMinutes * 60))
        } else {
            // Default: next Sunday at 10:00 AM for 2 hours
            let today = Date()
            let weekday = calendar.component(.weekday, from: today)
            let daysUntilSunday = (8 - weekday) % 7
            let nextSunday = calendar.date(byAdding: .day, value: daysUntilSunday == 0 ? 7 : daysUntilSunday, to: today) ?? today

            var components = calendar.dateComponents([.year, .month, .day], from: nextSunday)
            components.hour = 10
            components.minute = 0
            startDate = calendar.date(from: components) ?? Date()
            endDate = startDate.addingTimeInterval(7200)  // 2 hours
        }

        event.startDate = startDate
        event.endDate = endDate

        // Add weekly recurrence if requested
        if recurring {
            let recurrenceRule = EKRecurrenceRule(
                recurrenceWith: .weekly,
                interval: 1,
                end: nil  // No end date
            )
            event.addRecurrenceRule(recurrenceRule)
        }

        try eventStore.save(event, span: .thisEvent)
    }

    /// Generic method to create event from artifact
    func createEvent(for artifact: Artifact, kind: ArtifactType, hint: ScheduleHint? = nil) async throws {
        let planText = artifact.payload["plan_text"]?.value as? String ?? ""

        switch kind {
        case .mealPlan:
            try await createMealEvent(
                title: artifact.title,
                planText: planText,
                hint: hint
            )

        case .bedtimeRoutine:
            try await createBedtimeEvent(
                title: artifact.title,
                planText: planText,
                hint: hint,
                recurring: false  // User can enable recurring manually
            )

        case .choreSchedule:
            try await createChoreEvent(
                title: artifact.title,
                planText: planText,
                hint: hint,
                recurring: false  // User can enable recurring manually
            )
        }
    }
}

// MARK: - Errors

enum CalendarError: LocalizedError {
    case unauthorized
    case saveFailed

    var errorDescription: String? {
        switch self {
        case .unauthorized:
            return "Calendar access is required. Please enable it in Settings."
        case .saveFailed:
            return "Failed to save event to calendar."
        }
    }
}
