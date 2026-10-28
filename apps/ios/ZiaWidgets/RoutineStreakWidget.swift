//
//  RoutineStreakWidget.swift
//  ZiaWidgets
//
//  M1.1: Small widget showing routine streak count
//

import WidgetKit
import SwiftUI

// MARK: - Timeline Entry

struct RoutineStreakEntry: TimelineEntry {
    let date: Date
    let streakData: WidgetStreakData?
}

// MARK: - Timeline Provider

struct RoutineStreakProvider: TimelineProvider {
    func placeholder(in context: Context) -> RoutineStreakEntry {
        RoutineStreakEntry(date: Date(), streakData: .placeholder)
    }

    func getSnapshot(in context: Context, completion: @escaping (RoutineStreakEntry) -> Void) {
        let data = WidgetDataStore.read(WidgetStreakData.self, forKey: WidgetDataKey.streakData)
        completion(RoutineStreakEntry(date: Date(), streakData: data ?? .placeholder))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<RoutineStreakEntry>) -> Void) {
        let data = WidgetDataStore.read(WidgetStreakData.self, forKey: WidgetDataKey.streakData)
        let entry = RoutineStreakEntry(date: Date(), streakData: data)

        // Update at midnight (new day)
        let nextUpdate = Calendar.current.startOfDay(for: Date()).addingTimeInterval(24 * 3600)
        let timeline = Timeline(entries: [entry], policy: .after(nextUpdate))
        completion(timeline)
    }
}

// MARK: - Widget View

struct RoutineStreakView: View {
    let entry: RoutineStreakEntry

    var body: some View {
        if let streak = entry.streakData {
            VStack(spacing: 6) {
                Image(systemName: "flame.fill")
                    .font(.system(size: 28))
                    .foregroundColor(.orange)

                Text("\(streak.currentStreak)")
                    .font(.system(size: 36, weight: .bold, design: .rounded))
                    .foregroundColor(.primary)

                Text("day streak")
                    .font(.caption)
                    .foregroundColor(.secondary)

                Text(motivationalText(for: streak.currentStreak))
                    .font(.caption2)
                    .foregroundColor(Color(hex: "#8B5CF6"))
                    .lineLimit(1)
            }
            .padding()
        } else {
            // Empty state
            VStack(spacing: 8) {
                Image(systemName: "moon.fill")
                    .font(.system(size: 28))
                    .foregroundColor(Color(hex: "#8B5CF6"))

                Text("Start tonight")
                    .font(.subheadline.weight(.medium))

                Text("Begin a routine")
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            .padding()
        }
    }

    private func motivationalText(for streak: Int) -> String {
        switch streak {
        case 0: return "Start tonight"
        case 1...2: return "Great start!"
        case 3...6: return "Keep going!"
        case 7...13: return "Amazing week!"
        case 14...29: return "Incredible!"
        default: return "Unstoppable!"
        }
    }
}

// MARK: - Widget Definition

struct RoutineStreakWidget: Widget {
    let kind = "RoutineStreak"

    var body: some WidgetConfiguration {
        StaticConfiguration(kind: kind, provider: RoutineStreakProvider()) { entry in
            RoutineStreakView(entry: entry)
                .containerBackground(.fill.tertiary, for: .widget)
                .widgetURL(URL(string: "zia://bedtime"))
        }
        .configurationDisplayName("Routine Streak")
        .description("Track your family's bedtime streak")
        .supportedFamilies([.systemSmall])
    }
}
