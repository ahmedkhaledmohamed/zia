import Foundation

/// Summary item for a single artifact category in the Today section
struct TodaySummaryItem: Identifiable {
    let id: UUID = UUID()
    let title: String
    let subtitle: String
    let artifactId: Int?
    let status: TodayItemStatus

    enum TodayItemStatus {
        case active      // Has recent artifact
        case empty       // No artifact yet
    }
}

/// Summary of today's plans synthesized from saved artifacts
struct TodaySummary {
    let meals: TodaySummaryItem
    let routine: TodaySummaryItem
    let chores: TodaySummaryItem
    let overviewText: String?
    let savedMealPlan: Artifact?

    /// Returns true if user has at least one saved artifact
    var hasAnyContent: Bool {
        meals.status == .active || routine.status == .active || chores.status == .active
    }

    /// Count of active items
    var activeCount: Int {
        [meals, routine, chores].filter { $0.status == .active }.count
    }
}

/// Client for fetching dashboard/today data
@MainActor
final class DashboardClient: ObservableObject {
    private let artifactsClient = ArtifactsClient()

    /// Fetch today's summary by synthesizing from saved artifacts
    func fetchTodaySummary() async throws -> TodaySummary {
        // Fetch each category explicitly; a recent burst in another category must not
        // hide an existing saved meal plan behind an unfiltered page limit.
        async let savedMeals = artifactsClient.listArtifacts(type: .mealPlan, limit: 1)
        async let savedRoutines = artifactsClient.listArtifacts(type: .bedtimeRoutine, limit: 1)
        async let savedChores = artifactsClient.listArtifacts(type: .choreSchedule, limit: 1)
        let (mealArtifacts, routineArtifacts, choreArtifacts) = try await (savedMeals, savedRoutines, savedChores)
        let latestMealPlan = mealArtifacts.first
        let latestRoutine = routineArtifacts.first
        let latestChores = choreArtifacts.first

        // Build summary items
        let meals = buildSummaryItem(
            from: latestMealPlan,
            defaultTitle: "Meal Planning",
            emptySubtitle: "No meal plan yet"
        )

        let routine = buildSummaryItem(
            from: latestRoutine,
            defaultTitle: "Bedtime Routine",
            emptySubtitle: "No routine yet"
        )

        let chores = buildSummaryItem(
            from: latestChores,
            defaultTitle: "Household Tasks",
            emptySubtitle: "No chore schedule yet"
        )

        // Generate overview text if there's content
        let overviewText = generateOverviewText(
            mealPlan: latestMealPlan,
            routine: latestRoutine,
            chores: latestChores
        )

        return TodaySummary(
            meals: meals,
            routine: routine,
            chores: chores,
            overviewText: overviewText,
            savedMealPlan: latestMealPlan
        )
    }

    // MARK: - Private Helpers

    private func buildSummaryItem(
        from artifact: Artifact?,
        defaultTitle: String,
        emptySubtitle: String
    ) -> TodaySummaryItem {
        guard let artifact = artifact else {
            return TodaySummaryItem(
                title: defaultTitle,
                subtitle: emptySubtitle,
                artifactId: nil,
                status: .empty
            )
        }

        // Extract subtitle based on artifact type
        let subtitle = extractSubtitle(from: artifact)

        // Use friendly display title based on type
        let displayTitle = displayTitle(for: artifact.artifactType)

        return TodaySummaryItem(
            title: displayTitle,
            subtitle: subtitle,
            artifactId: artifact.id,
            status: .active
        )
    }

    private func displayTitle(for type: ArtifactType) -> String {
        switch type {
        case .mealPlan:
            return "Saved meal plan"
        case .bedtimeRoutine:
            return "Tonight's Routine"
        case .choreSchedule:
            return "Household Tasks"
        }
    }

    private func extractSubtitle(from artifact: Artifact) -> String {
        switch artifact.artifactType {
        case .mealPlan:
            // Prefer the structured count; a creation date is not an active week.
            if let plan = artifact.structuredMealPlan {
                return "\(plan.meals.count) dinners saved"
            }
                        if let planText = artifact.payload["plan_text"]?.value as? String {
                let mealCount = countMeals(in: planText)
                if mealCount > 0 {
                    return "\(mealCount) meals planned"
                }
            }
            return formatRelativeDate(artifact.createdAt)

        case .bedtimeRoutine:
            // Try to extract step count and start time
            if let steps = artifact.payload["steps"]?.value as? [[String: Any]] {
                let stepCount = steps.count
                if let firstStep = steps.first,
                   let timeLabel = firstStep["time_label"] as? String {
                    return "Starts \(timeLabel) · \(stepCount) steps"
                }
                return "\(stepCount) steps"
            }
            return formatRelativeDate(artifact.createdAt)

        case .choreSchedule:
            // Try to extract task count
            if let days = artifact.payload["days"]?.value as? [[String: AnyCodable]] {
                var totalTasks = 0
                for day in days {
                    if let tasks = day["tasks"]?.value as? [[String: AnyCodable]] {
                        totalTasks += tasks.count
                    }
                }
                if totalTasks > 0 {
                    return "\(totalTasks) tasks this week"
                }
            }
            return formatRelativeDate(artifact.createdAt)
        }
    }

    private func countMeals(in planText: String) -> Int {
        // Simple heuristic: count day mentions or numbered items
        let dayKeywords = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        var count = 0
        for day in dayKeywords {
            if planText.contains(day) {
                count += 1
            }
        }
        return count
    }

    private func formatRelativeDate(_ date: Date) -> String {
        let calendar = Calendar.current
        if calendar.isDateInToday(date) {
            return "Created today"
        } else if calendar.isDateInYesterday(date) {
            return "Created yesterday"
        } else {
            let formatter = DateFormatter()
            formatter.dateStyle = .medium
            formatter.timeStyle = .none
            return "Created \(formatter.string(from: date))"
        }
    }

    private func generateOverviewText(
        mealPlan: Artifact?,
        routine: Artifact?,
        chores: Artifact?
    ) -> String? {
        var parts: [String] = []

        if mealPlan != nil {
            parts.append("meal plan")
        }
        if routine != nil {
            parts.append("bedtime routine")
        }
        if chores != nil {
            parts.append("chore schedule")
        }

        guard !parts.isEmpty else { return nil }

        if parts.count == 1 {
            return "You have a \(parts[0]) ready to go."
        } else if parts.count == 2 {
            return "You have a \(parts[0]) and \(parts[1]) ready."
        } else {
            return "You have a \(parts[0]), \(parts[1]), and \(parts[2]) ready."
        }
    }
}
