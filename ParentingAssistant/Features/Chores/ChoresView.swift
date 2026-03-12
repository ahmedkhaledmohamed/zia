import SwiftUI

// MARK: - ChoresView

struct ChoresView: View {
    @StateObject private var assistClient = AssistClient()
    @StateObject private var artifactsClient = ArtifactsClient()
    @StateObject private var calendarManager = CalendarManager.shared
    @StateObject private var feedbackClient = FeedbackClient()
    @EnvironmentObject var notificationManager: NotificationManager
    @State private var showSavedArtifacts = false
    @State private var isGenerating = false
    @State private var isSaving = false
    @State private var isAddingToCalendar = false
    @State private var statusMessage = ""
    @State private var streamingText = ""  // Accumulated streaming tokens
    @State private var errorMessage: String?
    @State private var saveSuccessMessage: String?
    @State private var showPaywall = false  // M-PAY.3: Paywall sheet
    @State private var quotaBannerText: String?  // M-PAY.3: Soft gate banner

    // Feedback state
    @State private var feedbackState: DSFeedbackState = .none
    @State private var showFeedbackSheet = false
    @State private var currentRunId: Int?

    // Chore schedule data
    @State private var planText: String = ""
    @State private var scheduleDays: [ChoreScheduleDay] = []
    @State private var summary: String?

    // User inputs - presets
    @State private var selectedIntensity: String = "balanced"
    @State private var selectedDays: String = "weekdays"
    @State private var selectedFocus: String = "general"

    // Preset options
    private let intensityOptions: [(value: String, label: String)] = [
        ("light", "Light Week"),
        ("balanced", "Balanced"),
        ("deep", "Deep Clean")
    ]

    private let daysOptions: [(value: String, label: String)] = [
        ("weekdays", "Weekdays Only"),
        ("full", "Full Week")
    ]

    private let focusOptions: [(value: String, label: String)] = [
        ("general", "General Upkeep"),
        ("kitchen", "Kitchen Focus"),
        ("declutter", "Declutter"),
        ("outdoor", "Outdoor Tasks")
    ]

    // Notification reminder toggle
    @State private var choreReminderEnabled = false
    @State private var choreReminderTime = Date()

    // Computed property
    private var hasContent: Bool {
        !scheduleDays.isEmpty || !planText.isEmpty
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                // Error message
                if let error = errorMessage {
                    DSErrorBannerView(message: error) {
                        errorMessage = nil
                        generateSchedule()
                    }
                }

                // Success message
                if let success = saveSuccessMessage {
                    DSSuccessBannerView(message: success)
                }

                // Empty state with presets
                if !hasContent && !isGenerating {
                    // Presets section
                    PresetSection(title: "Customize Your Schedule") {
                        VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                            PresetChipGroup(
                                label: "Cleaning Intensity",
                                options: intensityOptions,
                                selection: $selectedIntensity
                            )

                            PresetChipGroup(
                                label: "Days to Include",
                                options: daysOptions,
                                selection: $selectedDays
                            )

                            PresetChipGroup(
                                label: "Focus Area",
                                options: focusOptions,
                                selection: $selectedFocus
                            )
                        }
                    }

                    // Empty state with generate button
                    FeatureEmptyStateView(
                        icon: "checklist",
                        iconColor: DS.Colors.accent,
                        title: "Share the Load",
                        description: "Let's divide tasks fairly across the family this week.",
                        buttonTitle: "Lighten this week's chores",
                        buttonIcon: "sparkles",
                        isLoading: isGenerating
                    ) {
                        generateSchedule()
                    }
                }

                // Loading/streaming indicator
                if isGenerating {
                    if !streamingText.isEmpty {
                        // Show streaming AI response as it arrives
                        DSCard(title: "Schedule Overview", subtitle: "Generating...") {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(streamingText)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                    .lineLimit(nil)

                                // Typing indicator
                                HStack(spacing: DS.Spacing.xs) {
                                    ProgressView()
                                        .scaleEffect(0.8)
                                    Text("Writing...")
                                        .font(DS.Typography.caption.font)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }
                                .padding(.top, DS.Spacing.sm)
                            }
                        }
                    } else {
                        DSLoadingCardView(message: statusMessage.isEmpty ? "Organizing fair chores for everyone…" : statusMessage)
                    }
                }

                // Display content when available
                if hasContent {
                    // Summary Card
                    if let summary = summary {
                        DSCard(title: "This Week") {
                            Text(summary)
                                .font(DS.Typography.body.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    } else if !scheduleDays.isEmpty {
                        // Auto-generate summary if not provided
                        let totalTasks = scheduleDays.reduce(0) { $0 + $1.tasks.count }
                        let uniqueAssignees = Set(scheduleDays.flatMap { $0.tasks.compactMap { $0.assignee } })

                        DSCard(title: "This Week") {
                            Text("\(totalTasks) tasks across \(scheduleDays.count) days" +
                                 (uniqueAssignees.isEmpty ? "" : " · \(uniqueAssignees.count) people involved"))
                                .font(DS.Typography.body.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    }

                    // Display plan text if available
                    if !planText.isEmpty {
                        DSCard(title: "Schedule Overview", subtitle: "Generated by AI") {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(planText)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                    .lineLimit(nil)
                            }
                        }
                    }

                    // Weekly Schedule - Day Cards
                    if !scheduleDays.isEmpty {
                        VStack(spacing: DS.Spacing.sm) {
                            Text("Weekly Schedule")
                                .font(DS.Typography.titleSmall)
                                .foregroundColor(DS.Colors.textPrimary)

                            ForEach(scheduleDays) { day in
                                ChoreDayCard(day: day)
                            }

                            // Feedback buttons
                            Divider()
                                .padding(.vertical, DS.Spacing.xs)

                            HStack {
                                Text("Was this helpful?")
                                    .font(DS.Typography.caption.font)
                                    .foregroundColor(DS.Colors.textTertiary)
                                Spacer()
                                DSFeedbackButtons(
                                    onThumbsUp: { handleFeedback(.thumbsUp) },
                                    onThumbsDown: { handleFeedback(.thumbsDown) },
                                    currentFeedback: feedbackState,
                                    isSubmitting: feedbackClient.isSubmitting
                                )
                            }
                        }
                    }
                }

                // Reminder Toggle (show if we have a schedule)
                if hasContent {
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        // Time picker (always show)
                        HStack {
                            Text("Reminder Time")
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(DS.Colors.textSecondary)

                            Spacer()

                            DatePicker("", selection: $choreReminderTime, displayedComponents: .hourAndMinute)
                                .labelsHidden()
                        }

                        // Toggle to enable/disable reminder
                        Toggle(isOn: $choreReminderEnabled) {
                            HStack(spacing: DS.Spacing.sm) {
                                Image(systemName: "bell.fill")
                                    .foregroundColor(choreReminderEnabled ? DS.Colors.featureChores : DS.Colors.textTertiary)

                                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                    Text("Daily Chore Check-In")
                                        .font(DS.Typography.titleSmall)
                                        .foregroundColor(DS.Colors.textPrimary)

                                    Text("Get reminded daily about household tasks")
                                        .font(DS.Typography.bodySmall)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }
                            }
                        }
                        .tint(DS.Colors.featureChores)
                        .onChange(of: choreReminderEnabled) { _, newValue in
                            handleChoreReminderToggle(newValue)
                        }
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                }

                // Action Buttons (only show when we have content)
                if hasContent {
                    // Horizontal row of actions when schedule exists
                    VStack(spacing: DS.Spacing.sm) {
                        HStack(spacing: DS.Spacing.sm) {
                            DSButton(
                                "Save chore chart",
                                icon: "square.and.arrow.down.fill",
                                style: .primary
                            ) {
                                saveCurrentSchedule()
                            }
                            .disabled(isGenerating || isSaving)

                            DSButton(
                                "Try again",
                                icon: "arrow.clockwise",
                                style: .secondary
                            ) {
                                generateSchedule()
                            }
                            .disabled(isGenerating)
                        }

                        // Add to Calendar button - show for all states except denied/restricted
                        if calendarManager.authorizationStatus != .denied && calendarManager.authorizationStatus != .restricted {
                            DSButton(
                                "Add to Calendar",
                                icon: "calendar.badge.plus",
                                style: .secondary
                            ) {
                                addToCalendar()
                            }
                            .disabled(isAddingToCalendar)
                        } else {
                            Text("Calendar access is off. Turn it on in Settings to add chore schedules to your calendar.")
                                .font(DS.Typography.bodySmall)
                                .foregroundColor(DS.Colors.textSecondary)
                                .padding(.horizontal, DS.Spacing.md)
                                .padding(.top, DS.Spacing.sm)
                        }
                    }
                    .padding(.top, DS.Spacing.sm)
                }
            }
            .padding(DS.Spacing.lg)
        }
        .background(DS.Colors.background)
        .navigationTitle("Weekly Chore Chart")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Button(action: {
                    showSavedArtifacts = true
                }) {
                    Image(systemName: "folder.fill")
                        .foregroundColor(DS.Colors.featureChores)
                }
                .buttonStyle(.plain) // Remove default button animation
            }
        }
        .sheet(isPresented: $showSavedArtifacts) {
            SavedArtifactsView()
        }
        .sheet(isPresented: $showFeedbackSheet) {
            DSFeedbackReasonSheet(
                feedbackType: feedbackState,
                reasonTags: feedbackState == .thumbsUp
                    ? (feedbackClient.reasonTags?.positive ?? [])
                    : (feedbackClient.reasonTags?.negative ?? []),
                onSubmit: { reason, tags in
                    submitFeedback(reason: reason, tags: tags)
                    showFeedbackSheet = false
                },
                onDismiss: {
                    showFeedbackSheet = false
                }
            )
            .presentationDetents([.medium, .large])
        }
        .task {
            try? await feedbackClient.fetchReasonTags()
        }
        .onAppear {
            Analytics.capture("screen_viewed", properties: ["screen": "chores"])
            calendarManager.checkAuthorizationStatus()
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "quota_exhausted")
        }
        .overlay(alignment: .top) {
            if let bannerText = quotaBannerText {
                PaywallBanner(text: bannerText)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.top, DS.Spacing.sm)
            }
        }
    }

    private func generateSchedule() {
        guard !isGenerating else { return }

        // M-PAY.3: Check quota gate
        let gateAction = GateService.shared.quotaGateAction(for: "ai_plans")
        switch gateAction {
        case .hardGate:
            showPaywall = true
            return
        case .softGate(let text):
            quotaBannerText = text
        case .allow:
            quotaBannerText = nil
        }

        isGenerating = true
        statusMessage = ""
        streamingText = ""  // Reset streaming text
        errorMessage = nil
        feedbackState = .none  // Reset feedback state
        currentRunId = nil

        // Build goal from preset selections
        var goal = "Create a weekly chore schedule for a family household"

        // Add intensity context
        switch selectedIntensity {
        case "light":
            goal += " with light cleaning tasks only (quick daily tidying, minimal deep cleaning)"
        case "deep":
            goal += " with a focus on deep cleaning (thorough tasks, less frequent but more intensive)"
        default: // balanced
            goal += " with a balanced mix of quick daily tasks and deeper weekly cleaning"
        }

        // Add days context
        switch selectedDays {
        case "full":
            goal += ". Include all 7 days of the week"
        default: // weekdays
            goal += ". Focus on weekdays only (Monday through Friday)"
        }

        // Add focus area
        switch selectedFocus {
        case "kitchen":
            goal += ". This week, put extra focus on kitchen organization and cleaning"
        case "declutter":
            goal += ". This week, include decluttering and organizing tasks"
        case "outdoor":
            goal += ". Include outdoor tasks like yard work and garage organization"
        default: // general
            goal += ""
        }

        assistClient.generateChoreSchedule(
            goal: goal,
            onProgress: { progress in
                // Accumulate streaming tokens for real-time display
                streamingText += progress
            },
            completion: { result in
                isGenerating = false
                statusMessage = ""
                streamingText = ""  // Clear streaming text

                switch result {
                case .success(let data):
                    Analytics.capture("chore_schedule_generated")
                    planText = data.planText
                    scheduleDays = data.days
                    summary = data.summary
                    errorMessage = nil

                case .failure(let error):
                    errorMessage = "Could not generate schedule: \(error.localizedDescription)"
                    scheduleDays = []
                    summary = nil
                }
            }
        )
    }

    private func saveCurrentSchedule() {
        guard !planText.isEmpty || !scheduleDays.isEmpty else { return }

        isSaving = true
        errorMessage = nil
        saveSuccessMessage = nil

        // Build payload
        var payload: [String: AnyCodable] = [:]
        if !planText.isEmpty {
            payload["plan_text"] = AnyCodable(planText)
        }

        if let summary = summary {
            payload["summary"] = AnyCodable(summary)
        }

        // Add schedule days if available
        if !scheduleDays.isEmpty {
            let daysArray = scheduleDays.map { day -> [String: AnyCodable] in
                var dayDict: [String: AnyCodable] = [:]
                dayDict["label"] = AnyCodable(day.label)
                if let date = day.date {
                    dayDict["date"] = AnyCodable(date.ISO8601Format())
                }

                let tasksArray = day.tasks.map { task -> [String: AnyCodable] in
                    var taskDict: [String: AnyCodable] = [:]
                    taskDict["title"] = AnyCodable(task.title)
                    if let assignee = task.assignee {
                        taskDict["assignee"] = AnyCodable(assignee)
                    }
                    if let duration = task.durationMinutes {
                        taskDict["duration_minutes"] = AnyCodable(duration)
                    }
                    return taskDict
                }
                dayDict["tasks"] = AnyCodable(tasksArray.map { AnyCodable($0) })

                return dayDict
            }
            payload["days"] = AnyCodable(daysArray.map { AnyCodable($0) })
        }

        // Generate title with date
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        let title = "Chore Schedule - \(formatter.string(from: Date()))"

        Task {
            do {
                _ = try await artifactsClient.saveArtifact(
                    type: .choreSchedule,
                    title: title,
                    payload: payload
                )
                isSaving = false
                saveSuccessMessage = "Schedule saved successfully!"

                // Track for App Store review prompt
                ReviewManager.shared.recordChoreScheduleSaved()

                // Clear success message after 3 seconds
                DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                    saveSuccessMessage = nil
                }
            } catch {
                isSaving = false
                errorMessage = "Failed to save schedule: \(error.localizedDescription)"
            }
        }
    }

    private func handleChoreReminderToggle(_ enabled: Bool) {
        Task {
            // Request authorization if needed
            let authorized = await notificationManager.requestAuthorizationIfNeeded()

            guard authorized else {
                // Revert toggle if not authorized
                await MainActor.run {
                    choreReminderEnabled = false
                    errorMessage = "Please enable notifications in Settings to receive reminders."
                }
                return
            }

            if enabled {
                // Extract hour and minute from selected time
                let calendar = Calendar.current
                let hour = calendar.component(.hour, from: choreReminderTime)
                let minute = calendar.component(.minute, from: choreReminderTime)

                // Calculate task count for personalized notification
                let taskCount = scheduleDays.reduce(0) { $0 + $1.tasks.count }
                let body = taskCount > 0 ?
                    "Quick reminder about today's \(taskCount) household tasks." :
                    "Quick reminder about today's household tasks."

                // Schedule chore reminder at user-selected time daily
                notificationManager.scheduleChoreReminder(
                    hour: hour,
                    minute: minute,
                    title: "Chore Check-In",
                    body: body
                )

                // Format time for display
                let formatter = DateFormatter()
                formatter.timeStyle = .short
                let timeString = formatter.string(from: choreReminderTime)

                await MainActor.run {
                    saveSuccessMessage = "Reminder set for \(timeString) daily"
                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                }
            } else {
                // Cancel chore reminder
                notificationManager.cancelChoreReminder()

                await MainActor.run {
                    saveSuccessMessage = "Reminder cancelled"
                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                }
            }
        }
    }

    private func addToCalendar() {
        Task {
            isAddingToCalendar = true
            errorMessage = nil
            saveSuccessMessage = nil

            // Request authorization if needed
            let authorized = await calendarManager.requestAccessIfNeeded()

            guard authorized else {
                await MainActor.run {
                    errorMessage = "Calendar access is required. Please enable it in Settings."
                    isAddingToCalendar = false
                }
                return
            }

            // Create event with current chore schedule
            do {
                try await calendarManager.createChoreEvent(
                    title: "Weekly Chores",
                    planText: planText
                )

                await MainActor.run {
                    saveSuccessMessage = "Added to calendar successfully!"
                    isAddingToCalendar = false

                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                }
            } catch {
                await MainActor.run {
                    errorMessage = "Failed to add to calendar: \(error.localizedDescription)"
                    isAddingToCalendar = false
                }
            }
        }
    }

    // MARK: - Feedback Handling

    private func handleFeedback(_ type: DSFeedbackState) {
        if feedbackState == type { return }

        feedbackState = type

        if type == .thumbsDown {
            showFeedbackSheet = true
        } else {
            submitFeedback(reason: nil, tags: [])
        }
    }

    private func submitFeedback(reason: String?, tags: [String]) {
        Task {
            do {
                _ = try await feedbackClient.submitFeedback(
                    type: feedbackState == .thumbsUp ? .thumbsUp : .thumbsDown,
                    targetType: .assistResponse,
                    runId: currentRunId,
                    intent: "chores",
                    reason: reason,
                    reasonTags: tags.isEmpty ? nil : tags,
                    responseSnippet: String(planText.prefix(200))
                )
            } catch {
                print("Failed to submit feedback: \(error)")
            }
        }
    }
}

// MARK: - ChoreDayCard

struct ChoreDayCard: View {
    let day: ChoreScheduleDay

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            // Day header
            HStack {
                Text(day.label)
                    .font(DS.Typography.titleSmall)
                    .foregroundColor(DS.Colors.textPrimary)

                Spacer()

                if let date = day.date {
                    Text(date, style: .date)
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.textSecondary)
                }

                // Task count badge
                Text("\(day.tasks.count)")
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(DS.Colors.featureChores)
                    .padding(.horizontal, DS.Spacing.sm)
                    .padding(.vertical, DS.Spacing.xxs)
                    .background(DS.Colors.featureChores.opacity(0.1))
                    .cornerRadius(DS.Radius.sm)
            }

            // Tasks list
            VStack(spacing: DS.Spacing.sm) {
                ForEach(day.tasks) { task in
                    ChoreTaskRow(task: task)
                }
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .shadow(color: Color.black.opacity(0.03), radius: 4, x: 0, y: 2)
    }
}

// MARK: - ChoreTaskRow

struct ChoreTaskRow: View {
    let task: ChoreTask

    var body: some View {
        HStack(spacing: DS.Spacing.sm) {
            // Icon
            Image(systemName: "circle")
                .foregroundColor(DS.Colors.textTertiary)
                .font(.system(size: 12))

            // Title
            Text(task.title)
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textPrimary)

            Spacer()

            // Assignee badge
            if let assignee = task.assignee {
                Text(assigneeInitials(assignee))
                    .font(DS.Typography.labelSmall)
                    .foregroundColor(.white)
                    .frame(width: 24, height: 24)
                    .background(assigneeColor(assignee))
                    .clipShape(Circle())
            }

            // Duration
            if let duration = task.durationMinutes {
                Text("\(duration)m")
                    .font(DS.Typography.labelSmall)
                    .foregroundColor(DS.Colors.textTertiary)
            }
        }
        .padding(.vertical, DS.Spacing.xxs)
    }

    private func assigneeInitials(_ name: String) -> String {
        let words = name.split(separator: " ")
        if words.count >= 2 {
            return String(words[0].prefix(1) + words[1].prefix(1)).uppercased()
        }
        return String(name.prefix(2)).uppercased()
    }

    private func assigneeColor(_ name: String) -> Color {
        // Generate consistent color based on name
        let colors: [Color] = [
            DS.Colors.featureChores,
            Color(hex: "#10B981"), // green
            Color(hex: "#F59E0B"), // amber
            Color(hex: "#8B5CF6"), // purple
            Color(hex: "#EC4899"), // pink
        ]
        let hash = name.hash
        return colors[abs(hash) % colors.count]
    }
}

// MARK: - Previews

#Preview {
    ChoresView()
}

#Preview {
    ChoreDayCard(day: ChoreScheduleDay(
        label: "Monday",
        date: Date(),
        tasks: [
            ChoreTask(title: "Kitchen cleanup", assignee: "Mom", durationMinutes: 15),
            ChoreTask(title: "Vacuum living room", assignee: "Dad", durationMinutes: 20),
            ChoreTask(title: "Take out trash", assignee: "Alex", durationMinutes: 5),
            ChoreTask(title: "Water plants", durationMinutes: 10)
        ]
    ))
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    VStack(spacing: DS.Spacing.sm) {
        ChoreTaskRow(task: ChoreTask(title: "Kitchen cleanup", assignee: "Mom", durationMinutes: 15))
        ChoreTaskRow(task: ChoreTask(title: "Vacuum living room", assignee: "Dad", durationMinutes: 20))
        ChoreTaskRow(task: ChoreTask(title: "Take out trash", assignee: "Alex"))
        ChoreTaskRow(task: ChoreTask(title: "Water plants", durationMinutes: 10))
    }
    .padding()
    .background(DS.Colors.surface)
}
