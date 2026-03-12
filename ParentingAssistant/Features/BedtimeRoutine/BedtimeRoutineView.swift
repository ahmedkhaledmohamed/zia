import SwiftUI

// MARK: - BedtimeRoutineView

struct BedtimeRoutineView: View {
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

    // Dynamic routine data from backend
    @State private var routineSteps: [RoutineStep] = []
    @State private var planText: String = ""
    @State private var totalDuration: Int?

    // Run Mode (Step 42)
    @State private var runModeSteps: [RoutineRunStep] = []
    @State private var showRunMode = false
    @State private var savedArtifactId: Int?

    // User inputs - presets
    @State private var selectedNightType: String = "school"
    @State private var selectedEnergy: String = "typical"
    @State private var selectedAge: String = "4-6"

    // Preset options
    private let nightTypeOptions: [(value: String, label: String)] = [
        ("school", "School Night"),
        ("weekend", "Weekend")
    ]

    private let energyOptions: [(value: String, label: String)] = [
        ("typical", "Typical Night"),
        ("overtired", "Overtired Tonight"),
        ("energetic", "Extra Energy")
    ]

    private let ageOptions: [(value: String, label: String)] = [
        ("2-3", "2-3 years"),
        ("4-6", "4-6 years"),
        ("7-9", "7-9 years"),
        ("10+", "10+ years")
    ]

    // Notification reminder toggle
    @State private var bedtimeReminderEnabled = false
    @State private var bedtimeReminderTime = Date()

    // Computed property
    private var hasContent: Bool {
        !routineSteps.isEmpty || !planText.isEmpty
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                // Error message
                if let error = errorMessage {
                    DSErrorBannerView(message: error) {
                        errorMessage = nil
                        generateRoutine()
                    }
                }

                // Success message
                if let success = saveSuccessMessage {
                    DSSuccessBannerView(message: success)
                }

                // Empty state with presets
                if !hasContent && !isGenerating {
                    // Presets section
                    PresetSection(title: "Customize Your Routine") {
                        VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                            PresetChipGroup(
                                label: "Child's Age",
                                options: ageOptions,
                                selection: $selectedAge
                            )

                            PresetChipGroup(
                                label: "Type of Night",
                                options: nightTypeOptions,
                                selection: $selectedNightType
                            )

                            PresetChipGroup(
                                label: "Energy Level",
                                options: energyOptions,
                                selection: $selectedEnergy
                            )
                        }
                    }

                    // Empty state with generate button
                    FeatureEmptyStateView(
                        icon: "moon.fill",
                        iconColor: DS.Colors.badgeSleep,
                        title: "Time for Bed",
                        description: "I'll design a calm, age-appropriate wind-down for tonight.",
                        buttonTitle: "Design tonight's routine",
                        buttonIcon: "sparkles",
                        isLoading: isGenerating
                    ) {
                        generateRoutine()
                    }
                }

                // Loading/streaming indicator with friendly message
                if isGenerating {
                    if !streamingText.isEmpty {
                        // Show streaming AI response as it arrives
                        DSCard(title: "Your Bedtime Routine", subtitle: "Generating...") {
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
                        DSLoadingCardView(message: statusMessage.isEmpty ? "Designing tonight's wind-down…" : statusMessage)
                    }
                }

                // Display content when available
                if hasContent {
                    // Duration badge - show total duration or estimate
                    HStack {
                        if let duration = totalDuration, duration > 0 {
                            DurationBadgeView(
                                duration: duration,
                                isApproximate: false,
                                accentColor: DS.Colors.badgeSleep
                            )
                        } else if !routineSteps.isEmpty {
                            // Estimate ~10 minutes per step
                            DurationBadgeView(
                                duration: routineSteps.count * 10,
                                isApproximate: true,
                                accentColor: DS.Colors.badgeSleep
                            )
                        }
                        Spacer()
                    }

                    // Display routine plan text if no structured steps
                    if !planText.isEmpty && routineSteps.isEmpty {
                        DSCard(title: "Your Bedtime Routine", subtitle: "Generated by AI") {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(planText)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                    .lineLimit(nil)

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

                    // Timeline view for structured routine steps
                    if !routineSteps.isEmpty {
                        VStack(alignment: .leading, spacing: DS.Spacing.md) {
                            Text("Tonight's Schedule")
                                .font(DS.Typography.titleSmall)
                                .foregroundColor(DS.Colors.textPrimary)

                            RoutineTimelineView(
                                steps: routineSteps,
                                accentColor: DS.Colors.badgeSleep
                            )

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

                // Reminder Toggle (show if we have a routine)
                if hasContent {
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        // Time picker (always show)
                        HStack {
                            Text("Reminder Time")
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(DS.Colors.textSecondary)

                            Spacer()

                            DatePicker("", selection: $bedtimeReminderTime, displayedComponents: .hourAndMinute)
                                .labelsHidden()
                        }

                        // Toggle to enable/disable reminder
                        Toggle(isOn: $bedtimeReminderEnabled) {
                            HStack(spacing: DS.Spacing.sm) {
                                Image(systemName: "bell.fill")
                                    .foregroundColor(bedtimeReminderEnabled ? DS.Colors.featureRoutines : DS.Colors.textTertiary)

                                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                    Text("Daily Bedtime Reminder")
                                        .font(DS.Typography.titleSmall)
                                        .foregroundColor(DS.Colors.textPrimary)

                                    Text("Get reminded each evening to start the routine")
                                        .font(DS.Typography.bodySmall)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }
                            }
                        }
                        .tint(DS.Colors.featureRoutines)
                        .onChange(of: bedtimeReminderEnabled) { _, newValue in
                            handleBedtimeReminderToggle(newValue)
                        }
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                }

                // Action Buttons (only show when we have content)
                if hasContent {
                    // Start Routine button (Run Mode) - only show if we have steps
                    if !runModeSteps.isEmpty {
                        DSButton(
                            "Start Routine",
                            icon: GateService.shared.canAccess(feature: .routineRun) ? "play.fill" : "lock.fill",
                            style: .primary
                        ) {
                            guard GateService.shared.canAccess(feature: .routineRun) else {
                                showPaywall = true
                                return
                            }
                            showRunMode = true
                        }
                        .disabled(isGenerating)
                    }

                    // Horizontal row of actions when routine exists
                    VStack(spacing: DS.Spacing.sm) {
                        HStack(spacing: DS.Spacing.sm) {
                            DSButton(
                                "Save routine",
                                icon: "square.and.arrow.down.fill",
                                style: runModeSteps.isEmpty ? .primary : .secondary
                            ) {
                                saveCurrentRoutine()
                            }
                            .disabled(isGenerating || isSaving)

                            DSButton(
                                "Try again",
                                icon: "arrow.clockwise",
                                style: .secondary
                            ) {
                                generateRoutine()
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
                            Text("Calendar access is off. Turn it on in Settings to add routines to your calendar.")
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
        .navigationTitle("Bedtime Routine")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Button(action: {
                    showSavedArtifacts = true
                }) {
                    Image(systemName: "folder.fill")
                        .foregroundColor(DS.Colors.featureRoutines)
                }
                .buttonStyle(.plain)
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
        .fullScreenCover(isPresented: $showRunMode) {
            RoutineRunView(
                steps: runModeSteps,
                routineType: "bedtime",
                artifactId: savedArtifactId,
                onComplete: {
                    // Routine completed successfully
                    saveSuccessMessage = "Great job! Routine complete."
                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                },
                onAbandon: {
                    // Routine was abandoned
                }
            )
        }
        .task {
            try? await feedbackClient.fetchReasonTags()
        }
        .onAppear {
            Analytics.capture("screen_viewed", properties: ["screen": "bedtime_routine"])
            calendarManager.checkAuthorizationStatus()
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "feature_gate")
        }
        .overlay(alignment: .top) {
            if let bannerText = quotaBannerText {
                PaywallBanner(text: bannerText)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.top, DS.Spacing.sm)
            }
        }
    }

    private func generateRoutine() {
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
        var goal = "Create a bedtime routine for a \(selectedAge) year old child"

        // Add night type context
        switch selectedNightType {
        case "weekend":
            goal += " for a weekend night (can be more relaxed, slightly later bedtime)"
        default: // school
            goal += " for a school night (efficient but calming)"
        }

        // Add energy level context
        switch selectedEnergy {
        case "overtired":
            goal += ". The child is overtired tonight, so include extra calming activities and shorter transitions"
        case "energetic":
            goal += ". The child has extra energy tonight, so include some physical wind-down activities before the calming routine"
        default: // typical
            goal += ". Include a good balance of activities to help wind down"
        }

        // Call Routine agent via AssistClient
        assistClient.generateBedtimeRoutine(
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
                    Analytics.capture("routine_generated")
                    // Update UI with routine data
                    planText = data.planText
                    routineSteps = data.steps
                    runModeSteps = data.runModeSteps  // Step 42: Run Mode steps
                    totalDuration = nil
                    errorMessage = nil

                case .failure(let error):
                    // Show error message
                    errorMessage = "Could not generate routine: \(error.localizedDescription)"
                    routineSteps = []
                    runModeSteps = []
                    totalDuration = nil
                }
            }
        )
    }

    private func saveCurrentRoutine() {
        guard !planText.isEmpty else { return }

        isSaving = true
        errorMessage = nil
        saveSuccessMessage = nil

        // Build payload with plan text and structured data
        var payload: [String: AnyCodable] = [:]
        payload["plan_text"] = AnyCodable(planText)

        // Add routine steps if available
        if !routineSteps.isEmpty {
            let stepsArray = routineSteps.map { step -> [String: AnyCodable] in
                var stepDict: [String: AnyCodable] = [:]
                stepDict["time_label"] = AnyCodable(step.timeLabel)
                stepDict["title"] = AnyCodable(step.title)
                stepDict["description"] = AnyCodable(step.description)
                return stepDict
            }
            payload["steps"] = AnyCodable(stepsArray.map { AnyCodable($0) })
        }

        // Add total duration if available
        if let duration = totalDuration {
            payload["total_duration"] = AnyCodable(duration)
        }

        // Generate title with date
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        let title = "Bedtime Routine - \(formatter.string(from: Date()))"

        Task {
            do {
                _ = try await artifactsClient.saveArtifact(
                    type: .bedtimeRoutine,
                    title: title,
                    payload: payload
                )
                isSaving = false
                saveSuccessMessage = "Routine saved successfully!"

                // Clear success message after 3 seconds
                DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                    saveSuccessMessage = nil
                }
            } catch {
                isSaving = false
                errorMessage = "Failed to save routine: \(error.localizedDescription)"
            }
        }
    }

    private func handleBedtimeReminderToggle(_ enabled: Bool) {
        Task {
            // Request authorization if needed
            let authorized = await notificationManager.requestAuthorizationIfNeeded()

            guard authorized else {
                // Revert toggle if not authorized
                await MainActor.run {
                    bedtimeReminderEnabled = false
                    errorMessage = "Please enable notifications in Settings to receive reminders."
                }
                return
            }

            if enabled {
                // Extract hour and minute from selected time
                let calendar = Calendar.current
                let hour = calendar.component(.hour, from: bedtimeReminderTime)
                let minute = calendar.component(.minute, from: bedtimeReminderTime)

                // Schedule bedtime reminder at user-selected time
                notificationManager.scheduleBedtimeReminder(
                    hour: hour,
                    minute: minute,
                    title: "Time for Bedtime Routine",
                    body: "Start winding down for a peaceful bedtime.",
                    weekdaysOnly: false
                )

                // Format time for display
                let formatter = DateFormatter()
                formatter.timeStyle = .short
                let timeString = formatter.string(from: bedtimeReminderTime)

                await MainActor.run {
                    saveSuccessMessage = "Reminder set for \(timeString) daily"
                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                }
            } else {
                // Cancel bedtime reminder
                notificationManager.cancelBedtimeReminder()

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

            // Create event with current bedtime routine
            do {
                try await calendarManager.createBedtimeEvent(
                    title: "Bedtime Routine",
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
                    intent: "routines",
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

#Preview {
    BedtimeRoutineView()
}
