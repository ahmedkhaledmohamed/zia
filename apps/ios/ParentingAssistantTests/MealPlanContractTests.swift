import XCTest
#if canImport(ZiaModels)
@testable import ZiaModels
#else
@testable import ParentingAssistant
#endif

final class MealPlanContractTests: XCTestCase {
    private func packet() throws -> [String: Any] {
        #if SWIFT_PACKAGE
        let url = try XCTUnwrap(Bundle.module.url(forResource: "meal_plan_contract", withExtension: "json",
                                                  subdirectory: "Fixtures"))
        #else
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .appendingPathComponent("Fixtures/meal_plan_contract.json")
        #endif
        return try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
    }

    private func response() throws -> MealPlanResponse {
        let meta = try XCTUnwrap(packet()["meta"])
        return try JSONDecoder().decode(MealPlanResponse.self,
                                       from: JSONSerialization.data(withJSONObject: meta))
    }

    func testBackendContractPreservesRecipeServingsAndMeasuredShoppingAmounts() throws {
        let result = try response()
        let plan = try XCTUnwrap(result.mealPlan)
        XCTAssertEqual(plan.meals.first?.recipe_id, "rice-beans")
        XCTAssertEqual(plan.meals.first?.servings, 6)
        XCTAssertEqual(result.days.first?.recipe_id, "rice-beans")
        XCTAssertEqual(result.grocery?.sessionItems.first?.quantity, 0.75)
        XCTAssertEqual(result.missingGrocery?.sessionItems.first?.quantity, 0.5)
        XCTAssertNil(result.grocery?.sessionItems.last?.quantity)
    }

    func testSavedArtifactRoundTripPreservesStructureInsteadOfEncodingNull() throws {
        let result = try response()
        let plan = try XCTUnwrap(result.mealPlan)
        let payload = try plan.artifactPayload(planText: "Dinner")
        let saved = Artifact(id: 12, userId: 1, artifactType: .mealPlan,
                             title: "Dinner", payload: payload, createdAt: Date())
        let data = try JSONEncoder().encode(saved)
        let decoded = try JSONDecoder().decode(Artifact.self, from: data)
        let restored = try XCTUnwrap(decoded.structuredMealPlan)
        XCTAssertEqual(restored.meals.first?.recipe_id, "rice-beans")
        XCTAssertEqual(restored.groceryList.sessionItems.first?.quantity, 0.75)
        XCTAssertNil(restored.groceryList.sessionItems.last?.quantity)
    }

    func testStructuredPlanIsAuthoritativeOverLegacyAliases() throws {
        var meta = try XCTUnwrap(packet()["meta"] as? [String: Any])
        meta["grocery"] = ["aisles": ["pantry": ["wrong groceries"]]]
        meta["days"] = [["title": "Wrong meal", "description": "", "metadata": ""]]
        let result = try JSONDecoder().decode(MealPlanResponse.self,
                                              from: JSONSerialization.data(withJSONObject: meta))
        XCTAssertEqual(result.days.first?.recipe_id, "rice-beans")
        XCTAssertEqual(result.grocery?.sessionItems.first?.name, "rice")
    }

    func testDifferentUnitsHaveDistinctShoppingIdentityAndUnknownsRemainUnknown() {
        let cup = GrocerySessionItem(name: "rice", quantity: 0.75, unit: "cup")
        let grams = GrocerySessionItem(name: "rice", quantity: 200, unit: "g")
        XCTAssertNotEqual(cup.id, grams.id)
        let unknown = GroceryList(aisles: ["pantry": ["salt"]]).sessionItems[0]
        XCTAssertNil(unknown.quantity)
    }

    func testPreviousBackendRemainsReadableWithoutInventingStructure() throws {
        let data = Data(#"{"grocery":{"aisles":{"pantry":["rice"]}}}"#.utf8)
        let result = try JSONDecoder().decode(MealPlanResponse.self, from: data)
        XCTAssertNil(result.mealPlan)
        XCTAssertTrue(result.days.isEmpty)
        XCTAssertNil(result.grocery?.sessionItems.first?.quantity)
    }

    func testSharedGrocerySessionContractPreservesFractionsAndUnknowns() throws {
        #if SWIFT_PACKAGE
        let url = try XCTUnwrap(Bundle.module.url(forResource: "grocery_session_contract",
                                                  withExtension: "json", subdirectory: "Fixtures"))
        #else
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .appendingPathComponent("Fixtures/grocery_session_contract.json")
        #endif
        let session = try JSONDecoder().decode(GrocerySession.self, from: Data(contentsOf: url))
        XCTAssertEqual(session.items.count, 3)
        XCTAssertEqual(session.items[0].quantity, 0.75)
        XCTAssertEqual(session.items[1].quantity, 1.5)
        XCTAssertNil(session.items[2].quantity)
        XCTAssertEqual(session.artifactId, 12)
    }
    func testSaveRequestPreservesOperationIdentityOnRetry() throws {
        let id = try XCTUnwrap(UUID(uuidString: "ccf8e781-a940-4552-80a0-a347d2508e07"))
        let request = ArtifactCreateRequest(artifactType: .mealPlan, title: "Dinner", payload: [:], requestId: id)
        let first = try JSONEncoder().encode(request)
        let second = try JSONEncoder().encode(request)
        let firstObject = try XCTUnwrap(JSONSerialization.jsonObject(with: first) as? NSDictionary)
        let secondObject = try XCTUnwrap(JSONSerialization.jsonObject(with: second) as? NSDictionary)
        XCTAssertEqual(firstObject, secondObject)
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: first) as? [String: Any])
        XCTAssertEqual(UUID(uuidString: try XCTUnwrap(json["request_id"] as? String)), id)
    }

    private func weekFixture() throws -> [String: Any] {
        #if SWIFT_PACKAGE
        let url = try XCTUnwrap(Bundle.module.url(forResource: "meal_week_contract", withExtension: "json", subdirectory: "Fixtures"))
        #else
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent().appendingPathComponent("Fixtures/meal_week_contract.json")
        #endif
        return try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
    }

    func testDatedWeekKeepsCalendarGapsAndTheSavedShoppingIdentity() throws {
        let raw = try XCTUnwrap(weekFixture()["saved_week"])
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        let week = try decoder.decode(MealWeekSnapshot.self, from: JSONSerialization.data(withJSONObject: raw))
        XCTAssertEqual(week.artifact.id, 24)
        XCTAssertEqual(week.sourceArtifactId, 12)
        XCTAssertNil(week.previousArtifactId)
        XCTAssertEqual(week.mealDates.map(\.day), [1, 3])
        XCTAssertEqual(week.mealDates.map(\.date), ["2026-10-26", "2026-10-28"])
        let plan = try XCTUnwrap(week.artifact.structuredMealPlan)
        XCTAssertEqual(plan.groceries[0].quantity, 0.75)
        XCTAssertNil(plan.groceries[1].quantity)
        XCTAssertNil(week.artifact.payload["_zia_week"])
    }

    func testDatedWeekPreviewPreservesUnknownVersusAbsentQuantities() throws {
        let raw = try XCTUnwrap(weekFixture()["preview"])
        let preview = try JSONDecoder().decode(MealWeekPreview.self, from: JSONSerialization.data(withJSONObject: raw))
        XCTAssertEqual(preview.previewHash.count, 64)
        XCTAssertNil(preview.expectedArtifactId)
        let salt = try XCTUnwrap(preview.shoppingChanges.first { $0.name == "salt" })
        XCTAssertFalse(salt.wasPresent)
        XCTAssertTrue(salt.isPresent)
        XCTAssertNil(salt.after)
        XCTAssertEqual(preview.shoppingPolicy, "preserve_existing_trips")
    }

}
