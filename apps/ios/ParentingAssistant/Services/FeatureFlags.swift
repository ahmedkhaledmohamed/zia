import Foundation

enum FeatureFlags {
    static var aiAssistEnabled: Bool {
        get { UserDefaults.standard.object(forKey: "aiAssistEnabled") as? Bool ?? true }
        set { UserDefaults.standard.set(newValue, forKey: "aiAssistEnabled") }
    }

    // simple seeded sample data for offline heuristics
    static let sampleMeals = [
        "Pasta with tomato sauce", "Chicken stir-fry", "Veggie tacos",
        "Baked salmon", "Rice & beans", "Omelet with veggies", "Soup & sandwich"
    ]
    static let sampleChores = [
        "Tidy play area", "Wipe kitchen counters", "Fold laundry", "Empty trash"
    ]
    static let sampleRoutine = [
        "Brush teeth", "Change into pajamas", "Read a short story", "Lights out"
    ]
}
