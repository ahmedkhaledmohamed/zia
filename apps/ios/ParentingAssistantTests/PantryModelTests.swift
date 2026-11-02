import XCTest
#if canImport(ZiaModels)
@testable import ZiaModels
#else
@testable import ParentingAssistant
#endif

final class PantryModelTests: XCTestCase {

    func testPantryItemCodableExcludesId() throws {
        let item = PantryItem(name: "Chicken Breast", quantity: 2.0, unit: "lbs")

        let data = try JSONEncoder().encode(item)
        let json = try JSONSerialization.jsonObject(with: data) as! [String: Any]

        // id should NOT be in the encoded output (CodingKeys excludes it)
        XCTAssertNil(json["id"])
        XCTAssertEqual(json["name"] as? String, "Chicken Breast")
        XCTAssertEqual(json["quantity"] as? Double, 2.0)
        XCTAssertEqual(json["unit"] as? String, "lbs")
    }

    func testPantryToServerFormat() {
        let pantry = Pantry(items: [
            PantryItem(name: "Rice", quantity: 1, unit: "bag"),
            PantryItem(name: "Olive Oil")
        ])

        let serverDict = pantry.toServerFormat()
        let items = serverDict["items"] as? [[String: Any]]

        XCTAssertNotNil(items)
        XCTAssertEqual(items?.count, 2)

        let first = items?[0]
        XCTAssertEqual(first?["name"] as? String, "Rice")
        XCTAssertEqual(first?["quantity"] as? Double, 1.0)
        XCTAssertEqual(first?["unit"] as? String, "bag")

        // Second item has no quantity/unit
        let second = items?[1]
        XCTAssertEqual(second?["name"] as? String, "Olive Oil")
        XCTAssertNil(second?["quantity"])
        XCTAssertNil(second?["unit"])
    }

    func testPantryFromServerFormat() {
        let dict: [String: Any] = [
            "items": [
                ["name": "Pasta", "quantity": 3.0, "unit": "boxes"],
                ["name": "Tomato Sauce"]
            ],
            "last_updated": "2026-04-01T12:00:00Z"
        ]

        let pantry = Pantry.fromServerFormat(dict)

        XCTAssertEqual(pantry.items.count, 2)
        XCTAssertEqual(pantry.items[0].name, "Pasta")
        XCTAssertEqual(pantry.items[0].quantity, 3.0)
        XCTAssertEqual(pantry.items[0].unit, "boxes")
        XCTAssertEqual(pantry.items[1].name, "Tomato Sauce")
        XCTAssertNotNil(pantry.lastUpdated)
    }

    func testCommonUnitsExists() {
        let units = PantryItem.commonUnits

        XCTAssertFalse(units.isEmpty)
        XCTAssertTrue(units.contains("cup"))
        XCTAssertTrue(units.contains("lbs"))
        XCTAssertTrue(units.contains("bag"))
        XCTAssertTrue(units.contains("ounce"))
    }
}

extension PantryModelTests {
    func testQuantitiesUseTheDecimalSeparatorWithoutLosingFractions() {
        XCTAssertEqual(PantryItem.parseQuantity("2,5", locale: Locale(identifier: "de_DE")), 2.5)
        XCTAssertEqual(PantryItem.parseQuantity("3,75", locale: Locale(identifier: "fr_FR")), 3.75)
        XCTAssertEqual(PantryItem.parseQuantity("2.5", locale: Locale(identifier: "en_US")), 2.5)
        XCTAssertEqual(PantryItem.parseQuantity("2.5", locale: Locale(identifier: "de_DE")), 2.5)
        XCTAssertEqual(PantryItem.parseQuantity("0", locale: Locale(identifier: "en_US")), 0)
    }

    func testInvalidQuantitiesCannotSilentlyBecomeStoredNumbers() {
        for value in ["", "  ", "-1", "NaN", "inf", "2 cups", "1.2.3", "1,000"] {
            XCTAssertNil(PantryItem.parseQuantity(value, locale: Locale(identifier: "en_US")), value)
        }
    }

}
