import Foundation

/// Status of a conversation
enum ConversationStatus: String, Codable {
    case active = "active"
    case archived = "archived"
}

/// A chat conversation/session for multi-turn memory
struct Conversation: Codable, Identifiable {
    let id: Int
    let title: String?
    let status: String
    let messageCount: Int
    let lastMessageAt: Date?
    let createdAt: Date?

    enum CodingKeys: String, CodingKey {
        case id
        case title
        case status
        case messageCount = "message_count"
        case lastMessageAt = "last_message_at"
        case createdAt = "created_at"
    }
}

/// A message in a conversation
struct ConversationMessage: Codable, Identifiable {
    let id: Int
    let role: String
    let content: String
    let intent: String?
    let artifactId: Int?
    let createdAt: Date?

    enum CodingKeys: String, CodingKey {
        case id
        case role
        case content
        case intent
        case artifactId = "artifact_id"
        case createdAt = "created_at"
    }
}
