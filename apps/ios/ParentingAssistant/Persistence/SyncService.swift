import Foundation

/// Coordinates background data sync between CoreData cache and backend.
/// Called on app launch, foreground, and after mutations.
@MainActor
final class SyncService: ObservableObject {
    static let shared = SyncService()

    @Published var lastSyncDate: Date?
    @Published var isSyncing = false

    private let artifactsClient = ArtifactsClient()
    private let groceryClient = GrocerySessionClient()
    private let suggestionsClient = SuggestionsClient()
    private let briefingClient = BriefingClient()
    private let profileClient = ProfileClient()

    /// Full sync — fetch all data from backend and update CoreData cache.
    /// Called on app foreground and after authentication.
    func sync() async {
        guard !isSyncing else { return }
        guard AppSession.shared.isAuthenticated else { return }

        isSyncing = true
        defer {
            isSyncing = false
            lastSyncDate = Date()
        }

        // Run all sync tasks concurrently
        async let artifactsTask: () = syncArtifacts()
        async let groceryTask: () = syncGrocerySession()
        async let profileTask: () = syncProfile()
        async let suggestionsTask: () = syncSuggestions()
        async let briefingTask: () = syncBriefing()

        _ = await (artifactsTask, groceryTask, profileTask, suggestionsTask, briefingTask)
    }

    // MARK: - Individual Sync Methods

    private func syncArtifacts() async {
        do {
            let artifacts = try await artifactsClient.listArtifacts()
            CacheManager.shared.updateArtifacts(artifacts)
        } catch {
            // Network error — cached data remains valid
            #if DEBUG
            print("[SyncService] Artifacts sync failed: \(error)")
            #endif
        }
    }

    private func syncGrocerySession() async {
        do {
            try await groceryClient.fetchActiveSession()
            if let session = groceryClient.activeSession {
                CacheManager.shared.updateGrocerySession(session)
            } else {
                CacheManager.shared.clearGrocerySession()
            }
        } catch {
            #if DEBUG
            print("[SyncService] Grocery sync failed: \(error)")
            #endif
        }
    }

    private func syncProfile() async {
        do {
            let profile = try await profileClient.fetchProfile()
            CacheManager.shared.updateProfile(profile)
        } catch {
            #if DEBUG
            print("[SyncService] Profile sync failed: \(error)")
            #endif
        }
    }

    private func syncSuggestions() async {
        await suggestionsClient.fetchSuggestions(forceRefresh: true)
        CacheManager.shared.updateSuggestions(suggestionsClient.suggestions)
    }

    private func syncBriefing() async {
        do {
            let briefing = try await briefingClient.fetchDailyBriefing()
            CacheManager.shared.updateBriefing(briefing)
        } catch {
            #if DEBUG
            print("[SyncService] Briefing sync failed: \(error)")
            #endif
        }
    }
}
