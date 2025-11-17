import SwiftUI

// MARK: - Mock Routine Block Model

struct RoutineBlock: Identifiable {
    let id = UUID()
    let time: String
    let title: String
    let duration: String
    let icon: String
}

// MARK: - BedtimeRoutineView

struct BedtimeRoutineView: View {
    @State private var isSaving = false
    @State private var showSuccessMessage = false

    // Mock bedtime routine blocks
    private let routineBlocks: [RoutineBlock] = [
        RoutineBlock(
            time: "7:30 PM",
            title: "Dinner & Clean Up",
            duration: "30 min",
            icon: "fork.knife"
        ),
        RoutineBlock(
            time: "8:00 PM",
            title: "Bath Time",
            duration: "20 min",
            icon: "drop.fill"
        ),
        RoutineBlock(
            time: "8:20 PM",
            title: "Story Time",
            duration: "15 min",
            icon: "book.fill"
        ),
        RoutineBlock(
            time: "8:35 PM",
            title: "Lights Out",
            duration: "5 min",
            icon: "moon.fill"
        )
    ]

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Bedtime Routine")
                            .font(DS.Typography.displayMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("A consistent routine for better sleep")
                            .font(DS.Typography.bodyLarge)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .padding(.top, DS.Spacing.md)

                    // Total Duration Card
                    DSCard {
                        HStack {
                            Image(systemName: "clock.fill")
                                .foregroundColor(DS.Colors.primary)
                                .font(.system(size: 24))

                            VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                Text("Total Duration")
                                    .font(DS.Typography.labelMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                                Text("70 minutes")
                                    .font(DS.Typography.titleMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                            }

                            Spacer()

                            VStack(alignment: .trailing, spacing: DS.Spacing.xxs) {
                                Text("Target Bedtime")
                                    .font(DS.Typography.labelMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                                Text("8:35 PM")
                                    .font(DS.Typography.titleMedium)
                                    .foregroundColor(DS.Colors.primary)
                            }
                        }
                    }

                    // Routine Blocks
                    VStack(spacing: DS.Spacing.sm) {
                        Text("Schedule")
                            .font(DS.Typography.titleSmall)
                            .foregroundColor(DS.Colors.textPrimary)

                        ForEach(routineBlocks) { block in
                            RoutineBlockCard(block: block)
                        }
                    }

                    // Action Buttons
                    VStack(spacing: DS.Spacing.sm) {
                        if showSuccessMessage {
                            HStack {
                                Image(systemName: "checkmark.circle.fill")
                                    .foregroundColor(DS.Colors.success)
                                Text("Routine saved successfully!")
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.success)
                            }
                            .padding(DS.Spacing.sm)
                            .frame(maxWidth: .infinity)
                            .background(DS.Colors.success.opacity(0.1))
                            .cornerRadius(DS.Radius.md)
                        }

                        DSButton(
                            isSaving ? "Saving..." : "Save as Routine",
                            icon: "checkmark.circle.fill",
                            style: .primary
                        ) {
                            saveRoutine()
                        }
                        .disabled(isSaving)

                        DSButton(
                            "Customize Routine",
                            icon: "slider.horizontal.3",
                            style: .secondary
                        ) {
                            customizeRoutine()
                        }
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

    private func saveRoutine() {
        isSaving = true
        showSuccessMessage = false

        // TODO: Step 24 - Wire to real /v1/assist/stream API with mode="routines"
        // For now, just simulate saving
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) {
            isSaving = false
            showSuccessMessage = true

            // Hide success message after 3 seconds
            DispatchQueue.main.asyncAfter(deadline: .now() + 3.0) {
                withAnimation {
                    showSuccessMessage = false
                }
            }
        }
    }

    private func customizeRoutine() {
        // TODO: Step 24 - Open customization sheet
        print("Customize routine tapped")
    }
}

// MARK: - Routine Block Card

struct RoutineBlockCard: View {
    let block: RoutineBlock

    var body: some View {
        HStack(spacing: DS.Spacing.md) {
            // Icon
            ZStack {
                Circle()
                    .fill(DS.Colors.primary.opacity(0.1))
                    .frame(width: 48, height: 48)

                Image(systemName: block.icon)
                    .foregroundColor(DS.Colors.primary)
                    .font(.system(size: 20))
            }

            // Content
            VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                Text(block.title)
                    .font(DS.Typography.bodyLarge)
                    .foregroundColor(DS.Colors.textPrimary)

                HStack(spacing: DS.Spacing.xs) {
                    Text(block.time)
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.textSecondary)

                    Text("•")
                        .foregroundColor(DS.Colors.textTertiary)

                    Text(block.duration)
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.textSecondary)
                }
            }

            Spacer()

            // Chevron
            Image(systemName: "chevron.right")
                .foregroundColor(DS.Colors.textTertiary)
                .font(.system(size: 14))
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

#Preview("Routine Block") {
    RoutineBlockCard(
        block: RoutineBlock(
            time: "8:00 PM",
            title: "Bath Time",
            duration: "20 min",
            icon: "drop.fill"
        )
    )
    .padding()
    .background(DS.Colors.background)
}
