//
//  ZiaWidgets.swift
//  ZiaWidgets
//
//  M1.1: Widget extension bundle entry point
//

import WidgetKit
import SwiftUI

@main
struct ZiaWidgets: WidgetBundle {
    var body: some Widget {
        TodaysDinnerWidget()
        RoutineStreakWidget()
        DailyBriefingWidget()
    }
}
