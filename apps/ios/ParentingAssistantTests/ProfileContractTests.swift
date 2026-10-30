import XCTest
#if SWIFT_PACKAGE
@testable import ZiaModels
#endif

final class ProfileContractTests: XCTestCase {
    private func fixture() throws -> [String: Any] {
        #if SWIFT_PACKAGE
        let url = try XCTUnwrap(Bundle.module.url(forResource: "profile_context_contract", withExtension: "json", subdirectory: "Fixtures"))
        #else
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent().appendingPathComponent("Fixtures/profile_context_contract.json")
        #endif
        return try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
    }

    func testLegacyCountAndInfantAgeSurviveHouseholdEditing() throws {
        let raw = try fixture()
        let profile = try JSONDecoder().decode(UserProfileDTO.self, from: JSONSerialization.data(withJSONObject: try XCTUnwrap(raw["before"])))
        var household = try XCTUnwrap(profile.household)
        XCTAssertEqual(household.adults.count, 2)
        XCTAssertEqual(household.kids.first?.ageYears, 0)
        household.notes = "Edited synthetic note"
        let result = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(household)) as? [String: Any])
        XCTAssertEqual(result["adults"] as? Int, 2)
        XCTAssertEqual(result["extra"] as? String, "preserve")
        let children = try XCTUnwrap(result["kids"] as? [[String: Any]])
        XCTAssertEqual(children.first?["age"] as? Double, 0.5)
        XCTAssertNil(children.first?["age_years"])
        XCTAssertEqual(children.first?["extra"] as? String, "preserve")
        household.notes = nil
        let cleared = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(household)) as? [String: Any])
        XCTAssertTrue(cleared["notes"] is NSNull)
    }

    func testCanonicalEmptyAdultsAndUnknownFieldsRoundTrip() throws {
        let value = try XCTUnwrap(try fixture()["canonical_household"])
        let household = try JSONDecoder().decode(HouseholdProfile.self, from: JSONSerialization.data(withJSONObject: value))
        let encoded = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(household)) as? NSDictionary)
        XCTAssertEqual(encoded, value as? NSDictionary)
    }

    func testReviewReceiptAndRequestUseTheProducerContract() throws {
        let raw = try fixture()
        let profile = try JSONDecoder().decode(UserProfileDTO.self, from: JSONSerialization.data(withJSONObject: try XCTUnwrap(raw["after"])))
        XCTAssertEqual(profile.contextReviews, ["meals": true, "routines": false])
        XCTAssertEqual(profile.contextRevision, profile.contextWriteReceipt?.appliedRevision)
        XCTAssertEqual(profile.contextWriteReceipt?.isCurrent, true)
        let request = try JSONDecoder().decode(ProfileUpdateRequest.self, from: JSONSerialization.data(withJSONObject: try XCTUnwrap(raw["request"])))
        let roundTrip = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(request)) as? [String: Any])
        let original = try XCTUnwrap(raw["request"] as? [String: Any])
        XCTAssertEqual(roundTrip as NSDictionary, original as NSDictionary)
        XCTAssertNil(roundTrip["household"])
        XCTAssertNil(roundTrip["schedule"])
        XCTAssertEqual(profile.household?.adults.count, 2)
    }

    func testMalformedAgeOrAdultShapeFailsRatherThanClearingMembers() throws {
        for json in [#"{"adults":true}"#, #"{"adults":-1}"#, #"{"kids":[{"age_years":true}]}"#] {
            XCTAssertThrowsError(try JSONDecoder().decode(HouseholdProfile.self, from: Data(json.utf8)))
        }
    }
    private func contextProfile() throws -> UserProfileDTO {
        try JSONDecoder().decode(UserProfileDTO.self, from: JSONSerialization.data(withJSONObject: try XCTUnwrap(try fixture()["before"])))
    }

    func testMealDraftRequiresReviewAndPreservesInfantAndSkippedBedtime() throws {
        let profile = try contextProfile()
        var draft = try HouseholdContextDraft(profile: profile, task: .meals)
        XCTAssertEqual(draft.allergies, ["Peanuts"])
        XCTAssertEqual(draft.avoidIngredients, ["sesame"])
        XCTAssertThrowsError(try draft.patch(task: .meals, completeOnboarding: true, requestId: UUID()))
        draft.exclusionsConfirmed = true
        let patch = try draft.patch(task: .meals, completeOnboarding: true, requestId: UUID())
        XCTAssertNil(patch.schedule)
        XCTAssertEqual(patch.reviewContext, ["meals"])
        XCTAssertEqual(patch.expectedContextRevision, profile.contextRevision)
        XCTAssertEqual(patch.preferences?["onboarding_completed"]?.value as? Bool, true)
        let household = try XCTUnwrap(patch.household)
        let raw = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(household)) as? [String: Any])
        XCTAssertEqual(raw["adults"] as? Int, 2)
        XCTAssertEqual((raw["kids"] as? [[String: Any]])?.first?["age"] as? Double, 0.5)
        XCTAssertEqual((raw["kids"] as? [[String: Any]])?.first?["extra"] as? String, "preserve")
    }

    func testRoutineDraftDoesNotReadOrReplaceMalformedFoodContext() throws {
        var profile = try contextProfile()
        profile.preferences?["diet"] = AnyCodable(["allergies": AnyCodable(123)])
        profile.schedule?["bedtime"] = AnyCodable(["wind_down_minutes": AnyCodable(45)])
        let draft = try HouseholdContextDraft(profile: profile, task: .routines)
        let patch = try draft.patch(task: .routines, completeOnboarding: false, requestId: UUID())
        XCTAssertNil(patch.preferences)
        XCTAssertEqual(patch.reviewContext, ["routines"])
        let bedtime = try XCTUnwrap(patch.schedule?["bedtime"]?.value as? [String: AnyCodable])
        XCTAssertEqual(bedtime["weekday"]?.value as? String, "8:00 PM")
        XCTAssertEqual(bedtime["wind_down_minutes"]?.value as? Int, 45)
    }

    func testChoreAndOptionalBedtimeEditorDoNotFabricateSchedule() throws {
        var profile = try contextProfile()
        profile.schedule = [:]
        let chores = try HouseholdContextDraft(profile: profile, task: .chores)
        let patch = try chores.patch(task: .chores, completeOnboarding: true, requestId: UUID())
        XCTAssertNil(patch.schedule)
        XCTAssertEqual(patch.reviewContext, [])
        XCTAssertNil(patch.preferences?["diet"])
        var all = try HouseholdContextDraft(profile: profile, task: .all)
        XCTAssertFalse(all.setBedtime)
        all.exclusionsConfirmed = true
        XCTAssertNil(try all.patch(task: .all, completeOnboarding: false, requestId: UUID()).schedule)
    }

    func testReviewedRemovalsClearLegacyAliasesAndResetAcknowledgment() throws {
        let profile = try contextProfile()
        var draft = try HouseholdContextDraft(profile: profile, task: .meals)
        draft.exclusionsConfirmed = true
        draft.allergies = []
        XCTAssertFalse(draft.exclusionsConfirmed)
        draft.avoidIngredients = []
        draft.exclusionsConfirmed = true
        let patch = try draft.patch(task: .meals, completeOnboarding: false, requestId: UUID())
        let prefs = try XCTUnwrap(patch.preferences)
        XCTAssertEqual((prefs["allergies"]?.value as? [AnyCodable])?.count, 0)
        XCTAssertEqual((prefs["avoid_ingredients"]?.value as? [AnyCodable])?.count, 0)
        let diet = try XCTUnwrap(prefs["diet"]?.value as? [String: AnyCodable])
        XCTAssertEqual((diet["allergies"]?.value as? [AnyCodable])?.count, 0)
        XCTAssertEqual((diet["avoid_ingredients"]?.value as? [AnyCodable])?.count, 0)
        XCTAssertNotNil(diet["preferred_cuisines"])
    }

    func testPendingContextSaveRoundTripsTheExactRequest() throws {
        var draft = try HouseholdContextDraft(profile: contextProfile(), task: .meals)
        draft.exclusionsConfirmed = true
        draft.children[0].age = "0,5"
        let request = try draft.patch(task: .meals, completeOnboarding: true, requestId: UUID())
        let original = PendingHouseholdContextSave(task: .meals, request: request, attempted: true)
        let encoder = JSONEncoder()
        let restored = try JSONDecoder().decode(PendingHouseholdContextSave.self, from: encoder.encode(original))
        XCTAssertEqual(restored.request.requestId, original.request.requestId)
        XCTAssertTrue(restored.attempted)
        XCTAssertEqual(try JSONSerialization.jsonObject(with: encoder.encode(original.request)) as? NSDictionary,
            try JSONSerialization.jsonObject(with: encoder.encode(restored.request)) as? NSDictionary)
    }

    func testInvalidMembersTimesAndCrossTaskDraftAreRejected() throws {
        var draft = try HouseholdContextDraft(profile: contextProfile(), task: .routines)
        draft.weekdayBedtime = "not a time"
        XCTAssertThrowsError(try draft.patch(task: .routines, completeOnboarding: false, requestId: UUID()))
        draft.weekdayBedtime = "20:00"
        draft.children[0].age = "unknown"
        XCTAssertThrowsError(try draft.patch(task: .routines, completeOnboarding: false, requestId: UUID()))
        XCTAssertThrowsError(try draft.patch(task: .meals, completeOnboarding: false, requestId: UUID()))
    }

}
