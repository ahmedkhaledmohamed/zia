import Foundation
import PostHog

enum Analytics {

    private static let apiKey = "phc_7Xkxv8jPiIwCeSqbO0hTkgSG90luRbnxctvH6Uw81Se"
    private static let host = "https://us.i.posthog.com"

    static func configure() {
        guard ProcessInfo.processInfo.environment["XCODE_RUNNING_FOR_PREVIEWS"] != "1" else { return }
        let config = PostHogConfig(apiKey: apiKey, host: host)
        PostHogSDK.shared.setup(config)
    }

    static func identify(userId: Int) {
        let version = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "unknown"
        PostHogSDK.shared.identify(String(userId), userProperties: [
            "platform": "iOS",
            "app_version": version,
        ])
    }

    static func capture(_ event: String, properties: [String: Any]? = nil) {
        PostHogSDK.shared.capture(event, properties: properties)
    }

    static func reset() {
        PostHogSDK.shared.reset()
    }
}
