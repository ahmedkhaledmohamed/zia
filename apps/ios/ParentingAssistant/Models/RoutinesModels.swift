import Foundation

// MARK: - Routine Models (Step 24)
// Updated to match backend RoutineAgent response structure

struct RoutineStep: Identifiable, Codable, Hashable {
    var id: String { "\(timeLabel)-\(title)" }
    let timeLabel: String
    let title: String
    let description: String

    enum CodingKeys: String, CodingKey {
        case timeLabel = "time_label"
        case title
        case description
    }
}

/// Bedtime routine response from Routine agent
/// Used in AssistClient.generateBedtimeRoutine() completion handler
struct RoutineResponse: Codable {
    let steps: [RoutineStep]
    let totalDuration: Int?  // minutes

    enum CodingKeys: String, CodingKey {
        case steps
        case totalDuration = "total_duration"
    }
}

// Unified response format matching backend's plan_text field
struct RoutineFinalPayload: Codable {
    var plan_text: String
    var meta: [String: AnyCodable]?

    // Legacy fields for backwards compatibility (optional)
    var age: Int?

    // Step 42: Run Mode structured steps (parsed from "steps" key)
    var steps: [RoutineRunStep]?
    var totalDurationMinutes: Int?

    enum CodingKeys: String, CodingKey {
        case plan_text
        case meta
        case age
        case steps
        case totalDurationMinutes = "total_duration_minutes"
    }

    func artifactPayload() throws -> [String: AnyCodable] {
        try JSONDecoder().decode([String: AnyCodable].self, from: JSONEncoder().encode(self))
    }
}

extension Artifact {
    var runnableRoutineSteps: [RoutineRunStep] {
        guard artifactType == .bedtimeRoutine,
              let value = payload["steps"],
              let data = try? JSONEncoder().encode(value),
              let steps = try? JSONDecoder().decode([RoutineRunStep].self, from: data),
              !steps.isEmpty,
              steps.map(\.order) == Array(steps.indices),
              steps.allSatisfy({ (1...120).contains($0.durationMinutes)
                  && !$0.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty })
        else { return [] }
        return steps
    }
}

// MARK: - Run Mode Models (Step 42)

/// A step in a routine for Run Mode with timer and progress tracking
struct RoutineRunStep: Identifiable, Codable, Hashable {
    var id: Int { order }
    let order: Int
    let title: String
    let description: String
    let icon: String  // SF Symbol name
    let durationMinutes: Int

    enum CodingKeys: String, CodingKey {
        case order
        case title
        case description
        case icon
        case durationMinutes = "duration_minutes"
    }
}

/// Status of a routine run
enum RoutineRunStatus: String, Codable {
    case inProgress = "in_progress"
    case completed = "completed"
    case abandoned = "abandoned"
}

/// Time tracking for individual steps during a run
struct StepTime: Codable, Hashable {
    let stepOrder: Int
    let startedAt: Date?
    let completedAt: Date?
    let skipped: Bool

    enum CodingKeys: String, CodingKey {
        case stepOrder = "step_order"
        case startedAt = "started_at"
        case completedAt = "completed_at"
        case skipped
    }
}

/// A routine run instance - tracks execution of a routine
struct RoutineRun: Identifiable, Codable {
    let id: Int?  // nil before saved to server
    let runId: Int?  // Alternative key from server
    let artifactId: Int?
    let routineType: String
    let startedAt: Date?
    let completedAt: Date?
    let status: RoutineRunStatus
    let stepsCompleted: Int
    let totalSteps: Int
    let stepTimes: [StepTime]?
    let notes: String?
    let rating: Int?

    var resolvedId: Int? { runId ?? id }

    enum CodingKeys: String, CodingKey {
        case id
        case runId = "run_id"
        case artifactId = "artifact_id"
        case routineType = "routine_type"
        case startedAt = "started_at"
        case completedAt = "completed_at"
        case status
        case stepsCompleted = "steps_completed"
        case totalSteps = "total_steps"
        case stepTimes = "step_times"
        case notes
        case rating
    }
}

/// Statistics for routine completion
struct RoutineStats: Codable {
    let totalRuns: Int
    let completedRuns: Int
    let abandonedRuns: Int
    let completionRate: Double
    let avgDurationMinutes: Double?
    let avgRating: Double?
    let currentStreak: Int
    let daysAnalyzed: Int

    enum CodingKeys: String, CodingKey {
        case totalRuns = "total_runs"
        case completedRuns = "completed_runs"
        case abandonedRuns = "abandoned_runs"
        case completionRate = "completion_rate"
        case avgDurationMinutes = "avg_duration_minutes"
        case avgRating = "avg_rating"
        case currentStreak = "current_streak"
        case daysAnalyzed = "days_analyzed"
    }
}

// MARK: - Run API Responses

struct StartRunResponse: Codable {
    let runId: Int
    let status: String

    enum CodingKeys: String, CodingKey {
        case runId = "run_id"
        case status
    }
}

struct StepProgressResponse: Codable {
    let runId: Int
    let stepsCompleted: Int
    let totalSteps: Int
    let status: String
    let stepTimes: [StepTime]?

    enum CodingKeys: String, CodingKey {
        case runId = "run_id"
        case stepsCompleted = "steps_completed"
        case totalSteps = "total_steps"
        case status
        case stepTimes = "step_times"
    }
}

struct CompleteRunResponse: Codable {
    let runId: Int
    let status: String
    let artifactId: Int?
    let routineType: String
    let stepsCompleted: Int
    let totalSteps: Int
    let rating: Int?

    enum CodingKeys: String, CodingKey {
        case runId = "run_id"
        case status
        case artifactId = "artifact_id"
        case routineType = "routine_type"
        case stepsCompleted = "steps_completed"
        case totalSteps = "total_steps"
        case rating
    }
}

struct ActiveRunResponse: Codable {
    let activeRun: RoutineRun?

    enum CodingKeys: String, CodingKey {
        case activeRun = "active_run"
    }
}
