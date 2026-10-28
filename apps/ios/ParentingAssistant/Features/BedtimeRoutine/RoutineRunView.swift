import SwiftUI
import WidgetKit

// MARK: - RoutineRunView (Step 42)
/// Interactive step-by-step routine execution view with timer and progress tracking

struct RoutineRunView: View {
    let steps: [RoutineRunStep]
    let routineType: String
    let artifactId: Int?
    let onComplete: () -> Void
    let onAbandon: () -> Void

    @StateObject private var runClient = RoutineRunClient()
    @State private var currentStepIndex = 0
    @State private var elapsedSeconds = 0
    @State private var stepStartTime: Date?
    @State private var completedSteps: Set<Int> = []
    @State private var skippedSteps: Set<Int> = []
    @State private var showCompletionSheet = false
    @State private var showAbandonAlert = false
    @State private var rating: Int = 0
    @State private var runId: Int?

    @Environment(\.dismiss) private var dismiss

    // Timer for elapsed time tracking
    let timer = Timer.publish(every: 1, on: .main, in: .common).autoconnect()

    var body: some View {
        NavigationStack {
            ZStack {
                DS.Colors.background.ignoresSafeArea()

                VStack(spacing: 0) {
                    // Progress bar
                    ProgressBarView(
                        current: completedSteps.count + skippedSteps.count,
                        total: steps.count
                    )
                    .padding(.horizontal, DS.Spacing.lg)
                    .padding(.top, DS.Spacing.md)

                    // Main content
                    ScrollView {
                        VStack(spacing: DS.Spacing.xl) {
                            // Current step card
                            if currentStepIndex < steps.count {
                                CurrentStepCard(
                                    step: steps[currentStepIndex],
                                    stepNumber: currentStepIndex + 1,
                                    totalSteps: steps.count,
                                    elapsedSeconds: elapsedSeconds
                                )
                            }

                            // Action buttons
                            if currentStepIndex < steps.count {
                                StepActionButtons(
                                    onComplete: completeCurrentStep,
                                    onSkip: skipCurrentStep,
                                    isLastStep: currentStepIndex == steps.count - 1
                                )
                            }

                            // Step timeline
                            StepTimelineView(
                                steps: steps,
                                currentStepIndex: currentStepIndex,
                                completedSteps: completedSteps,
                                skippedSteps: skippedSteps
                            )
                        }
                        .padding(DS.Spacing.lg)
                    }
                }
            }
            .navigationTitle(routineType.capitalized + " Routine")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button("End Early") {
                        showAbandonAlert = true
                    }
                    .foregroundColor(DS.Colors.textSecondary)
                }
            }
            .alert("End Routine Early?", isPresented: $showAbandonAlert) {
                Button("Cancel", role: .cancel) { }
                Button("End", role: .destructive) {
                    abandonRun()
                }
            } message: {
                Text("You've completed \(completedSteps.count) of \(steps.count) steps. Are you sure you want to end early?")
            }
            .sheet(isPresented: $showCompletionSheet) {
                CompletionSheet(
                    rating: $rating,
                    stepsCompleted: completedSteps.count,
                    stepsSkipped: skippedSteps.count,
                    totalSteps: steps.count,
                    elapsedMinutes: elapsedSeconds / 60,
                    onDone: { selectedRating in
                        finishRun(rating: selectedRating)
                    }
                )
                .presentationDetents([.medium])
            }
            .onReceive(timer) { _ in
                if stepStartTime != nil {
                    elapsedSeconds += 1
                }
            }
            .task {
                Analytics.capture("routine_run_started", properties: ["steps_total": steps.count])
                await startRun()
            }
        }
    }

    // MARK: - Run Management

    private func startRun() async {
        do {
            let id = try await runClient.startRun(
                artifactId: artifactId,
                routineType: routineType,
                totalSteps: steps.count
            )
            runId = id
            stepStartTime = Date()

            // Mark first step as started
            if let id = runId {
                runClient.startStepAsync(runId: id, stepOrder: 0)
            }
        } catch {
            print("Failed to start run: \(error)")
            // Continue anyway - local tracking still works
            stepStartTime = Date()
        }
    }

    private func completeCurrentStep() {
        completedSteps.insert(currentStepIndex)

        // Sync to server
        if let id = runId {
            runClient.completeStepAsync(runId: id, stepOrder: currentStepIndex)
        }

        moveToNextStep()
    }

    private func skipCurrentStep() {
        skippedSteps.insert(currentStepIndex)

        // Sync to server
        if let id = runId {
            runClient.skipStepAsync(runId: id, stepOrder: currentStepIndex)
        }

        moveToNextStep()
    }

    private func moveToNextStep() {
        if currentStepIndex < steps.count - 1 {
            currentStepIndex += 1
            // Mark next step as started
            if let id = runId {
                runClient.startStepAsync(runId: id, stepOrder: currentStepIndex)
            }
        } else {
            // All steps done
            showCompletionSheet = true
        }
    }

    private func abandonRun() {
        if let id = runId {
            Task {
                try? await runClient.abandonRun(runId: id)
            }
        }
        onAbandon()
        dismiss()
    }

    private func finishRun(rating: Int?) {
        Analytics.capture("routine_run_completed", properties: [
            "steps_completed": completedSteps.count,
            "duration_s": elapsedSeconds,
        ])
        if let id = runId {
            Task {
                do {
                    _ = try await runClient.completeRun(runId: id, rating: rating, notes: nil)
                } catch {
                    print("Failed to complete run: \(error)")
                }
            }
        }

        // Track for App Store review prompt
        ReviewManager.shared.recordRoutineCompleted()

        // M1.1: Update streak widget after routine completion
        // M1.2: Schedule streak-aware notifications
        Task {
            try? await runClient.fetchStats()
            if let stats = runClient.stats {
                let streakData = WidgetStreakData(
                    currentStreak: stats.currentStreak,
                    longestStreak: stats.currentStreak, // API doesn't track longest separately
                    lastCompletedDate: Date()
                )
                WidgetDataStore.write(streakData, forKey: WidgetDataKey.streakData)
                WidgetCenter.shared.reloadTimelines(ofKind: "RoutineStreak")

                // M1.2: Schedule streak protection for tomorrow
                NotificationManager.shared.scheduleStreakProtection(
                    routineTime: Date(), // Use current time as the routine time baseline
                    currentStreak: stats.currentStreak
                )
            }
        }

        showCompletionSheet = false
        onComplete()
        dismiss()
    }
}

// MARK: - Progress Bar

struct ProgressBarView: View {
    let current: Int
    let total: Int

    var progress: Double {
        guard total > 0 else { return 0 }
        return Double(current) / Double(total)
    }

    var body: some View {
        GeometryReader { geometry in
            ZStack(alignment: .leading) {
                RoundedRectangle(cornerRadius: 4)
                    .fill(DS.Colors.surface)
                    .frame(height: 8)

                RoundedRectangle(cornerRadius: 4)
                    .fill(DS.Colors.featureRoutines)
                    .frame(width: geometry.size.width * progress, height: 8)
                    .animation(.easeInOut(duration: 0.3), value: progress)
            }
        }
        .frame(height: 8)
    }
}

// MARK: - Current Step Card

struct CurrentStepCard: View {
    let step: RoutineRunStep
    let stepNumber: Int
    let totalSteps: Int
    let elapsedSeconds: Int

    var body: some View {
        VStack(spacing: DS.Spacing.lg) {
            // Step indicator
            HStack {
                Text("Step \(stepNumber) of \(totalSteps)")
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(DS.Colors.textSecondary)

                Spacer()

                // Timer
                HStack(spacing: DS.Spacing.xs) {
                    Image(systemName: "clock.fill")
                        .foregroundColor(DS.Colors.featureRoutines)
                    Text(formatTime(elapsedSeconds))
                        .font(DS.Typography.labelMedium.monospacedDigit())
                        .foregroundColor(DS.Colors.textPrimary)
                }
            }

            // Icon
            Image(systemName: step.icon)
                .font(.system(size: 64))
                .foregroundColor(DS.Colors.featureRoutines)
                .frame(height: 80)

            // Title
            Text(step.title)
                .font(DS.Typography.titleLarge)
                .foregroundColor(DS.Colors.textPrimary)
                .multilineTextAlignment(.center)

            // Description
            if !step.description.isEmpty {
                Text(step.description)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
            }

            // Estimated duration
            HStack(spacing: DS.Spacing.xs) {
                Image(systemName: "timer")
                    .foregroundColor(DS.Colors.textTertiary)
                Text("~\(step.durationMinutes) min")
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textTertiary)
            }
        }
        .padding(DS.Spacing.xl)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.lg)
        .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 4)
    }

    private func formatTime(_ seconds: Int) -> String {
        let mins = seconds / 60
        let secs = seconds % 60
        return String(format: "%d:%02d", mins, secs)
    }
}

// MARK: - Step Action Buttons

struct StepActionButtons: View {
    let onComplete: () -> Void
    let onSkip: () -> Void
    let isLastStep: Bool

    var body: some View {
        VStack(spacing: DS.Spacing.md) {
            // Complete button
            Button(action: onComplete) {
                HStack {
                    Image(systemName: "checkmark.circle.fill")
                    Text(isLastStep ? "Finish Routine" : "Done, Next Step")
                }
                .font(DS.Typography.titleSmall)
                .foregroundColor(.white)
                .frame(maxWidth: .infinity)
                .padding(.vertical, DS.Spacing.md)
                .background(DS.Colors.featureRoutines)
                .cornerRadius(DS.Radius.pill)
            }

            // Skip button
            Button(action: onSkip) {
                HStack {
                    Image(systemName: "forward.fill")
                    Text("Skip This Step")
                }
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textSecondary)
                .frame(maxWidth: .infinity)
                .padding(.vertical, DS.Spacing.sm)
            }
        }
    }
}

// MARK: - Step Timeline

struct StepTimelineView: View {
    let steps: [RoutineRunStep]
    let currentStepIndex: Int
    let completedSteps: Set<Int>
    let skippedSteps: Set<Int>

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            ForEach(Array(steps.enumerated()), id: \.offset) { index, step in
                HStack(alignment: .top, spacing: DS.Spacing.md) {
                    // Status indicator
                    ZStack {
                        Circle()
                            .fill(stepColor(for: index))
                            .frame(width: 32, height: 32)

                        if completedSteps.contains(index) {
                            Image(systemName: "checkmark")
                                .foregroundColor(.white)
                                .font(.system(size: 14, weight: .bold))
                        } else if skippedSteps.contains(index) {
                            Image(systemName: "forward.fill")
                                .foregroundColor(.white)
                                .font(.system(size: 12))
                        } else if index == currentStepIndex {
                            Circle()
                                .fill(.white)
                                .frame(width: 12, height: 12)
                        } else {
                            Text("\(index + 1)")
                                .font(DS.Typography.labelSmall)
                                .foregroundColor(.white)
                        }
                    }

                    // Step info
                    VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                        Text(step.title)
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(index <= currentStepIndex ? DS.Colors.textPrimary : DS.Colors.textTertiary)
                            .strikethrough(skippedSteps.contains(index))

                        if index == currentStepIndex {
                            Text("In progress")
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.featureRoutines)
                        }
                    }

                    Spacer()
                }
                .padding(.vertical, DS.Spacing.sm)

                // Connector line
                if index < steps.count - 1 {
                    Rectangle()
                        .fill(index < currentStepIndex ? DS.Colors.featureRoutines : DS.Colors.textTertiary.opacity(0.3))
                        .frame(width: 2, height: 24)
                        .padding(.leading, 15)
                }
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }

    private func stepColor(for index: Int) -> Color {
        if completedSteps.contains(index) {
            return DS.Colors.featureRoutines
        } else if skippedSteps.contains(index) {
            return DS.Colors.textTertiary
        } else if index == currentStepIndex {
            return DS.Colors.featureRoutines
        } else {
            return DS.Colors.textTertiary.opacity(0.5)
        }
    }
}

// MARK: - Completion Sheet

struct CompletionSheet: View {
    @Binding var rating: Int
    let stepsCompleted: Int
    let stepsSkipped: Int
    let totalSteps: Int
    let elapsedMinutes: Int
    let onDone: (Int?) -> Void

    @Environment(\.dismiss) private var dismiss

    var body: some View {
        VStack(spacing: DS.Spacing.xl) {
            // Celebration icon
            Image(systemName: "moon.stars.fill")
                .font(.system(size: 64))
                .foregroundColor(DS.Colors.featureRoutines)

            Text("Routine Complete!")
                .font(DS.Typography.titleLarge)
                .foregroundColor(DS.Colors.textPrimary)

            // Stats
            HStack(spacing: DS.Spacing.xl) {
                StatBadge(value: "\(stepsCompleted)", label: "Completed")
                if stepsSkipped > 0 {
                    StatBadge(value: "\(stepsSkipped)", label: "Skipped")
                }
                StatBadge(value: "\(elapsedMinutes)m", label: "Total Time")
            }

            // Rating
            VStack(spacing: DS.Spacing.sm) {
                Text("How did it go?")
                    .font(DS.Typography.bodyMedium)
                    .foregroundColor(DS.Colors.textSecondary)

                HStack(spacing: DS.Spacing.md) {
                    ForEach(1...5, id: \.self) { star in
                        Button {
                            rating = star
                        } label: {
                            Image(systemName: star <= rating ? "star.fill" : "star")
                                .font(.system(size: 32))
                                .foregroundColor(star <= rating ? .yellow : DS.Colors.textTertiary)
                        }
                    }
                }
            }

            // Done button
            Button {
                onDone(rating > 0 ? rating : nil)
            } label: {
                Text("Done")
                    .font(DS.Typography.titleSmall)
                    .foregroundColor(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, DS.Spacing.md)
                    .background(DS.Colors.featureRoutines)
                    .cornerRadius(DS.Radius.pill)
            }
        }
        .padding(DS.Spacing.xl)
    }
}

struct StatBadge: View {
    let value: String
    let label: String

    var body: some View {
        VStack(spacing: DS.Spacing.xxs) {
            Text(value)
                .font(DS.Typography.titleSmall)
                .foregroundColor(DS.Colors.featureRoutines)
            Text(label)
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textSecondary)
        }
    }
}

// MARK: - Preview

#Preview {
    RoutineRunView(
        steps: [
            RoutineRunStep(order: 0, title: "Bath Time", description: "Start with a warm, relaxing bath", icon: "drop.fill", durationMinutes: 10),
            RoutineRunStep(order: 1, title: "Pajamas", description: "Put on comfortable pajamas", icon: "tshirt.fill", durationMinutes: 5),
            RoutineRunStep(order: 2, title: "Brush Teeth", description: "Brush teeth for 2 minutes", icon: "mouth.fill", durationMinutes: 3),
            RoutineRunStep(order: 3, title: "Story Time", description: "Read 1-2 bedtime stories", icon: "book.fill", durationMinutes: 10),
            RoutineRunStep(order: 4, title: "Goodnight", description: "Hugs, kisses, and tuck in", icon: "moon.fill", durationMinutes: 5)
        ],
        routineType: "bedtime",
        artifactId: nil,
        onComplete: {},
        onAbandon: {}
    )
}
