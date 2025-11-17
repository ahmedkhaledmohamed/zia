import SwiftUI

// MARK: - BedtimeRoutineView

struct BedtimeRoutineView: View {
    @StateObject private var assistClient = AssistClient()
    @State private var isGenerating = false
    @State private var statusMessage = ""
    @State private var errorMessage: String?

    // Dynamic routine data from backend
    @State private var routineSteps: [RoutineStep] = []
    @State private var planText: String = ""
    @State private var totalDuration: Int?

    // User inputs
    @State private var childAge: String = ""
    @State private var specialRequests: String = ""

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Bedtime Routine")
                            .font(DS.Typography.displayMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        if routineSteps.isEmpty && !isGenerating {
                            Text("Generate a bedtime routine to get started")
                                .font(DS.Typography.bodyLarge)
                                .foregroundColor(DS.Colors.textSecondary)
                        } else if !routineSteps.isEmpty {
                            Text("\(routineSteps.count) steps for a consistent routine")
                                .font(DS.Typography.bodyLarge)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    }
                    .padding(.top, DS.Spacing.md)

                    // Loading indicator
                    if isGenerating {
                        HStack {
                            ProgressView()
                                .padding(.trailing, DS.Spacing.sm)
                            Text(statusMessage.isEmpty ? "Generating routine..." : statusMessage)
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(DS.Colors.textSecondary)
                                .italic()
                            Spacer()
                        }
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                    }

                    // Error message
                    if let error = errorMessage {
                        HStack {
                            Image(systemName: "exclamationmark.triangle.fill")
                                .foregroundColor(.red)
                            Text(error)
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(.red)
                            Spacer()
                        }
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                    }

                    // Total Duration Card (only show if we have data)
                    if let duration = totalDuration, duration > 0 {
                        DSCard {
                            HStack {
                                Image(systemName: "clock.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 24))

                                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                    Text("Total Duration")
                                        .font(DS.Typography.labelMedium)
                                        .foregroundColor(DS.Colors.textSecondary)
                                    Text("\(duration) minutes")
                                        .font(DS.Typography.titleMedium)
                                        .foregroundColor(DS.Colors.textPrimary)
                                }

                                Spacer()
                            }
                        }
                    }

                    // Routine Steps
                    if !routineSteps.isEmpty {
                        VStack(spacing: DS.Spacing.sm) {
                            Text("Schedule")
                                .font(DS.Typography.titleSmall)
                                .foregroundColor(DS.Colors.textPrimary)

                            ForEach(routineSteps) { step in
                                RoutineStepCard(step: step)
                            }
                        }
                    }

                    // Action Buttons
                    VStack(spacing: DS.Spacing.sm) {
                        DSButton(
                            routineSteps.isEmpty ? "Generate Routine" : "Regenerate Routine",
                            icon: routineSteps.isEmpty ? "sparkles" : "arrow.clockwise",
                            style: routineSteps.isEmpty ? .primary : .secondary
                        ) {
                            generateRoutine()
                        }
                        .disabled(isGenerating)

                        // TODO: Add "Save to Calendar" or "Set Reminders" button in future
                    }
                    .padding(.top, DS.Spacing.sm)
                }
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)
            .navigationTitle("Bedtime Routine")
            .navigationBarTitleDisplayMode(.inline)
        }
    }

    private func generateRoutine() {
        guard !isGenerating else { return }

        isGenerating = true
        statusMessage = ""
        errorMessage = nil

        // Build goal from user inputs
        var goal = "Create a bedtime routine"
        if !childAge.isEmpty {
            goal += " for a \(childAge) year old"
        }
        if !specialRequests.isEmpty {
            goal += ". \(specialRequests)"
        }

        // Call Routine agent via AssistClient
        assistClient.generateBedtimeRoutine(
            goal: goal,
            onProgress: { progress in
                statusMessage = progress
            },
            completion: { result in
                isGenerating = false
                statusMessage = ""

                switch result {
                case .success(let data):
                    // Update UI with routine data
                    planText = data.planText
                    routineSteps = data.steps
                    totalDuration = nil  // Backend doesn't currently provide this
                    errorMessage = nil

                case .failure(let error):
                    // Show error message
                    errorMessage = "Could not generate routine: \(error.localizedDescription)"
                    routineSteps = []
                    totalDuration = nil
                }
            }
        )
    }
}

// MARK: - Routine Step Card

struct RoutineStepCard: View {
    let step: RoutineStep

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            // Header with time label
            HStack {
                Text(step.timeLabel)
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(DS.Colors.primary)
                    .padding(.horizontal, DS.Spacing.sm)
                    .padding(.vertical, DS.Spacing.xxs)
                    .background(DS.Colors.primary.opacity(0.1))
                    .cornerRadius(DS.Radius.sm)

                Spacer()
            }

            // Title
            Text(step.title)
                .font(DS.Typography.titleSmall)
                .foregroundColor(DS.Colors.textPrimary)

            // Description
            Text(step.description)
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textSecondary)
                .lineLimit(nil)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .shadow(color: Color.black.opacity(0.03), radius: 4, x: 0, y: 2)
    }
}

#Preview {
    BedtimeRoutineView()
}

#Preview("Routine Step") {
    RoutineStepCard(
        step: RoutineStep(
            timeLabel: "8:00 PM",
            title: "Bath Time",
            description: "Give your child a warm bath to help them relax and wind down before bed. Keep the water at a comfortable temperature and use this time for gentle play."
        )
    )
    .padding()
    .background(DS.Colors.background)
}
