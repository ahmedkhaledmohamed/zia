import Foundation

enum FeatureFlags {
    /// Enable/disable AI assistance. When false, uses local fallback logic.
    static var aiAssistEnabled: Bool {
        get { UserDefaults.standard.bool(forKey: "aiAssistEnabled") }
        set { UserDefaults.standard.set(newValue, forKey: "aiAssistEnabled") }
    }
}
