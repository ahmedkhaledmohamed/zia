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
}
