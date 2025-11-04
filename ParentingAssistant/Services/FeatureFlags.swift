import Foundation

enum FeatureFlags {
    static var aiAssistEnabled: Bool {
        get { UserDefaults.standard.object(forKey: "aiAssistEnabled") as? Bool ?? true }
        set { UserDefaults.standard.set(newValue, forKey: "aiAssistEnabled") }
    }
}
