import XCTest
@testable import ParentingAssistant

final class ConversationModelTests: XCTestCase {

    func testConversationCodable() throws {
        let json = """
        {
            "id": 42,
            "title": "Meal Planning Help",
            "status": "active",
            "message_count": 8,
            "last_message_at": "2026-04-01T18:30:00Z",
            "created_at": "2026-04-01T17:00:00Z"
        }
        """.data(using: .utf8)!

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        let convo = try decoder.decode(Conversation.self, from: json)

        XCTAssertEqual(convo.id, 42)
        XCTAssertEqual(convo.title, "Meal Planning Help")
        XCTAssertEqual(convo.status, "active")
        XCTAssertEqual(convo.messageCount, 8)
        XCTAssertNotNil(convo.lastMessageAt)
        XCTAssertNotNil(convo.createdAt)
    }

    func testMessageRoleRawValues() {
        // ConversationStatus enum has raw values
        XCTAssertEqual(ConversationStatus.active.rawValue, "active")
        XCTAssertEqual(ConversationStatus.archived.rawValue, "archived")
        XCTAssertNil(ConversationStatus(rawValue: "deleted"))
    }

    func testConversationDetailDecoding() throws {
        let json = """
        {
            "id": 10,
            "role": "assistant",
            "content": "Here is your meal plan for the week.",
            "intent": "meals",
            "artifact_id": 5,
            "created_at": "2026-04-01T18:31:00Z"
        }
        """.data(using: .utf8)!

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        let message = try decoder.decode(ConversationMessage.self, from: json)

        XCTAssertEqual(message.id, 10)
        XCTAssertEqual(message.role, "assistant")
        XCTAssertEqual(message.content, "Here is your meal plan for the week.")
        XCTAssertEqual(message.intent, "meals")
        XCTAssertEqual(message.artifactId, 5)
        XCTAssertNotNil(message.createdAt)
    }
}
