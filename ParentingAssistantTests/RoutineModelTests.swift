import XCTest
@testable import ParentingAssistant

final class RoutineModelTests: XCTestCase {

    func testRoutineStepIdentity() {
        let step = RoutineStep(timeLabel: "7:00 PM", title: "Brush Teeth", description: "Use the fun timer toothbrush")
        let sameStep = RoutineStep(timeLabel: "7:00 PM", title: "Brush Teeth", description: "Different description")
        let differentStep = RoutineStep(timeLabel: "7:15 PM", title: "Pajamas", description: "Pick out pajamas")

        // Identity is based on timeLabel + title
        XCTAssertEqual(step.id, sameStep.id)
        XCTAssertNotEqual(step.id, differentStep.id)
    }

    func testRoutineRunStatusRawValues() {
        XCTAssertEqual(RoutineRunStatus.inProgress.rawValue, "in_progress")
        XCTAssertEqual(RoutineRunStatus.completed.rawValue, "completed")
        XCTAssertEqual(RoutineRunStatus.abandoned.rawValue, "abandoned")

        // Round-trip from raw value
        XCTAssertEqual(RoutineRunStatus(rawValue: "in_progress"), .inProgress)
        XCTAssertEqual(RoutineRunStatus(rawValue: "completed"), .completed)
        XCTAssertNil(RoutineRunStatus(rawValue: "invalid"))
    }

    func testRoutineStatsCodable() throws {
        let json = """
        {
            "total_runs": 20,
            "completed_runs": 15,
            "abandoned_runs": 5,
            "completion_rate": 0.75,
            "avg_duration_minutes": 22.5,
            "avg_rating": 4.2,
            "current_streak": 3,
            "days_analyzed": 30
        }
        """.data(using: .utf8)!

        let stats = try JSONDecoder().decode(RoutineStats.self, from: json)

        XCTAssertEqual(stats.totalRuns, 20)
        XCTAssertEqual(stats.completedRuns, 15)
        XCTAssertEqual(stats.abandonedRuns, 5)
        XCTAssertEqual(stats.completionRate, 0.75, accuracy: 0.001)
        XCTAssertEqual(stats.avgDurationMinutes, 22.5)
        XCTAssertEqual(stats.avgRating, 4.2)
        XCTAssertEqual(stats.currentStreak, 3)
        XCTAssertEqual(stats.daysAnalyzed, 30)
    }

    func testStepDurationTypes() throws {
        let json = """
        {
            "order": 1,
            "title": "Wind Down",
            "description": "Dim lights and play soft music",
            "icon": "moon.fill",
            "duration_minutes": 10
        }
        """.data(using: .utf8)!

        let step = try JSONDecoder().decode(RoutineRunStep.self, from: json)

        XCTAssertEqual(step.order, 1)
        XCTAssertEqual(step.durationMinutes, 10)
        XCTAssertEqual(step.icon, "moon.fill")
        XCTAssertEqual(step.id, 1) // id == order
    }
}
