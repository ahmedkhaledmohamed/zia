import SwiftUI
import Combine

/// ViewModel for managing onboarding flow state and submission
@MainActor
final class OnboardingViewModel: ObservableObject {
    // MARK: - Published State

    @Published var currentStep: Int {
        didSet { UserDefaults.standard.set(currentStep, forKey: "onboarding_step") }
    }
    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var showChoiceSheet = false
    @Published var onboardingComplete = false

    // Step 2: Kids
    @Published var kids: [Kid] {
        didSet { persistKids() }
    }

    // Step 3: Allergies
    @Published var allergies: [String] {
        didSet { UserDefaults.standard.set(allergies, forKey: "onboarding_allergies") }
    }

    // Step 4: Bedtime
    @Published var weekdayBedtime: Date = Calendar.current.date(
        bySettingHour: 20,
        minute: 0,
        second: 0,
        of: Date()
    ) ?? Date()
    @Published var windDownMinutes: Int = 30

    // MARK: - Init (Restore Persisted State)

    init() {
        let savedStep = UserDefaults.standard.integer(forKey: "onboarding_step")
        self.currentStep = savedStep > 0 ? savedStep : 1
        self.allergies = UserDefaults.standard.stringArray(forKey: "onboarding_allergies") ?? []
        self.kids = Self.loadPersistedKids()
    }

    // MARK: - Dependencies

    private let profileClient = ProfileClient()

    // MARK: - Computed Properties

    var formattedBedtime: String {
        let formatter = DateFormatter()
        formatter.dateFormat = "HH:mm"
        return formatter.string(from: weekdayBedtime)
    }

    var canProceedFromKids: Bool {
        !kids.isEmpty
    }

    // MARK: - Actions

    /// Submit all onboarding data to the backend
    func submitOnboarding() async {
        isLoading = true
        errorMessage = nil

        do {
            // Build the profile update payload
            let household = HouseholdProfile(
                adults: [Adult(name: "Me", role: "parent")],
                kids: kids
            )

            // Build schedule preferences
            let schedule: [String: AnyCodable] = [
                "bedtime": AnyCodable([
                    "weekday": formattedBedtime,
                    "weekend": formattedBedtime, // Same for now
                    "wind_down_minutes": windDownMinutes
                ])
            ]

            // Build diet preferences within a larger preferences object
            let preferences: [String: AnyCodable] = [
                "diet": AnyCodable([
                    "allergies": allergies,
                    "avoid_ingredients": [] as [String]
                ]),
                "onboarding_completed": AnyCodable(true),
                "onboarding_version": AnyCodable(1)
            ]

            // First update household
            _ = try await profileClient.updateHousehold(household)

            // Then update schedule
            _ = try await updateSchedule(schedule)

            // Finally update preferences (including onboarding_completed flag)
            _ = try await profileClient.updatePreferences(preferences)

            isLoading = false
            // Advance to first-plan step instead of choice sheet
            currentStep = 5

        } catch {
            isLoading = false
            errorMessage = "Failed to save profile: \(error.localizedDescription)"
        }
    }

    /// Clear persisted onboarding state after completion
    func clearPersistedState() {
        UserDefaults.standard.removeObject(forKey: "onboarding_step")
        UserDefaults.standard.removeObject(forKey: "onboarding_kids")
        UserDefaults.standard.removeObject(forKey: "onboarding_allergies")
    }

    // MARK: - Kids Persistence

    private func persistKids() {
        if let encoded = try? JSONEncoder().encode(kids) {
            UserDefaults.standard.set(encoded, forKey: "onboarding_kids")
        }
    }

    private static func loadPersistedKids() -> [Kid] {
        guard let data = UserDefaults.standard.data(forKey: "onboarding_kids"),
              let kids = try? JSONDecoder().decode([Kid].self, from: data) else { return [] }
        return kids
    }

    /// Helper to update schedule via profile patch
    private func updateSchedule(_ schedule: [String: AnyCodable]) async throws -> UserProfileDTO {
        guard AppSession.shared.userId != nil else {
            throw NSError(domain: "OnboardingViewModel", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let request = ProfileUpdateRequest(schedule: schedule)

        let apiClient = APIClient(jwt: AppSession.shared.jwt)
        let urlRequest = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "PATCH",
            body: request
        )

        let (data, response) = try await URLSession.shared.data(for: urlRequest)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "OnboardingViewModel", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(UserProfileDTO.self, from: data)
    }

    /// Generate a prefilled goal based on onboarding data
    func generateMealPlanGoal() -> String {
        var goal = "Plan 3 kid-friendly dinners for this week"

        if let youngestKid = kids.min(by: { $0.ageYears < $1.ageYears }) {
            goal += " for a \(youngestKid.ageYears)-year-old"
        }

        if !allergies.isEmpty {
            let allergyList = allergies.prefix(3).joined(separator: ", ")
            goal += " avoiding \(allergyList)"
        }

        return goal
    }

    /// Generate a prefilled goal for bedtime routine
    func generateBedtimeGoal() -> String {
        var goal = "Create a \(windDownMinutes)-minute bedtime routine"

        if let youngestKid = kids.min(by: { $0.ageYears < $1.ageYears }) {
            goal += " for my \(youngestKid.ageYears)-year-old"
        }

        goal += " starting at \(formattedBedtime)"

        return goal
    }
}

// MARK: - Onboarding State Manager

/// Manages onboarding state across the app
@MainActor
final class OnboardingStateManager: ObservableObject {
    static let shared = OnboardingStateManager()

    @Published var hasCompletedOnboarding: Bool = false
    @Published var isCheckingOnboarding: Bool = true
    @Published var shouldShowOnboarding: Bool = false

    private let profileClient = ProfileClient()

    private init() {}

    /// Check if user has completed onboarding
    func checkOnboardingStatus() async {
        isCheckingOnboarding = true

        do {
            let profile = try await profileClient.fetchProfile()

            // Check preferences for onboarding_completed flag
            if let preferences = profile.preferences,
               let onboardingValue = preferences["onboarding_completed"]?.value {
                // Handle both Bool and Int (legacy) values
                let completed: Bool
                if let boolValue = onboardingValue as? Bool {
                    completed = boolValue
                } else if let intValue = onboardingValue as? Int {
                    completed = intValue != 0
                } else {
                    completed = false
                }
                hasCompletedOnboarding = completed
                shouldShowOnboarding = !completed
            } else {
                // No onboarding flag found - show onboarding
                hasCompletedOnboarding = false
                shouldShowOnboarding = true
            }
        } catch {
            // On error, allow user to proceed but show onboarding
            // They can skip if they want
            hasCompletedOnboarding = false
            shouldShowOnboarding = true
        }

        isCheckingOnboarding = false
    }

    /// Mark onboarding as completed locally (after successful submission)
    func markOnboardingComplete() {
        hasCompletedOnboarding = true
        shouldShowOnboarding = false
    }

    /// Reset for testing
    func reset() {
        hasCompletedOnboarding = false
        shouldShowOnboarding = true
        isCheckingOnboarding = false
    }
}
