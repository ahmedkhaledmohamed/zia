import SwiftUI
import Combine

@MainActor
final class HouseholdContextViewModel: ObservableObject {
    @Published var draft: HouseholdContextDraft?
    @Published var retainedDraft: HouseholdContextDraft?
    @Published var loading = true
    @Published var saving = false
    @Published var error: String?
    @Published var notice: String?
    @Published var conflict = false
    @Published var pending: PendingHouseholdContextSave?
    @Published var task: HouseholdContextTask
    @Published var saved = false
    private let requestedTask: HouseholdContextTask
    private let onboarding: Bool
    private let accountId: Int
    private let directory: URL?
    private var profile: UserProfileDTO?
    private var recoveryFailed = false

    init(task: HouseholdContextTask, onboarding: Bool = false, directory: URL? = nil) {
        self.task = task; requestedTask = task; self.onboarding = onboarding
        accountId = AppSession.shared.userId ?? 0; self.directory = directory
        do {
            let url = try journalURL()
            if FileManager.default.fileExists(atPath: url.path) {
                pending = try JSONDecoder().decode(PendingHouseholdContextSave.self, from: Data(contentsOf: url))
                self.task = pending?.task ?? task
            }
        } catch { recoveryFailed = true; self.error = "Couldn't read an earlier local save. Reload saved details before editing." }
    }

    static func recoveryTask() -> HouseholdContextTask? {
        let recovery = HouseholdContextViewModel(task: .all)
        return recovery.pending?.task ?? (recovery.needsRecoveryReset ? .all : nil)
    }

    private func journalURL() throws -> URL {
        var folder = try directory ?? FileManager.default.url(for: .applicationSupportDirectory,
            in: .userDomainMask, appropriateFor: nil, create: true).appendingPathComponent("PendingHouseholdContext", isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        try folder.setResourceValues(values)
        return folder.appendingPathComponent("account-\(accountId).json")
    }

    private func store(_ value: PendingHouseholdContextSave?) throws {
        let url = try journalURL()
        if let value {
            try JSONEncoder().encode(value).write(to: url, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
        } else if FileManager.default.fileExists(atPath: url.path) { try FileManager.default.removeItem(at: url) }
        pending = value
    }

    func load(preserveDraft: Bool = false, discardRecovery: Bool = false) async {
        guard !saving else { return }
        loading = true; saved = false
        if !recoveryFailed { error = nil }
        defer { loading = false }
        do {
            guard AppSession.shared.userId == accountId else { throw URLError(.userAuthenticationRequired) }
            let fresh = try await ProfileClient().fetchProfile()
            guard AppSession.shared.userId == accountId else { throw URLError(.userAuthenticationRequired) }
            if discardRecovery {
                try store(nil); recoveryFailed = false; task = requestedTask
            }
            if preserveDraft { retainedDraft = draft }
            profile = fresh
            var displayed = fresh
            if let request = pending?.request {
                displayed.household = request.household ?? fresh.household
                if let prefs = request.preferences { displayed.preferences = (fresh.preferences ?? [:]).merging(prefs) { _, new in new } }
                if let schedule = request.schedule { displayed.schedule = (fresh.schedule ?? [:]).merging(schedule) { _, new in new } }
            }
            draft = try HouseholdContextDraft(profile: displayed, task: task)
            conflict = false
            error = nil
            if preserveDraft { notice = "Latest details loaded. Compare your previous entries before saving." }
        } catch { self.error = "Couldn't load editable household details. Retry before saving; existing details have not been replaced." }
    }

    func save() async {
        guard !saving, !loading, !recoveryFailed, !conflict else { return }
        saving = true; error = nil; notice = nil
        defer { saving = false }
        do {
            guard AppSession.shared.userId == accountId, let jwt = AppSession.shared.jwt else { throw URLError(.userAuthenticationRequired) }
            let change: PendingHouseholdContextSave
            if let pending { change = pending } else {
                guard let draft, let profile else { throw URLError(.cannotParseResponse) }
                let complete = onboarding || !Self.completed(profile)
                change = PendingHouseholdContextSave(task: task,
                    request: try draft.patch(task: task, completeOnboarding: complete, requestId: UUID()))
            }
            var attempted = change; attempted.attempted = true
            try store(attempted)
            let request = try APIClient(jwt: jwt).makeRequest(path: "/v1/memory/profile", method: "PATCH", body: change.request)
            let (data, response) = try await URLSession.shared.data(for: request)
            guard AppSession.shared.userId == accountId, let http = response as? HTTPURLResponse else { throw URLError(.userAuthenticationRequired) }
            try APIClient.handleHTTP(http, data: data)
            let result = try JSONDecoder().decode(UserProfileDTO.self, from: data)
            guard let receipt = result.contextWriteReceipt,
                  UUID(uuidString: receipt.requestId) == change.request.requestId else { throw URLError(.cannotParseResponse) }
            try store(nil)
            profile = result
            NotificationCenter.default.post(name: Notification.Name("HouseholdContextChanged"), object: nil)
            if !receipt.isCurrent {
                retainedDraft = draft
                draft = try HouseholdContextDraft(profile: result, task: requestedTask)
                task = requestedTask
                notice = "Your earlier save was applied, then details changed elsewhere. Review the latest details before continuing."
                return
            }
            if task != requestedTask {
                task = requestedTask
                draft = try HouseholdContextDraft(profile: result, task: task)
                notice = "Earlier save recovered. Review this task's details before continuing."
                return
            }
            let requiredReviews = change.request.reviewContext ?? []
            guard requiredReviews.allSatisfy({ result.contextReviews?[$0] == true }),
                  !onboarding || Self.completed(result) else { throw URLError(.cannotParseResponse) }
            if Self.completed(result) { OnboardingStateManager.shared.markOnboardingComplete() }
            saved = true
        } catch {
            let code = (error as NSError).code
            if code == 409 {
                do { try store(nil) } catch { self.error = "Couldn't clear the local retry. Reload saved details before continuing."; recoveryFailed = true; return }
                conflict = true
                self.error = "Household details changed elsewhere. Reload the latest details; your entries remain available to compare."
            } else if (400..<500).contains(code) {
                do { try store(nil) } catch { recoveryFailed = true }
                self.error = "These details weren't accepted. Review members, exclusions and bedtime, then try again."
            } else if pending == nil {
                self.error = "Check household members, child ages, exclusions confirmation and bedtime before saving."
            } else { self.error = "Save isn't confirmed. Retry this same save to recover its result." }
        }
    }

    private static func completed(_ profile: UserProfileDTO) -> Bool {
        let value = profile.preferences?["onboarding_completed"]?.value
        return (value as? Bool) == true || (value as? Int).map({ $0 != 0 }) == true
    }
    var canEdit: Bool { !loading && !saving && pending == nil && !recoveryFailed && !conflict }
    var needsRecoveryReset: Bool { recoveryFailed }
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
