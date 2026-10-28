import XCTest
@testable import ParentingAssistant

final class ProfileModelTests: XCTestCase {

    func testKidCodableRoundTrip() throws {
        let kid = Kid(name: "Emma", ageYears: 4, bedtime: "19:30")

        let data = try JSONEncoder().encode(kid)
        let decoded = try JSONDecoder().decode(Kid.self, from: data)

        XCTAssertEqual(decoded.name, "Emma")
        XCTAssertEqual(decoded.ageYears, 4)
        XCTAssertEqual(decoded.bedtime, "19:30")
    }

    func testHouseholdProfileEncoding() throws {
        let household = HouseholdProfile(
            adults: [Adult(name: "Ahmed", role: "parent")],
            kids: [Kid(name: "Liam", ageYears: 2)],
            notes: "Early risers"
        )

        let data = try JSONEncoder().encode(household)
        let json = try JSONSerialization.jsonObject(with: data) as! [String: Any]

        XCTAssertNotNil(json["adults"])
        XCTAssertNotNil(json["kids"])
        XCTAssertEqual(json["notes"] as? String, "Early risers")
    }

    func testAdultDefaults() throws {
        let adult = Adult(name: "Me", role: "parent")

        XCTAssertEqual(adult.name, "Me")
        XCTAssertEqual(adult.role, "parent")
        XCTAssertNotNil(adult.id) // UUID auto-generated
    }

    func testDietPreferencesEncoding() throws {
        let prefs = DietPreferences(
            allergies: ["peanuts", "shellfish"],
            avoidIngredients: ["msg"],
            preferredCuisines: ["italian"],
            dietStyle: "omnivore"
        )

        let data = try JSONEncoder().encode(prefs)
        let json = try JSONSerialization.jsonObject(with: data) as! [String: Any]

        XCTAssertEqual(json["allergies"] as? [String], ["peanuts", "shellfish"])
        XCTAssertEqual(json["avoid_ingredients"] as? [String], ["msg"])
        XCTAssertEqual(json["preferred_cuisines"] as? [String], ["italian"])
        XCTAssertEqual(json["diet_style"] as? String, "omnivore")
    }

    func testMissingOptionalFieldsDoNotCrash() throws {
        // Minimal JSON with no optional fields
        let json = """
        {
            "adults": [],
            "kids": []
        }
        """.data(using: .utf8)!

        let household = try JSONDecoder().decode(HouseholdProfile.self, from: json)

        XCTAssertTrue(household.adults.isEmpty)
        XCTAssertTrue(household.kids.isEmpty)
        XCTAssertNil(household.notes)

        // Even an empty object should decode (custom init handles missing keys)
        let emptyJson = "{}".data(using: .utf8)!
        let emptyHousehold = try JSONDecoder().decode(HouseholdProfile.self, from: emptyJson)
        XCTAssertTrue(emptyHousehold.adults.isEmpty)
        XCTAssertTrue(emptyHousehold.kids.isEmpty)
    }
}
