import XCTest
@testable import ParentingAssistant

final class ArtifactModelTests: XCTestCase {

    func testArtifactTypeRawValues() {
        XCTAssertEqual(ArtifactType.mealPlan.rawValue, "meal_plan")
        XCTAssertEqual(ArtifactType.bedtimeRoutine.rawValue, "bedtime_routine")
        XCTAssertEqual(ArtifactType.choreSchedule.rawValue, "chore_schedule")
    }

    func testArtifactDecodingFromJSON() throws {
        let json = """
        {
            "id": 1,
            "user_id": 42,
            "artifact_type": "meal_plan",
            "title": "Weekly Dinner Plan",
            "payload": {"days": 5},
            "created_at": "2026-04-01T12:00:00Z"
        }
        """.data(using: .utf8)!

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        let artifact = try decoder.decode(Artifact.self, from: json)

        XCTAssertEqual(artifact.id, 1)
        XCTAssertEqual(artifact.userId, 42)
        XCTAssertEqual(artifact.artifactType, .mealPlan)
        XCTAssertEqual(artifact.title, "Weekly Dinner Plan")
    }

    func testArtifactCreateRequestEncoding() throws {
        let request = ArtifactCreateRequest(
            artifactType: .bedtimeRoutine,
            title: "Bedtime",
            payload: ["steps": AnyCodable(3)]
        )

        let data = try JSONEncoder().encode(request)
        let json = try JSONSerialization.jsonObject(with: data) as! [String: Any]

        XCTAssertEqual(json["artifact_type"] as? String, "bedtime_routine")
        XCTAssertEqual(json["title"] as? String, "Bedtime")
    }

    func testArtifactTypeFromInvalidRawValue() {
        XCTAssertNil(ArtifactType(rawValue: "invalid_type"))
    }
}
