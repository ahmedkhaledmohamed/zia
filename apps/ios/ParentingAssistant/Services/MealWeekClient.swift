import Foundation
import Combine

/// One account-scoped model shared by Today, Week and Shop.
@MainActor
final class MealWeekClient: ObservableObject {
    @Published var loading = true
    @Published var working = false
    @Published var error: String?
    @Published var notice: String?
    @Published var conflict = false
    @Published var needsFoodReview = false
    private var contextReturnPanel: String?
    @Published var today = MealWeekCalendar.string(Date())
    @Published var timezone = TimeZone.current.identifier
    @Published var current: MealWeekSnapshot?
    @Published var week: MealWeekSnapshot?
    @Published var selectedStart: String?
    @Published var activeTrip: GrocerySession?
    @Published var sources: [Artifact] = []
    @Published var source: Artifact?
    @Published var assignmentStart = MealWeekCalendar.string(Date())
    @Published var assignmentTimezone = TimeZone.current.identifier
    @Published var dates: [Int: String] = [:]
    @Published var panel: String?
    @Published var editDate: String?
    @Published var editingWeek: MealWeekSnapshot?
    @Published var editServings = 4
    @Published var query = ""
    @Published var recipes: [WeekRecipeChoice] = []
    @Published private(set) var pending: PendingMealWeekChange?
    @Published var overlapAcknowledged = false
    private let accountId: Int
    private let pendingDirectory: URL?
    private var pendingReadFailed = false
    private var refreshing = false
    private let decoder: JSONDecoder = {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return decoder
    }()

    init(accountId: Int, pendingDirectory: URL? = nil) {
        self.accountId = accountId
        self.pendingDirectory = pendingDirectory
        do {
            let url = try pendingURL()
            if FileManager.default.fileExists(atPath: url.path) {
                pending = try decoder.decode(PendingMealWeekChange.self, from: Data(contentsOf: url))
            }
        } catch {
            pendingReadFailed = true
            self.error = "Couldn't recover a saved dinner change. Restart the app before making another change."
        }
    }

    private func pendingURL() throws -> URL {
        let directory: URL
        if let pendingDirectory {
            directory = pendingDirectory
        } else {
            directory = try FileManager.default.url(for: .applicationSupportDirectory,
                in: .userDomainMask, appropriateFor: nil, create: true).appendingPathComponent("PendingMealWeeks", isDirectory: true)
        }
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        var url = directory.appendingPathComponent("account-\(accountId).json")
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        // Set on the directory before the first write; the file inherits backup exclusion.
        var protectedDirectory = directory
        try protectedDirectory.setResourceValues(values)
        url = protectedDirectory.appendingPathComponent(url.lastPathComponent)
        return url
    }

    private func storePending(_ value: PendingMealWeekChange?) throws {
        let url = try pendingURL()
        if let value {
            let encoder = JSONEncoder()
            encoder.dateEncodingStrategy = .iso8601
            try encoder.encode(value).write(to: url, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
        } else if FileManager.default.fileExists(atPath: url.path) {
            try FileManager.default.removeItem(at: url)
        }
        pending = value
        overlapAcknowledged = false
    }

    private func request<T: Decodable>(_ path: String, body: [String: AnyCodable]? = nil) async throws -> T {
        guard AppSession.shared.userId == accountId, let jwt = AppSession.shared.jwt else {
            throw URLError(.userAuthenticationRequired)
        }
        let request = try APIClient(jwt: jwt).makeRequest(path: path, method: body == nil ? "GET" : "POST", body: body)
        let (data, response) = try await URLSession.shared.data(for: request)
        guard AppSession.shared.userId == accountId, let http = response as? HTTPURLResponse else {
            throw URLError(.userAuthenticationRequired)
        }
        try APIClient.handleHTTP(http, data: data)
        return try decoder.decode(T.self, from: data)
    }

    private func path(_ base: String, _ parameters: [String: String]) -> String {
        var components = URLComponents()
        components.path = base
        components.queryItems = parameters.keys.sorted().map { URLQueryItem(name: $0, value: parameters[$0]) }
        return components.string ?? base
    }

    func refresh() async {
        guard !working, !refreshing else { return }
        refreshing = true
        loading = true
        if !pendingReadFailed { error = nil }
        conflict = false
        defer { loading = false; refreshing = false }
        do {
            // Read only the timezone, so legacy household shapes do not block week access.
            let profile: [String: AnyCodable] = try await request("/v1/memory/profile")
            let preferences = profile["preferences"]?.value as? [String: AnyCodable]
            let zone = preferences?["timezone"]?.value as? String ?? TimeZone.current.identifier
            guard TimeZone(identifier: zone) != nil else { throw URLError(.cannotParseResponse) }
            let lookup: MealWeekLookup = try await request(path("/v1/meal-weeks/current", ["timezone": zone]))
            var viewed = lookup.week
            if let selectedStart, selectedStart != lookup.week?.startsOn {
                let selected: MealWeekLookup = try await request(path("/v1/meal-weeks/covering", ["on": selectedStart]))
                viewed = selected.week
            }
            guard let localToday = lookup.localToday, MealWeekCalendar.date(localToday) != nil,
                  [lookup.week, viewed].compactMap({ $0 }).allSatisfy(\.hasValidDates) else {
                throw URLError(.cannotParseResponse)
            }
            struct Active: Decodable { let has_active_session: Bool; let session: GrocerySession? }
            let trip: Active = try await request("/v1/grocery-sessions/active")
            today = localToday; timezone = zone; current = lookup.week; week = viewed
            activeTrip = trip.has_active_session ? trip.session : nil
            DatedDinnerCalendar.project(owner: accountId, timezone: zone,
                snapshots: [lookup.week, viewed].compactMap { $0 }).store()
            if UserDefaults.standard.bool(forKey: "dinnerReminderEnabled") {
                let hour = UserDefaults.standard.object(forKey: "dinnerReminderHour") as? Int ?? 16
                let minute = UserDefaults.standard.object(forKey: "dinnerReminderMinute") as? Int ?? 30
                await NotificationManager.shared.scheduleDinnerReminder(hour: hour, minute: minute)
            }
        } catch { self.error = "Couldn't refresh your saved dinners and shopping trip. Retry before making changes." }
    }

    func showPeriod(_ start: String?) async {
        guard !working, !loading, pending == nil else { return }
        selectedStart = start
        await refresh()
    }

    private func task(_ operation: () async throws -> Void) async {
        guard !working, pending?.attempted != true, !pendingReadFailed else { return }
        working = true; error = nil; notice = nil
        defer { working = false }
        do { try await operation() } catch {
            conflict = (error as NSError).code == 409
            if conflict { panel = nil }
            self.error = conflict ? "This week changed elsewhere. Reload before trying again." : "Couldn't complete this action. Check your connection and try again."
        }
    }

    func chooseSource() async {
        panel = "sources"
        await task {
            sources = try await ArtifactsClient().listArtifacts(type: .mealPlan, limit: 100).filter {
                $0.payload["_zia_week"] == nil && $0.structuredMealPlan != nil
            }
        }
    }

    func assignSaved(_ id: Int) async {
        await task { beginAssignment(try await ArtifactsClient().getArtifact(id: id)) }
    }

    func beginAssignment(_ artifact: Artifact, repeating: Bool = false) {
        guard pending == nil, !pendingReadFailed, let plan = artifact.structuredMealPlan else { return }
        let activeStart = current?.startsOn
        let remaining = activeStart.flatMap { start in
            (0..<7).first { MealWeekCalendar.adding($0, to: start) == today }.map { 7 - $0 }
        } ?? 7
        let candidateStart: String?
        if repeating, let week {
            candidateStart = MealWeekCalendar.adding(7, to: week.startsOn)
        } else if let activeStart {
            candidateStart = plan.meals.count <= remaining ? activeStart : MealWeekCalendar.adding(7, to: activeStart)
        } else {
            candidateStart = today
        }
        guard let start = candidateStart else { error = "Couldn't read the selected dates."; return }
        let first = !repeating && start < today ? today : start
        var assigned: [Int: String] = [:]
        if plan.meals.count <= 7 {
            for (index, meal) in plan.meals.enumerated() {
                guard let date = MealWeekCalendar.adding(repeating ? meal.day - 1 : index, to: repeating ? start : first) else {
                    error = "Couldn't read the selected dates."; return
                }
                assigned[meal.day] = date
            }
        }
        dates = assigned
        source = artifact; assignmentStart = start
        assignmentTimezone = repeating ? (week?.timezone ?? timezone) : timezone
        panel = "assign"; error = nil
    }

    func changeStart(_ value: String) {
        guard let old = MealWeekCalendar.date(assignmentStart), let new = MealWeekCalendar.date(value) else { return }
        let offset = Int(new.timeIntervalSince(old) / 86_400)
        var shifted: [Int: String] = [:]
        for (day, date) in dates {
            guard let shiftedDate = MealWeekCalendar.adding(offset, to: date) else { return }
            shifted[day] = shiftedDate
        }
        dates = shifted
        assignmentStart = value
    }

    func previewAssignment() async {
        await task {
            guard try await foodContextReviewed() else { return }
            guard let source else { throw URLError(.cannotParseResponse) }
            let existing: MealWeekLookup = try await request("/v1/meal-weeks/\(assignmentStart)")
            let covering: MealWeekLookup = try await request(path("/v1/meal-weeks/covering", ["on": assignmentStart]))
            let body = try MealWeekAssignment(sourceArtifactId: source.id, startsOn: assignmentStart,
                timezone: assignmentTimezone, dates: dates, expectedArtifactId: existing.week?.artifact.id).requestBody()
            let preview: MealWeekPreview = try await request("/v1/meal-weeks/preview", body: body)
            try storePending(PendingMealWeekChange(kind: "assign", baseArtifactId: nil, body: body,
                preview: preview, requestId: UUID(), previousWeek: existing.week,
                overlappingWeek: covering.week?.startsOn != assignmentStart ? covering.week : nil))
            panel = nil
        }
    }

    func changeDinner(_ date: String, in snapshot: MealWeekSnapshot) async {
        guard let meal = snapshot.meal(on: date) else { return }
        editingWeek = snapshot; editDate = date; editServings = meal.servings; query = ""; recipes = []; panel = "replace"
        await searchRecipes()
    }

    func searchRecipes() async {
        await task {
            guard try await foodContextReviewed() else { return }
            let result: WeekRecipeResults = try await request(path("/v1/meal-weeks/recipes", ["servings": String(editServings), "query": query]))
            let old = editDate.flatMap { editingWeek?.meal(on: $0) }
            recipes = result.recipes.filter { $0.recipe_id != old?.recipe_id || editServings != old?.servings }
        }
    }

    func previewEdit(_ values: [String: AnyCodable], in snapshot: MealWeekSnapshot) async {
        await task {
            guard try await foodContextReviewed() else { return }
            let preview: MealWeekPreview = try await request("/v1/meal-weeks/\(snapshot.artifact.id)/preview", body: values)
            try storePending(PendingMealWeekChange(kind: "edit", baseArtifactId: snapshot.artifact.id,
                body: values, preview: preview, requestId: UUID(), previousWeek: snapshot, overlappingWeek: nil))
            panel = nil
        }
    }

    private func foodContextReviewed() async throws -> Bool {
        let profile: UserProfileDTO = try await request("/v1/memory/profile")
        guard profile.contextReviews?["meals"] == true else {
            if let panel {
                contextReturnPanel = panel
            } else if pending?.kind == "assign" {
                contextReturnPanel = "assign"
            } else {
                let operation = pending?.body["operation"]?.value as? String
                contextReturnPanel = ["replace", "move"].contains(operation ?? "") ? operation : nil
            }
            if pending?.attempted != true { try storePending(nil) }
            recipes = []; panel = nil; error = nil; needsFoodReview = true
            return false
        }
        return true
    }

    func finishFoodReview(saved: Bool = false) {
        let resume = contextReturnPanel
        contextReturnPanel = nil; needsFoodReview = false; panel = resume
        if saved {
            if resume == nil { notice = "Household details saved. Review the dinner dates or change again." }
            Task {
                if resume == "replace" { await searchRecipes() }
                await refresh()
            }
        }
    }

    func dismissPanel() {
        guard !working, pending?.attempted != true else { return }
        do { try storePending(nil); panel = nil; error = nil } catch { self.error = "Couldn't clear this local preview. Retry before making another change." }
    }

    func save() async {
        guard !working, !refreshing, !pendingReadFailed, var change = pending,
              change.overlappingWeek == nil || overlapAcknowledged || change.attempted else { return }
        working = true; error = nil
        defer { working = false }
        do {
            if !change.attempted { guard try await foodContextReviewed() else { return } }
            change.attempted = true
            try storePending(change) // Persist operation identity before sending, including after relaunch.
            let path: String
            if change.kind == "assign" { path = "/v1/meal-weeks" } else if change.kind == "edit", let base = change.baseArtifactId { path = "/v1/meal-weeks/\(base)/revisions" } else { throw URLError(.cannotParseResponse) }
            let result: MealWeekSnapshot = try await request(path, body: change.commitBody)
            guard result.hasValidDates else { throw URLError(.cannotParseResponse) }
            try storePending(nil)
            week = result; selectedStart = result.startsOn; source = nil
            notice = "Week saved. Existing shopping trips keep their original lists."
            working = false
            await refresh()
        } catch {
            let code = (error as NSError).code
            if code == 409 {
                do { try storePending(nil); conflict = true } catch { self.error = "Couldn't clear the conflicting local save. Restart and retry."; return }
                self.error = "This week changed elsewhere. Reload before trying again."
            } else if (400..<500).contains(code) {
                change.attempted = false
                do { try storePending(change) } catch { self.error = "Couldn't update the local save. Restart and retry."; return }
                self.error = "The save was rejected. Cancel this preview and review the dates or ingredients."
            } else { self.error = "Save isn't confirmed. Retry the same save to recover its result." }
        }
    }
}
