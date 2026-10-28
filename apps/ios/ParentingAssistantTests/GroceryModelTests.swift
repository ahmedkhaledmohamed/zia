import XCTest
#if canImport(ZiaModels)
@testable import ZiaModels
#else
@testable import ParentingAssistant
#endif

final class GroceryModelTests: XCTestCase {

    func testGroceryItemCodableRoundTrip() throws {
        let item = GroceryItem(name: "Apples", aisle: "Produce")
        let data = try JSONEncoder().encode(item)
        let decoded = try JSONDecoder().decode(GroceryItem.self, from: data)
        XCTAssertEqual(decoded.name, "Apples")
        XCTAssertEqual(decoded.aisle, "Produce")
    }

    func testGroceryItemExcludesIdFromEncoding() throws {
        let item = GroceryItem(name: "Milk", aisle: "Dairy")
        let data = try JSONEncoder().encode(item)
        let json = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        XCTAssertNil(json["id"], "id should not be encoded")
        XCTAssertNotNil(json["name"])
        XCTAssertNotNil(json["aisle"])
    }

    func testGrocerySessionItemDefaults() {
        let item = GrocerySessionItem(name: "Bread")
        XCTAssertEqual(item.name, "Bread")
        XCTAssertEqual(item.aisle, "Other")
        XCTAssertEqual(item.quantity, 1)
        XCTAssertFalse(item.checked)
        XCTAssertFalse(item.skipped)
    }

    func testGrocerySessionItemIdentity() {
        let item = GrocerySessionItem(name: "Eggs", aisle: "Dairy")
        XCTAssertEqual(item.id, "Eggs|")
    }

    func testGrocerySessionDecodingFromJSON() throws {
        let json = """
        {
            "id": 1,
            "artifact_id": null,
            "status": "in_progress",
            "started_at": null,
            "items": [
                {"name": "Apples", "aisle": "Produce", "quantity": 3, "unit": "lb", "checked": false, "skipped": false}
            ],
            "items_total": 1,
            "items_checked": 0,
            "auto_add_to_pantry": true,
            "store_name": "Whole Foods"
        }
        """.data(using: .utf8)!

        let session = try JSONDecoder().decode(GrocerySession.self, from: json)
        XCTAssertEqual(session.id, 1)
        XCTAssertEqual(session.status, .inProgress)
        XCTAssertEqual(session.items.count, 1)
        XCTAssertEqual(session.items.first?.name, "Apples")
        XCTAssertEqual(session.storeName, "Whole Foods")
    }

    func testGrocerySessionProgressPercent() throws {
        let json = """
        {
            "id": 1,
            "status": "in_progress",
            "items": [],
            "items_total": 10,
            "items_checked": 3,
            "auto_add_to_pantry": true
        }
        """.data(using: .utf8)!

        let session = try JSONDecoder().decode(GrocerySession.self, from: json)
        XCTAssertEqual(session.progressPercent, 30.0, accuracy: 0.1)
    }

    func testGrocerySessionProgressPercentZeroItems() throws {
        let json = """
        {
            "id": 1,
            "status": "in_progress",
            "items": [],
            "items_total": 0,
            "items_checked": 0,
            "auto_add_to_pantry": true
        }
        """.data(using: .utf8)!

        let session = try JSONDecoder().decode(GrocerySession.self, from: json)
        XCTAssertEqual(session.progressPercent, 0.0)
    }
}
