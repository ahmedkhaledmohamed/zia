import CoreData

/// Central cache read/write coordinator.
/// All service clients call through this for local persistence.
@MainActor
final class CacheManager: ObservableObject {
    static let shared = CacheManager()

    private let persistence = PersistenceController.shared

    // MARK: - Artifacts

    func cachedArtifacts(type: ArtifactType? = nil) -> [Artifact] {
        let request = NSFetchRequest<CachedArtifact>(entityName: "CachedArtifact")
        if let type = type {
            request.predicate = NSPredicate(format: "artifactType == %@", type.rawValue)
        }
        request.sortDescriptors = [NSSortDescriptor(key: "createdAt", ascending: false)]

        guard let cached = try? persistence.viewContext.fetch(request) else { return [] }
        return cached.compactMap { $0.toArtifact() }
    }

    func updateArtifacts(_ artifacts: [Artifact]) {
        let context = persistence.newBackgroundContext()
        context.performAndWait {
            for artifact in artifacts {
                let request = NSFetchRequest<CachedArtifact>(entityName: "CachedArtifact")
                request.predicate = NSPredicate(format: "id == %d", Int64(artifact.id))
                let existing = try? context.fetch(request).first
                let cached = existing ?? CachedArtifact(entity: context.persistentStoreCoordinator!.managedObjectModel.entitiesByName["CachedArtifact"]!, insertInto: context)
                cached.update(from: artifact)
            }
            try? context.save()
        }
    }

    func removeArtifact(id: Int) {
        let context = persistence.viewContext
        let request = NSFetchRequest<CachedArtifact>(entityName: "CachedArtifact")
        request.predicate = NSPredicate(format: "id == %d", Int64(id))
        if let cached = try? context.fetch(request).first {
            context.delete(cached)
            try? context.save()
        }
    }

    // MARK: - Grocery Session

    func cachedGrocerySession() -> GrocerySession? {
        let request = NSFetchRequest<CachedGrocerySession>(entityName: "CachedGrocerySession")
        request.predicate = NSPredicate(format: "status == %@", "active")
        request.sortDescriptors = [NSSortDescriptor(key: "createdAt", ascending: false)]
        request.fetchLimit = 1

        guard let cached = try? persistence.viewContext.fetch(request).first else { return nil }
        return cached.toGrocerySession()
    }

    func updateGrocerySession(_ session: GrocerySession) {
        let context = persistence.newBackgroundContext()
        context.performAndWait {
            let request = NSFetchRequest<CachedGrocerySession>(entityName: "CachedGrocerySession")
            request.predicate = NSPredicate(format: "id == %d", Int64(session.id))
            let existing = try? context.fetch(request).first
            let cached = existing ?? CachedGrocerySession(entity: context.persistentStoreCoordinator!.managedObjectModel.entitiesByName["CachedGrocerySession"]!, insertInto: context)
            cached.update(from: session)
            try? context.save()
        }
    }

    func clearGrocerySession() {
        let context = persistence.viewContext
        let request = NSFetchRequest<CachedGrocerySession>(entityName: "CachedGrocerySession")
        if let sessions = try? context.fetch(request) {
            sessions.forEach { context.delete($0) }
            try? context.save()
        }
    }

    // MARK: - Briefing

    func cachedBriefing() -> DailyBriefingResponse? {
        let formatter = DateFormatter()
        formatter.dateFormat = "yyyy-MM-dd"
        let today = formatter.string(from: Date())

        let request = NSFetchRequest<CachedBriefing>(entityName: "CachedBriefing")
        request.predicate = NSPredicate(format: "dateKey == %@", today)
        request.fetchLimit = 1

        guard let cached = try? persistence.viewContext.fetch(request).first else { return nil }
        return cached.toBriefing()
    }

    func updateBriefing(_ briefing: DailyBriefingResponse) {
        let context = persistence.newBackgroundContext()
        context.performAndWait {
            // Remove old briefings
            let deleteRequest = NSFetchRequest<CachedBriefing>(entityName: "CachedBriefing")
            if let old = try? context.fetch(deleteRequest) {
                old.forEach { context.delete($0) }
            }
            // Insert new
            let cached = CachedBriefing(entity: context.persistentStoreCoordinator!.managedObjectModel.entitiesByName["CachedBriefing"]!, insertInto: context)
            cached.update(from: briefing)
            try? context.save()
        }
    }

    // MARK: - Profile

    func cachedProfile() -> UserProfileDTO? {
        let request = NSFetchRequest<CachedProfile>(entityName: "CachedProfile")
        request.fetchLimit = 1
        guard let cached = try? persistence.viewContext.fetch(request).first else { return nil }
        return cached.toProfile()
    }

    func updateProfile(_ profile: UserProfileDTO) {
        let context = persistence.newBackgroundContext()
        context.performAndWait {
            let request = NSFetchRequest<CachedProfile>(entityName: "CachedProfile")
            let existing = try? context.fetch(request).first
            let cached = existing ?? CachedProfile(entity: context.persistentStoreCoordinator!.managedObjectModel.entitiesByName["CachedProfile"]!, insertInto: context)
            cached.update(from: profile)
            try? context.save()
        }
    }

    // MARK: - Suggestions

    func cachedSuggestions() -> [Suggestion] {
        let request = NSFetchRequest<CachedSuggestion>(entityName: "CachedSuggestion")
        request.predicate = NSPredicate(format: "dismissed == NO")
        request.sortDescriptors = [NSSortDescriptor(key: "fetchedAt", ascending: false)]

        guard let cached = try? persistence.viewContext.fetch(request) else { return [] }
        return cached.compactMap { $0.toSuggestion() }
    }

    func updateSuggestions(_ suggestions: [Suggestion]) {
        let context = persistence.newBackgroundContext()
        context.performAndWait {
            // Remove old non-dismissed suggestions
            let deleteRequest = NSFetchRequest<CachedSuggestion>(entityName: "CachedSuggestion")
            deleteRequest.predicate = NSPredicate(format: "dismissed == NO")
            if let old = try? context.fetch(deleteRequest) {
                old.forEach { context.delete($0) }
            }
            // Insert new
            for suggestion in suggestions {
                let cached = CachedSuggestion(entity: context.persistentStoreCoordinator!.managedObjectModel.entitiesByName["CachedSuggestion"]!, insertInto: context)
                cached.update(from: suggestion)
            }
            try? context.save()
        }
    }

    // MARK: - Clear All

    func clearAll() {
        persistence.clearAllCaches()
    }
}
