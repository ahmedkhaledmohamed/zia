//
//  DailyBriefingWidget.swift
//  ZiaWidgets
//
//  M1.1: Large widget showing daily briefing summary
//

import WidgetKit
import SwiftUI

// MARK: - Timeline Entry

struct DailyBriefingEntry: TimelineEntry {
    let date: Date
    let briefingData: WidgetBriefingData?
}

// MARK: - Timeline Provider

struct DailyBriefingProvider: TimelineProvider {
    func placeholder(in context: Context) -> DailyBriefingEntry {
        DailyBriefingEntry(date: Date(), briefingData: .placeholder)
    }

    func getSnapshot(in context: Context, completion: @escaping (DailyBriefingEntry) -> Void) {
        let data = WidgetDataStore.read(WidgetBriefingData.self, forKey: WidgetDataKey.briefingData)
        completion(DailyBriefingEntry(date: Date(), briefingData: data ?? .placeholder))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<DailyBriefingEntry>) -> Void) {
        let data = WidgetDataStore.read(WidgetBriefingData.self, forKey: WidgetDataKey.briefingData)
        let entry = DailyBriefingEntry(date: Date(), briefingData: data)

        // Update every 4 hours
        let nextUpdate = Date().addingTimeInterval(4 * 3600)
        let timeline = Timeline(entries: [entry], policy: .after(nextUpdate))
        completion(timeline)
    }
}

// MARK: - Widget View

struct DailyBriefingView: View {
    let entry: DailyBriefingEntry

    private var greeting: String {
        let hour = Calendar.current.component(.hour, from: Date())
        if hour < 12 { return "Good morning" }
        else if hour < 17 { return "Good afternoon" }
        else { return "Good evening" }
    }

    var body: some View {
        if let briefing = entry.briefingData {
            VStack(alignment: .leading, spacing: 10) {
                // Header
                HStack {
                    Image(systemName: greetingIcon)
                        .font(.system(size: 18))
                        .foregroundColor(.orange)

                    Text(greeting)
                        .font(.headline)
                        .foregroundColor(.primary)

                    Spacer()
                }

                Divider()

                // Meals section
                if !briefing.meals.isEmpty {
                    VStack(alignment: .leading, spacing: 4) {
                        Label("Meals", systemImage: "fork.knife")
                            .font(.caption.weight(.semibold))
                            .foregroundColor(Color(hex: "#10B981"))

                        ForEach(briefing.meals.prefix(2), id: \.self) { meal in
                            Text(meal)
                                .font(.caption)
                                .foregroundColor(.secondary)
                                .lineLimit(1)
                        }
                    }
                }

                // Reminders section
                if !briefing.reminders.isEmpty {
                    VStack(alignment: .leading, spacing: 4) {
                        Label("Reminders", systemImage: "bell.fill")
                            .font(.caption.weight(.semibold))
                            .foregroundColor(Color(hex: "#3B82F6"))

                        ForEach(briefing.reminders.prefix(2), id: \.self) { reminder in
                            Text(reminder)
                                .font(.caption)
                                .foregroundColor(.secondary)
                                .lineLimit(1)
                        }
                    }
                }

                // Streak
                if let streakMessage = briefing.streakMessage {
                    HStack(spacing: 4) {
                        Image(systemName: "flame.fill")
                            .font(.caption)
                            .foregroundColor(.orange)
                        Text(streakMessage)
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }

                Spacer(minLength: 0)
            }
            .padding()
        } else {
            // Empty state
            VStack(spacing: 12) {
                Image(systemName: greetingIcon)
                    .font(.system(size: 36))
                    .foregroundColor(.orange)

                Text("\(greeting)!")
                    .font(.headline)

                Text("Open Zia to set up your day")
                    .font(.subheadline)
                    .foregroundColor(.secondary)
            }
            .padding()
        }
    }

    private var greetingIcon: String {
        let hour = Calendar.current.component(.hour, from: Date())
        if hour < 12 { return "sun.max.fill" }
        else if hour < 17 { return "sun.haze.fill" }
        else { return "moon.stars.fill" }
    }
}

// MARK: - Widget Definition

struct DailyBriefingWidget: Widget {
    let kind = "DailyBriefing"

    var body: some WidgetConfiguration {
        StaticConfiguration(kind: kind, provider: DailyBriefingProvider()) { entry in
            DailyBriefingView(entry: entry)
                .containerBackground(.fill.tertiary, for: .widget)
                .widgetURL(URL(string: "zia://home"))
        }
        .configurationDisplayName("Daily Briefing")
        .description("Your family's day at a glance")
        .supportedFamilies([.systemLarge])
    }
}
