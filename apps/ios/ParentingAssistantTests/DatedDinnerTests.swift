import XCTest
#if canImport(ZiaModels)
@testable import ZiaModels
#else
@testable import ParentingAssistant
#endif

final class DatedDinnerTests: XCTestCase {
    private func instant(_ value: String) -> Date {
        guard let date = ISO8601DateFormatter().date(from: value) else {
            XCTFail("Invalid fixture instant: \(value)"); return .distantPast
        }
        return date
    }
    private func fixture() throws -> MealWeekSnapshot {
        #if SWIFT_PACKAGE
        let url = try XCTUnwrap(Bundle.module.url(forResource: "meal_week_contract", withExtension: "json", subdirectory: "Fixtures"))
        #else
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent().appendingPathComponent("Fixtures/meal_week_contract.json")
        #endif
        let packet = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        let decoder = JSONDecoder(); decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(MealWeekSnapshot.self, from: JSONSerialization.data(withJSONObject: try XCTUnwrap(packet["saved_week"])))
    }
    private func shifted(_ source: MealWeekSnapshot, start: String, revision: Int = 1) -> MealWeekSnapshot {
        let artifact = Artifact(id: source.artifact.id + 100, userId: source.artifact.userId, artifactType: .mealPlan,
            title: "Future or revised period", payload: source.artifact.payload, createdAt: source.artifact.createdAt)
        return MealWeekSnapshot(artifact: artifact, weekId: "other-period", revision: revision, startsOn: start,
            timezone: source.timezone, previousArtifactId: nil, sourceArtifactId: source.sourceArtifactId,
            mealDates: source.mealDates.compactMap {
                guard let date = MealWeekCalendar.adding($0.day - 1, to: start) else { XCTFail("Invalid fixture period"); return nil }
                return MealDateMapping(day: $0.day, date: date)
            },
            shoppingChanges: [], shoppingPolicy: source.shoppingPolicy)
    }
    func testFutureSavedPeriodDoesNotReplaceTodayAndBecomesVisibleOnItsOwnDate() throws {
        let current = try fixture(); let future = shifted(current, start: "2026-11-02")
        let value = DatedDinnerCalendar.project(owner: 1, timezone: "America/Toronto", snapshots: [current, future])
        XCTAssertEqual(value.dinner(at: instant("2026-10-26T22:00:00Z"), owner: 1)?.artifactId, current.artifact.id)
        XCTAssertEqual(value.dinner(at: instant("2026-11-02T22:00:00Z"), owner: 1)?.artifactId, future.artifact.id)
        XCTAssertNil(value.dinner(at: instant("2026-11-09T22:00:00Z"), owner: 1))
    }
    func testHouseholdMidnightExpiresThePriorDinnerInsteadOfUsingDeviceDate() throws {
        let value = DatedDinnerCalendar.project(owner: 1, timezone: "America/Toronto", snapshots: [try fixture()])
        XCTAssertNotNil(value.dinner(at: instant("2026-10-27T02:00:00Z"), owner: 1))
        XCTAssertNil(value.dinner(at: instant("2026-10-27T05:00:00Z"), owner: 1))
    }
    func testOverlappingPartialPeriodDoesNotInheritAnOlderDinnerOnItsBlankDate() throws {
        let old = try fixture(); let newer = shifted(old, start: "2026-10-27")
        let value = DatedDinnerCalendar.project(owner: 1, timezone: "America/Toronto", snapshots: [old, newer])
        XCTAssertNil(value.dinner(at: instant("2026-10-28T22:00:00Z"), owner: 1))
        XCTAssertEqual(value.dinner(at: instant("2026-10-29T22:00:00Z"), owner: 1)?.artifactId, newer.artifact.id)
    }
    func testNewestRevisionWinsRegardlessOfSnapshotOrder() throws {
        let old = try fixture(); let newer = shifted(old, start: old.startsOn, revision: old.revision + 1)
        for snapshots in [[old, newer], [newer, old]] {
            let value = DatedDinnerCalendar.project(owner: 1, timezone: old.timezone, snapshots: snapshots)
            XCTAssertEqual(value.entries.first?.artifactId, newer.artifact.id)
            XCTAssertEqual(value.entries.count, old.mealDates.count)
        }
    }
    func testRemindersUseAssignedDatesOnlyAndExcludePastAndOtherAccounts() throws {
        let value = DatedDinnerCalendar.project(owner: 1, timezone: "America/Toronto", snapshots: [try fixture()])
        let notices = value.reminders(hour: 16, minute: 30, after: instant("2026-10-27T12:00:00Z"), owner: 1)
        XCTAssertEqual(notices.map { $0.0.date }, ["2026-10-28"])
        XCTAssertEqual(notices.first?.1, instant("2026-10-28T20:30:00Z"))
        XCTAssertTrue(value.reminders(hour: 16, minute: 30, after: instant("2026-10-26T00:00:00Z"), owner: 2).isEmpty)
        XCTAssertNil(value.dinner(at: instant("2026-10-26T22:00:00Z"), owner: 2))
    }
    func testSpringGapAndAutumnRepeatedClockHourDoNotProduceDuplicateOrWrongDate() {
        let spring = DatedDinnerCalendar(ownerId: 1, timezone: "America/Toronto", entries: [
            DatedDinnerEntry(date: "2026-03-08", title: "Spring dinner", servings: 2, artifactId: 1)])
        XCTAssertEqual(spring.reminders(hour: 2, minute: 30, after: instant("2026-03-08T05:00:00Z"), owner: 1).first?.1,
                       instant("2026-03-08T07:00:00Z"))
        let autumn = DatedDinnerCalendar(ownerId: 1, timezone: "America/Toronto", entries: [
            DatedDinnerEntry(date: "2026-11-01", title: "Autumn dinner", servings: 2, artifactId: 1)])
        XCTAssertEqual(autumn.reminders(hour: 1, minute: 30, after: instant("2026-11-01T04:00:00Z"), owner: 1).count, 1)
        XCTAssertTrue(autumn.reminders(hour: 1, minute: 30, after: instant("2026-11-01T06:00:00Z"), owner: 1).isEmpty)
    }
    func testCacheIsAccountBoundAndDoesNotTreatLegacyWholePlanAsDinner() throws {
        let name = "test-dated-dinner-\(UUID())"; let defaults = try XCTUnwrap(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let value = DatedDinnerCalendar.project(owner: 1, timezone: "America/Toronto", snapshots: [try fixture()])
        value.store(defaults: defaults)
        XCTAssertNotNil(DatedDinnerCalendar.read(owner: 1, defaults: defaults))
        XCTAssertNil(DatedDinnerCalendar.read(owner: 2, defaults: defaults))
        defaults.set(try JSONEncoder().encode(WidgetMealData.placeholder), forKey: DatedDinnerCalendar.storageKey)
        XCTAssertNil(DatedDinnerCalendar.read(owner: 1, defaults: defaults))
    }
    func testInvalidTimezoneAndImpossibleDatesCannotScheduleReminders() {
        let item = DatedDinnerEntry(date: "2026-02-30", title: "Invalid dinner", servings: 2, artifactId: 1)
        for timezone in ["not-a-timezone", "America/Toronto"] {
            let value = DatedDinnerCalendar(ownerId: 1, timezone: timezone, entries: [item])
            XCTAssertTrue(value.reminders(hour: 16, minute: 30, after: instant("2026-02-01T00:00:00Z"), owner: 1).isEmpty)
        }
    }
}
