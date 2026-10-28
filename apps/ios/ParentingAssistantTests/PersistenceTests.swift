import XCTest
@testable import ParentingAssistant

final class PersistenceTests: XCTestCase {

    func testInMemoryPersistenceControllerCreates() {
        let controller = PersistenceController(inMemory: true)
        XCTAssertNotNil(controller.container)
        XCTAssertNotNil(controller.viewContext)
    }

    func testNewBackgroundContextCreates() {
        let controller = PersistenceController(inMemory: true)
        let bgContext = controller.newBackgroundContext()
        XCTAssertNotNil(bgContext)
    }

    func testClearAllCachesDoesNotCrash() {
        let controller = PersistenceController(inMemory: true)
        controller.clearAllCaches()
        // Should not throw or crash
    }

    func testModelHasExpectedEntities() {
        let controller = PersistenceController(inMemory: true)
        let model = controller.container.managedObjectModel
        let entityNames = model.entities.compactMap { $0.name }

        XCTAssertTrue(entityNames.contains("CachedArtifact"))
        XCTAssertTrue(entityNames.contains("CachedGrocerySession"))
        XCTAssertTrue(entityNames.contains("CachedBriefing"))
        XCTAssertTrue(entityNames.contains("CachedProfile"))
        XCTAssertTrue(entityNames.contains("CachedSuggestion"))
        XCTAssertTrue(entityNames.contains("PendingOperation"))
    }

    func testCachedArtifactEntityHasExpectedAttributes() {
        let controller = PersistenceController(inMemory: true)
        let model = controller.container.managedObjectModel
        guard let entity = model.entitiesByName["CachedArtifact"] else {
            XCTFail("CachedArtifact entity not found")
            return
        }
        let attrNames = entity.attributesByName.keys.sorted()
        XCTAssertTrue(attrNames.contains("id"))
        XCTAssertTrue(attrNames.contains("artifactType"))
        XCTAssertTrue(attrNames.contains("title"))
        XCTAssertTrue(attrNames.contains("payload"))
        XCTAssertTrue(attrNames.contains("createdAt"))
        XCTAssertTrue(attrNames.contains("syncStatus"))
    }

    func testPendingOperationEntityExists() {
        let controller = PersistenceController(inMemory: true)
        let model = controller.container.managedObjectModel
        guard let entity = model.entitiesByName["PendingOperation"] else {
            XCTFail("PendingOperation entity not found")
            return
        }
        let attrNames = entity.attributesByName.keys
        XCTAssertTrue(attrNames.contains("operationType"))
        XCTAssertTrue(attrNames.contains("endpoint"))
        XCTAssertTrue(attrNames.contains("idempotencyKey"))
        XCTAssertTrue(attrNames.contains("retryCount"))
    }
}
