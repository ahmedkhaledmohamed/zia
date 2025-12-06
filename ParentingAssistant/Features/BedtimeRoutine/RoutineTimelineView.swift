import SwiftUI

// MARK: - RoutineTimelineView

/// A timeline visualization for bedtime routine steps
/// Shows a vertical line with nodes and step cards to the right
struct RoutineTimelineView: View {
    let steps: [RoutineStep]
    let accentColor: Color

    init(steps: [RoutineStep], accentColor: Color = DS.Colors.badgeSleep) {
        self.steps = steps
        self.accentColor = accentColor
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            ForEach(Array(steps.enumerated()), id: \.element.id) { index, step in
                RoutineTimelineRow(
                    step: step,
                    isFirst: index == 0,
                    isLast: index == steps.count - 1,
                    accentColor: accentColor
                )
            }
        }
    }
}

// MARK: - RoutineTimelineRow

/// A single row in the timeline with connector line and step card
private struct RoutineTimelineRow: View {
    let step: RoutineStep
    let isFirst: Bool
    let isLast: Bool
    let accentColor: Color

    // Constants for timeline layout
    private let nodeSize: CGFloat = 16
    private let lineWidth: CGFloat = 2
    private let timelineColumnWidth: CGFloat = 32

    var body: some View {
        HStack(alignment: .top, spacing: DS.Spacing.md) {
            // Timeline column (line + node)
            timelineColumn

            // Step card
            TimelineStepCard(step: step, accentColor: accentColor)
                .padding(.bottom, isLast ? 0 : DS.Spacing.sm)
        }
    }

    private var timelineColumn: some View {
        ZStack(alignment: .top) {
            // Vertical connector line
            VStack(spacing: 0) {
                // Line above node (hidden for first item)
                Rectangle()
                    .fill(isFirst ? Color.clear : accentColor)
                    .frame(width: lineWidth, height: DS.Spacing.sm)

                // Space for node
                Spacer()
                    .frame(height: nodeSize)

                // Line below node (hidden for last item)
                if !isLast {
                    Rectangle()
                        .fill(accentColor)
                        .frame(width: lineWidth)
                }
            }
            .frame(width: timelineColumnWidth)

            // Node circle
            VStack {
                Spacer()
                    .frame(height: DS.Spacing.sm)

                TimelineNode(size: nodeSize, accentColor: accentColor)
            }
        }
        .frame(width: timelineColumnWidth)
    }
}

// MARK: - TimelineNode

/// The circular node on the timeline
private struct TimelineNode: View {
    let size: CGFloat
    let accentColor: Color

    var body: some View {
        ZStack {
            // Outer ring
            Circle()
                .fill(accentColor.opacity(0.2))
                .frame(width: size, height: size)

            // Inner filled circle
            Circle()
                .fill(accentColor)
                .frame(width: size * 0.5, height: size * 0.5)
        }
    }
}

// MARK: - TimelineStepCard

/// The step card displayed to the right of the timeline
private struct TimelineStepCard: View {
    let step: RoutineStep
    let accentColor: Color

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            // Time label badge
            Text(step.timeLabel)
                .font(DS.Typography.labelMedium)
                .foregroundColor(accentColor)
                .padding(.horizontal, DS.Spacing.sm)
                .padding(.vertical, DS.Spacing.xxs)
                .background(accentColor.opacity(0.1))
                .cornerRadius(DS.Radius.sm)

            // Title
            Text(step.title)
                .font(DS.Typography.titleSmall)
                .foregroundColor(DS.Colors.textPrimary)

            // Description
            Text(step.description)
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textSecondary)
                .lineLimit(nil)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .shadow(color: Color.black.opacity(0.03), radius: 4, x: 0, y: 2)
    }
}

// MARK: - DurationBadgeView

/// Badge showing total routine duration
struct DurationBadgeView: View {
    let duration: Int
    let isApproximate: Bool
    let accentColor: Color

    init(duration: Int, isApproximate: Bool = false, accentColor: Color = DS.Colors.badgeSleep) {
        self.duration = duration
        self.isApproximate = isApproximate
        self.accentColor = accentColor
    }

    var body: some View {
        HStack(spacing: DS.Spacing.sm) {
            Image(systemName: "clock.fill")
                .font(.system(size: 16))
                .foregroundColor(accentColor)

            Text(durationText)
                .font(DS.Typography.labelLarge)
                .foregroundColor(DS.Colors.textPrimary)
        }
        .padding(.horizontal, DS.Spacing.md)
        .padding(.vertical, DS.Spacing.sm)
        .background(accentColor.opacity(0.1))
        .cornerRadius(DS.Radius.pill)
    }

    private var durationText: String {
        if isApproximate {
            return "~\(duration) min"
        } else {
            return "\(duration) min total"
        }
    }
}

// MARK: - Previews

#Preview("RoutineTimelineView") {
    ScrollView {
        VStack(alignment: .leading, spacing: DS.Spacing.lg) {
            DurationBadgeView(duration: 45, isApproximate: true)

            RoutineTimelineView(steps: [
                RoutineStep(
                    timeLabel: "7:00 PM",
                    title: "Bath Time",
                    description: "Give your child a warm bath to help them relax and wind down before bed."
                ),
                RoutineStep(
                    timeLabel: "7:20 PM",
                    title: "Pajamas & Teeth",
                    description: "Put on cozy pajamas and brush teeth together."
                ),
                RoutineStep(
                    timeLabel: "7:30 PM",
                    title: "Story Time",
                    description: "Read 1-2 calming stories in a dimly lit room."
                ),
                RoutineStep(
                    timeLabel: "7:45 PM",
                    title: "Lights Out",
                    description: "Tuck in with a goodnight kiss. Use white noise if helpful."
                )
            ])
        }
        .padding()
    }
    .background(DS.Colors.background)
}

#Preview("Single Step") {
    RoutineTimelineView(steps: [
        RoutineStep(
            timeLabel: "8:00 PM",
            title: "Wind Down",
            description: "Begin quiet activities like coloring or gentle play."
        )
    ])
    .padding()
    .background(DS.Colors.background)
}

#Preview("Duration Badge") {
    VStack(spacing: DS.Spacing.md) {
        DurationBadgeView(duration: 30, isApproximate: false)
        DurationBadgeView(duration: 45, isApproximate: true)
        DurationBadgeView(duration: 60, isApproximate: true, accentColor: DS.Colors.featureRoutines)
    }
    .padding()
    .background(DS.Colors.background)
}
