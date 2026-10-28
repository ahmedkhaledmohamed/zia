import CoreData

/// Manages the CoreData stack for local caching.
/// Uses a programmatic model definition (no .xcdatamodeld file needed).
/// Shares the persistent store via App Group so widgets can access cached data.
struct PersistenceController {
    static let shared = PersistenceController()

    let container: NSPersistentContainer

    init(inMemory: Bool = false) {
        let model = PersistenceController.createModel()
        container = NSPersistentContainer(name: "ParentingAssistant", managedObjectModel: model)

        // Use App Group container for widget access
        if !inMemory,
           let storeURL = FileManager.default
            .containerURL(forSecurityApplicationGroupIdentifier: AppGroupConfig.suiteName)?
            .appendingPathComponent("ParentingAssistant.sqlite") {
            let description = NSPersistentStoreDescription(url: storeURL)
            container.persistentStoreDescriptions = [description]
        }

        if inMemory {
            container.persistentStoreDescriptions.first?.url = URL(fileURLWithPath: "/dev/null")
        }

        container.loadPersistentStores { _, error in
            if let error = error as NSError? {
                ErrorTracking.captureError(error)
                print("[PersistenceController] Failed to load store: \(error)")
            }
        }
        container.viewContext.automaticallyMergesChangesFromParent = true
        container.viewContext.mergePolicy = NSMergeByPropertyObjectTrumpMergePolicy
    }

    var viewContext: NSManagedObjectContext {
        container.viewContext
    }

    func newBackgroundContext() -> NSManagedObjectContext {
        container.newBackgroundContext()
    }

    /// Clear all cached data (called on sign-out to prevent data leaks)
    func clearAllCaches() {
        let context = viewContext
        let entityNames = container.managedObjectModel.entities.compactMap { $0.name }
        for name in entityNames {
            let fetchRequest = NSFetchRequest<NSFetchRequestResult>(entityName: name)
            let deleteRequest = NSBatchDeleteRequest(fetchRequest: fetchRequest)
            do {
                try context.execute(deleteRequest)
            } catch {
                print("[PersistenceController] Failed to clear \(name): \(error)")
            }
        }
        try? context.save()
    }

    // MARK: - Programmatic Model Definition

    private static func createModel() -> NSManagedObjectModel {
        let model = NSManagedObjectModel()

        // CachedArtifact
        let artifactEntity = NSEntityDescription()
        artifactEntity.name = "CachedArtifact"
        artifactEntity.managedObjectClassName = "CachedArtifact"
        artifactEntity.properties = [
            attribute("id", .integer64AttributeType, optional: false),
            attribute("userId", .integer64AttributeType, optional: false),
            attribute("artifactType", .stringAttributeType, optional: false),
            attribute("title", .stringAttributeType, optional: false),
            attribute("payload", .binaryDataAttributeType, optional: true),
            attribute("createdAt", .dateAttributeType, optional: false),
            attribute("syncStatus", .stringAttributeType, optional: false, defaultValue: "synced"),
        ]

        // CachedGrocerySession
        let groceryEntity = NSEntityDescription()
        groceryEntity.name = "CachedGrocerySession"
        groceryEntity.managedObjectClassName = "CachedGrocerySession"
        groceryEntity.properties = [
            attribute("id", .integer64AttributeType, optional: false),
            attribute("status", .stringAttributeType, optional: false),
            attribute("items", .binaryDataAttributeType, optional: true),
            attribute("itemsChecked", .integer16AttributeType, optional: false, defaultValue: 0),
            attribute("totalItems", .integer16AttributeType, optional: false, defaultValue: 0),
            attribute("storeName", .stringAttributeType, optional: true),
            attribute("createdAt", .dateAttributeType, optional: false),
            attribute("updatedAt", .dateAttributeType, optional: true),
            attribute("syncStatus", .stringAttributeType, optional: false, defaultValue: "synced"),
        ]

        // CachedBriefing
        let briefingEntity = NSEntityDescription()
        briefingEntity.name = "CachedBriefing"
        briefingEntity.managedObjectClassName = "CachedBriefing"
        briefingEntity.properties = [
            attribute("dateKey", .stringAttributeType, optional: false),
            attribute("content", .binaryDataAttributeType, optional: true),
            attribute("fetchedAt", .dateAttributeType, optional: false),
        ]

        // CachedProfile
        let profileEntity = NSEntityDescription()
        profileEntity.name = "CachedProfile"
        profileEntity.managedObjectClassName = "CachedProfile"
        profileEntity.properties = [
            attribute("userId", .integer64AttributeType, optional: false),
            attribute("profileData", .binaryDataAttributeType, optional: true),
            attribute("updatedAt", .dateAttributeType, optional: false),
        ]

        // CachedSuggestion
        let suggestionEntity = NSEntityDescription()
        suggestionEntity.name = "CachedSuggestion"
        suggestionEntity.managedObjectClassName = "CachedSuggestion"
        suggestionEntity.properties = [
            attribute("id", .stringAttributeType, optional: false),
            attribute("content", .binaryDataAttributeType, optional: true),
            attribute("fetchedAt", .dateAttributeType, optional: false),
            attribute("dismissed", .booleanAttributeType, optional: false, defaultValue: false),
        ]

        model.entities = [artifactEntity, groceryEntity, briefingEntity, profileEntity, suggestionEntity]
        return model
    }

    private static func attribute(
        _ name: String,
        _ type: NSAttributeType,
        optional: Bool,
        defaultValue: Any? = nil
    ) -> NSAttributeDescription {
        let attr = NSAttributeDescription()
        attr.name = name
        attr.attributeType = type
        attr.isOptional = optional
        if let defaultValue = defaultValue {
            attr.defaultValue = defaultValue
        }
        return attr
    }
}

// MARK: - Managed Object Subclasses

@objc(CachedArtifact)
class CachedArtifact: NSManagedObject {
    @NSManaged var id: Int64
    @NSManaged var userId: Int64
    @NSManaged var artifactType: String
    @NSManaged var title: String
    @NSManaged var payload: Data?
    @NSManaged var createdAt: Date
    @NSManaged var syncStatus: String

    func update(from artifact: Artifact) {
        self.id = Int64(artifact.id)
        self.userId = Int64(artifact.userId)
        self.artifactType = artifact.artifactType.rawValue
        self.title = artifact.title
        self.createdAt = artifact.createdAt
        self.syncStatus = "synced"
        // Encode payload as JSON data
        if let encoded = try? JSONEncoder().encode(artifact.payload) {
            self.payload = encoded
        }
    }

    func toArtifact() -> Artifact? {
        guard let payloadData = payload,
              let decodedPayload = try? JSONDecoder().decode([String: AnyCodable].self, from: payloadData),
              let artifactType = ArtifactType(rawValue: artifactType) else {
            return nil
        }

        return Artifact(
            id: Int(id),
            userId: Int(userId),
            artifactType: artifactType,
            title: title,
            payload: decodedPayload,
            createdAt: createdAt
        )
    }
}

@objc(CachedGrocerySession)
class CachedGrocerySession: NSManagedObject {
    @NSManaged var id: Int64
    @NSManaged var status: String
    @NSManaged var items: Data?
    @NSManaged var itemsChecked: Int16
    @NSManaged var totalItems: Int16
    @NSManaged var storeName: String?
    @NSManaged var createdAt: Date
    @NSManaged var updatedAt: Date?
    @NSManaged var syncStatus: String

    func update(from session: GrocerySession) {
        self.id = Int64(session.id)
        self.status = session.status.rawValue
        self.itemsChecked = Int16(session.itemsChecked)
        self.totalItems = Int16(session.itemsTotal)
        self.storeName = session.storeName
        self.createdAt = Date()
        self.updatedAt = Date()
        self.syncStatus = "synced"
        if let encoded = try? JSONEncoder().encode(session.items) {
            self.items = encoded
        }
    }

    func toGrocerySession() -> GrocerySession? {
        guard let itemsData = items,
              let decodedItems = try? JSONDecoder().decode([GrocerySessionItem].self, from: itemsData),
              let sessionStatus = GrocerySession.SessionStatus(rawValue: status) else {
            return nil
        }
        // Use full Codable round-trip via JSON for clean construction
        let json: [String: Any] = [
            "id": Int(id),
            "status": status,
            "items": (try? JSONSerialization.jsonObject(with: itemsData)) ?? [],
            "items_total": Int(totalItems),
            "items_checked": Int(itemsChecked),
            "auto_add_to_pantry": true,
            "store_name": storeName as Any,
        ]
        guard let data = try? JSONSerialization.data(withJSONObject: json),
              var session = try? JSONDecoder().decode(GrocerySession.self, from: data) else {
            return nil
        }
        return session
    }
}

@objc(CachedBriefing)
class CachedBriefing: NSManagedObject {
    @NSManaged var dateKey: String
    @NSManaged var content: Data?
    @NSManaged var fetchedAt: Date

    func update(from briefing: DailyBriefingResponse) {
        let formatter = DateFormatter()
        formatter.dateFormat = "yyyy-MM-dd"
        self.dateKey = formatter.string(from: Date())
        self.fetchedAt = Date()
        if let encoded = try? JSONEncoder().encode(briefing) {
            self.content = encoded
        }
    }

    func toBriefing() -> DailyBriefingResponse? {
        guard let data = content else { return nil }
        return try? JSONDecoder().decode(DailyBriefingResponse.self, from: data)
    }
}

@objc(CachedProfile)
class CachedProfile: NSManagedObject {
    @NSManaged var userId: Int64
    @NSManaged var profileData: Data?
    @NSManaged var updatedAt: Date

    func update(from profile: UserProfileDTO) {
        self.updatedAt = Date()
        if let encoded = try? JSONEncoder().encode(profile) {
            self.profileData = encoded
        }
    }

    func toProfile() -> UserProfileDTO? {
        guard let data = profileData else { return nil }
        return try? JSONDecoder().decode(UserProfileDTO.self, from: data)
    }
}

@objc(CachedSuggestion)
class CachedSuggestion: NSManagedObject {
    @NSManaged var id: String
    @NSManaged var content: Data?
    @NSManaged var fetchedAt: Date
    @NSManaged var dismissed: Bool

    func update(from suggestion: Suggestion) {
        self.id = suggestion.id
        self.fetchedAt = Date()
        self.dismissed = false
        if let encoded = try? JSONEncoder().encode(suggestion) {
            self.content = encoded
        }
    }

    func toSuggestion() -> Suggestion? {
        guard let data = content else { return nil }
        return try? JSONDecoder().decode(Suggestion.self, from: data)
    }
}
