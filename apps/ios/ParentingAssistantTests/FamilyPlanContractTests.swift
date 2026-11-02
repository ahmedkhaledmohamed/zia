import XCTest
#if canImport(ZiaModels)
@testable import ZiaModels
#else
@testable import ParentingAssistant
#endif

final class FamilyPlanContractTests: XCTestCase {
    private func packet(_ name: String) throws -> [String: Any] {
        #if SWIFT_PACKAGE
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json",
                                                  subdirectory: "Fixtures"))
        #else
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .appendingPathComponent("Fixtures/\(name).json")
        #endif
        return try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
    }

    func testRoutineFinalCarriesOrderedRunnableStepsAndMatchingDuration() throws {
        let final = try packet("routine_stream_contract")
        // AssistClient consumes top-level steps from the final stream event.
        let rawSteps = try XCTUnwrap(final["steps"])
        let steps = try JSONDecoder().decode([RoutineRunStep].self,
            from: JSONSerialization.data(withJSONObject: rawSteps))
        XCTAssertEqual(steps.count, 1)
        XCTAssertEqual(steps[0].order, 0)
        XCTAssertEqual(steps[0].title, "Quiet time")
        XCTAssertEqual(steps[0].description, "Sit together calmly.")
        XCTAssertEqual(steps[0].icon, "circle.fill")
        let payload = try JSONDecoder().decode(RoutineFinalPayload.self,
            from: JSONSerialization.data(withJSONObject: final))
        XCTAssertEqual(steps.reduce(0) { $0 + $1.durationMinutes }, payload.totalDurationMinutes)
        let restored = try JSONDecoder().decode([RoutineRunStep].self, from: JSONEncoder().encode(steps))
        XCTAssertEqual(restored, steps)
        let saved = Artifact(id: 12, userId: 1, artifactType: .bedtimeRoutine, title: "Routine",
                             payload: try payload.artifactPayload(), createdAt: Date())
        let reopened = try JSONDecoder().decode(Artifact.self, from: JSONEncoder().encode(saved))
        XCTAssertEqual(reopened.id, 12)
        XCTAssertEqual(reopened.runnableRoutineSteps, steps)
    }

    func testChoreFinalCarriesNativeDayCardsAndRoundTripsSavedTaskDetails() throws {
        let final = try packet("chores_stream_contract")
        let meta = try XCTUnwrap(final["meta"] as? [String: Any])
        // This is the meta.days path used by the released AssistClient.
        let days = try JSONDecoder().decode([ChoreScheduleDay].self,
            from: JSONSerialization.data(withJSONObject: try XCTUnwrap(meta["days"])))
        XCTAssertEqual(days.count, 1)
        XCTAssertEqual(days[0].label, "Monday")
        XCTAssertEqual(days[0].tasks.map(\.title), ["Put toys away", "Wipe the table"])
        XCTAssertEqual(days[0].tasks.map(\.durationMinutes), [5, 5])
        XCTAssertTrue(days[0].tasks.allSatisfy { $0.assignee == nil })
        let saved = ChoreSchedule(planText: try XCTUnwrap(final["plan_text"] as? String), days: days, summary: nil)
        let restored = try JSONDecoder().decode(ChoreSchedule.self, from: JSONEncoder().encode(saved))
        XCTAssertEqual(restored.days[0].tasks.map(\.title), days[0].tasks.map(\.title))
        XCTAssertEqual(restored.days[0].tasks.map(\.durationMinutes), [5, 5])
        XCTAssertEqual(restored.planText, saved.planText)
    }

    func testSavedChoreArtifactRestoresActualDayCards() throws {
        let final = try packet("chores_stream_contract")
        let meta = try XCTUnwrap(final["meta"] as? [String: Any])
        var rawDays = try XCTUnwrap(meta["days"] as? [[String: Any]])
        rawDays[0]["date"] = "2026-11-01T01:30:00.125-04:00"
        var tasks = try XCTUnwrap(rawDays[0]["tasks"] as? [[String: Any]])
        tasks[0]["assignee"] = "Alex"
        rawDays[0]["tasks"] = tasks
        let text = try XCTUnwrap(final["plan_text"] as? String)
        let values: [String: Any] = ["days": rawDays, "plan_text": text]
        let payload = try JSONDecoder().decode([String: AnyCodable].self,
            from: JSONSerialization.data(withJSONObject: values))
        let artifact = Artifact(id: 15, userId: 1, artifactType: .choreSchedule, title: "Chores",
                                payload: payload, createdAt: Date())
        let reopened = try JSONDecoder().decode(Artifact.self, from: JSONEncoder().encode(artifact))
        let days = try XCTUnwrap(reopened.structuredChoreDays)
        XCTAssertEqual(days.count, 1)
        XCTAssertEqual(days[0].label, "Monday")
        XCTAssertEqual(days[0].tasks.map(\.title), ["Put toys away", "Wipe the table"])
        XCTAssertEqual(days[0].tasks.map(\.durationMinutes), [5, 5])
        XCTAssertEqual(days[0].tasks[0].assignee, "Alex")
        XCTAssertNotNil(days[0].date)
    }

    func testLegacyOrMalformedChoreArtifactDoesNotInventCards() throws {
        let legacy = Artifact(id: 16, userId: 1, artifactType: .choreSchedule, title: "Legacy",
                              payload: ["plan_text": AnyCodable("Saved chore notes")], createdAt: Date())
        XCTAssertNil(legacy.structuredChoreDays)
        let malformed = Artifact(id: 17, userId: 1, artifactType: .choreSchedule, title: "Malformed",
                                 payload: ["days": AnyCodable("not an array")], createdAt: Date())
        XCTAssertNil(malformed.structuredChoreDays)
    }

    func testMalformedRoutineCannotStartFromSavedArtifact() throws {
        var raw = try packet("routine_stream_contract")
        raw["steps"] = [["order": 0, "title": "Quiet time", "description": "Calm",
                         "icon": "circle.fill", "duration_minutes": -1]]
        let payload = try JSONDecoder().decode([String: AnyCodable].self,
            from: JSONSerialization.data(withJSONObject: raw))
        let saved = Artifact(id: 12, userId: 1, artifactType: .bedtimeRoutine, title: "Routine",
                             payload: payload, createdAt: Date())
        XCTAssertTrue(saved.runnableRoutineSteps.isEmpty)
    }

    func testLegacyTextOnlyPlansRemainReadableWithoutInventingCards() throws {
        let textOnly = Data(#"{"plan_text":"Saved family plan"}"#.utf8)
        let routine = try JSONDecoder().decode(RoutineFinalPayload.self, from: textOnly)
        let chore = try JSONDecoder().decode(ChoresFinalPayload.self, from: textOnly)
        XCTAssertNil(routine.totalDurationMinutes)
        XCTAssertNil(chore.days)
        let legacy = Artifact(id: 12, userId: 1, artifactType: .bedtimeRoutine, title: "Legacy",
                              payload: ["plan_text": AnyCodable("Saved family plan")], createdAt: Date())
        XCTAssertTrue(legacy.runnableRoutineSteps.isEmpty)
    }
}
