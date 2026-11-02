import Foundation

struct ChoreOccurrence: Identifiable, Codable, Hashable {
    var id: UUID { UUID() }
    var name: String
    var at: Date

    enum CodingKeys: String, CodingKey {
        case name
        case at
    }
}

// Unified response format matching backend's plan_text field
struct ChoresFinalPayload: Codable {
    var plan_text: String
    var meta: [String: AnyCodable]?

    // Legacy fields for backwards compatibility (optional)
    var summary: String?
    var occurrences: [ChoreOccurrence]?

    // New structured schedule format
    var days: [ChoreScheduleDay]?
}

// MARK: - Weekly Chore Schedule Models

/// A single task in the chore schedule
struct ChoreTask: Identifiable, Codable, Hashable {
    let id: UUID
    let title: String
    let assignee: String?
    let durationMinutes: Int?

    init(id: UUID = UUID(), title: String, assignee: String? = nil, durationMinutes: Int? = nil) {
        self.id = id
        self.title = title
        self.assignee = assignee
        self.durationMinutes = durationMinutes
    }

    enum CodingKeys: String, CodingKey {
        case title
        case assignee
        case durationMinutes = "duration_minutes"
    }

    // Custom Codable implementation to handle UUID
    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.id = UUID()
        self.title = try container.decode(String.self, forKey: .title)
        self.assignee = try container.decodeIfPresent(String.self, forKey: .assignee)
        self.durationMinutes = try container.decodeIfPresent(Int.self, forKey: .durationMinutes)
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(title, forKey: .title)
        try container.encodeIfPresent(assignee, forKey: .assignee)
        try container.encodeIfPresent(durationMinutes, forKey: .durationMinutes)
    }
}

/// A single day in the weekly schedule
struct ChoreScheduleDay: Identifiable, Codable, Hashable {
    let id: UUID
    let label: String  // e.g., "Monday", "Week 1 - Monday"
    let date: Date?
    let tasks: [ChoreTask]

    init(id: UUID = UUID(), label: String, date: Date? = nil, tasks: [ChoreTask]) {
        self.id = id
        self.label = label
        self.date = date
        self.tasks = tasks
    }

    enum CodingKeys: String, CodingKey {
        case label
        case date
        case tasks
    }

    // Custom Codable implementation to handle UUID
    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.id = UUID()
        self.label = try container.decode(String.self, forKey: .label)
        self.date = try container.decodeIfPresent(Date.self, forKey: .date)
        self.tasks = try container.decode([ChoreTask].self, forKey: .tasks)
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(label, forKey: .label)
        try container.encodeIfPresent(date, forKey: .date)
        try container.encode(tasks, forKey: .tasks)
    }
}

/// Complete chore schedule structure
struct ChoreSchedule: Codable {
    let planText: String
    let days: [ChoreScheduleDay]
    let summary: String?

    enum CodingKeys: String, CodingKey {
        case planText = "plan_text"
        case days
        case summary
    }
}

extension Artifact {
    var structuredChoreDays: [ChoreScheduleDay]? {
        guard artifactType == .choreSchedule, let value = payload["days"],
              let data = try? JSONEncoder().encode(value) else { return nil }
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return try? decoder.decode([ChoreScheduleDay].self, from: data)
    }
}
