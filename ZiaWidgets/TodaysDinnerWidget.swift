//
//  TodaysDinnerWidget.swift
//  ZiaWidgets
//
//  M1.1: Medium widget showing tonight's dinner
//

import WidgetKit
import SwiftUI

// MARK: - Timeline Entry

struct TodaysDinnerEntry: TimelineEntry {
    let date: Date
    let mealData: WidgetMealData?
}

// MARK: - Timeline Provider

struct TodaysDinnerProvider: TimelineProvider {
    func placeholder(in context: Context) -> TodaysDinnerEntry {
        TodaysDinnerEntry(date: Date(), mealData: .placeholder)
    }

    func getSnapshot(in context: Context, completion: @escaping (TodaysDinnerEntry) -> Void) {
        let data = WidgetDataStore.read(WidgetMealData.self, forKey: WidgetDataKey.mealData)
        completion(TodaysDinnerEntry(date: Date(), mealData: data ?? .placeholder))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<TodaysDinnerEntry>) -> Void) {
        let data = WidgetDataStore.read(WidgetMealData.self, forKey: WidgetDataKey.mealData)
        let entry = TodaysDinnerEntry(date: Date(), mealData: data)

        // Update tomorrow at 3 PM (before dinner prep)
        let nextUpdate = Calendar.current.nextDate(
            after: Date(),
            matching: DateComponents(hour: 15, minute: 0),
            matchingPolicy: .nextTime
        ) ?? Date().addingTimeInterval(4 * 3600)

        let timeline = Timeline(entries: [entry], policy: .after(nextUpdate))
        completion(timeline)
    }
}

// MARK: - Widget View

struct TodaysDinnerView: View {
    let entry: TodaysDinnerEntry

    var body: some View {
        if let meal = entry.mealData {
            HStack(spacing: 12) {
                // Icon
                ZStack {
                    Circle()
                        .fill(Color(hex: "#10B981").opacity(0.15))
                        .frame(width: 44, height: 44)

                    Image(systemName: "fork.knife")
                        .font(.system(size: 20))
                        .foregroundColor(Color(hex: "#10B981"))
                }

                VStack(alignment: .leading, spacing: 4) {
                    Text("Tonight's Dinner")
                        .font(.caption)
                        .foregroundColor(.secondary)

                    Text(meal.mealName)
                        .font(.headline)
                        .foregroundColor(.primary)
                        .lineLimit(1)

                    Text(meal.mealDescription)
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .lineLimit(2)
                }

                Spacer(minLength: 0)
            }
            .padding()
        } else {
            // Empty state
            VStack(spacing: 8) {
                Image(systemName: "fork.knife")
                    .font(.system(size: 28))
                    .foregroundColor(Color(hex: "#10B981"))

                Text("Plan tonight's dinner")
                    .font(.subheadline.weight(.medium))
                    .foregroundColor(.primary)

                Text("Open Zia to get started")
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            .padding()
        }
    }
}

// MARK: - Widget Definition

struct TodaysDinnerWidget: Widget {
    let kind = "TodaysDinner"

    var body: some WidgetConfiguration {
        StaticConfiguration(kind: kind, provider: TodaysDinnerProvider()) { entry in
            TodaysDinnerView(entry: entry)
                .containerBackground(.fill.tertiary, for: .widget)
                .widgetURL(URL(string: "zia://meals"))
        }
        .configurationDisplayName("Tonight's Dinner")
        .description("See what's for dinner tonight")
        .supportedFamilies([.systemMedium])
    }
}

// MARK: - Color Extension (for widget target)

extension Color {
    init(hex: String) {
        let hex = hex.trimmingCharacters(in: CharacterSet(charactersIn: "#"))
        let scanner = Scanner(string: hex)
        var rgbValue: UInt64 = 0
        scanner.scanHexInt64(&rgbValue)

        let r = Double((rgbValue & 0xFF0000) >> 16) / 255.0
        let g = Double((rgbValue & 0x00FF00) >> 8) / 255.0
        let b = Double(rgbValue & 0x0000FF) / 255.0

        self.init(red: r, green: g, blue: b)
    }
}
