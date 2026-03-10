import Foundation
import Sentry

/// Sentry error tracking wrapper (M0.2)
enum ErrorTracking {
    private static let dsn = "https://PLACEHOLDER@o0.ingest.sentry.io/0"

    static func configure() {
        guard ProcessInfo.processInfo.environment["XCODE_RUNNING_FOR_PREVIEWS"] != "1" else { return }
        SentrySDK.start { options in
            options.dsn = dsn
            #if DEBUG
            options.environment = "development"
            options.debug = true
            #else
            options.environment = "production"
            #endif
            options.tracesSampleRate = 0.2
            options.enableAutoSessionTracking = true
            options.enableAutoPerformanceTracing = true
            options.enableSwizzling = true
        }
    }

    static func setUser(userId: Int) {
        let user = Sentry.User()
        user.userId = String(userId)
        SentrySDK.setUser(user)
    }

    static func clearUser() {
        SentrySDK.setUser(nil)
    }

    static func captureError(_ error: Error, context: [String: Any]? = nil) {
        let event = Event(error: error)
        if let context {
            event.extra = context
        }
        SentrySDK.capture(event: event)
    }

    static func addBreadcrumb(category: String, message: String, data: [String: Any]? = nil) {
        let crumb = Breadcrumb()
        crumb.category = category
        crumb.message = message
        crumb.data = data
        crumb.level = .info
        SentrySDK.addBreadcrumb(crumb)
    }
}
