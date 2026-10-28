import SwiftUI

/// Settings view for configuring notification preferences
struct NotificationSettingsView: View {
    @ObservedObject private var notificationManager = NotificationManager.shared
    @Environment(\.dismiss) private var dismiss

    // Morning briefing settings
    @State private var morningBriefingEnabled = false
    @State private var morningBriefingTime = Calendar.current.date(from: DateComponents(hour: 7, minute: 0)) ?? Date()

    // Evening reminder settings
    @State private var eveningReminderEnabled = false
    @State private var eveningReminderTime = Calendar.current.date(from: DateComponents(hour: 18, minute: 0)) ?? Date()

    // Bedtime reminder settings
    @State private var bedtimeReminderEnabled = false
    @State private var bedtimeReminderTime = Calendar.current.date(from: DateComponents(hour: 19, minute: 30)) ?? Date()

    // Meal reminder settings
    @State private var mealReminderEnabled = false
    @State private var mealReminderTime = Calendar.current.date(from: DateComponents(hour: 16, minute: 30)) ?? Date()

    // Chore reminder settings
    @State private var choreReminderEnabled = false
    @State private var choreReminderTime = Calendar.current.date(from: DateComponents(hour: 9, minute: 0)) ?? Date()

    // Quiet hours settings
    @State private var quietHoursEnabled = true
    @State private var quietStartTime = Calendar.current.date(from: DateComponents(hour: 21, minute: 30)) ?? Date()
    @State private var quietEndTime = Calendar.current.date(from: DateComponents(hour: 7, minute: 0)) ?? Date()

    // Weekly planning reminder
    @State private var weeklyPlanningEnabled = true

    @State private var showPermissionAlert = false
    @State private var isSyncing = false

    var body: some View {
        NavigationStack {
            List {
                // Authorization status section
                if !notificationManager.isAuthorized {
                    Section {
                        Button {
                            requestPermission()
                        } label: {
                            HStack {
                                Image(systemName: "bell.badge")
                                    .foregroundColor(.orange)
                                Text("Enable Notifications")
                                    .foregroundColor(DS.Colors.textPrimary)
                                Spacer()
                                Image(systemName: "chevron.right")
                                    .font(.system(size: 14))
                                    .foregroundColor(DS.Colors.textTertiary)
                            }
                        }
                    } header: {
                        Text("Permissions")
                    } footer: {
                        Text("Notifications help you stay on top of your family's daily routine.")
                    }
                }

                // Daily Briefings section
                Section {
                    Toggle(isOn: $morningBriefingEnabled) {
                        HStack {
                            Image(systemName: "sun.max.fill")
                                .foregroundColor(.orange)
                            Text("Morning Briefing")
                        }
                    }
                    .onChange(of: morningBriefingEnabled) { _, newValue in
                        updateMorningBriefing(enabled: newValue)
                    }

                    if morningBriefingEnabled {
                        DatePicker("Time", selection: $morningBriefingTime, displayedComponents: .hourAndMinute)
                            .onChange(of: morningBriefingTime) { _, _ in
                                updateMorningBriefing(enabled: true)
                            }
                    }

                    Toggle(isOn: $eveningReminderEnabled) {
                        HStack {
                            Image(systemName: "moon.stars.fill")
                                .foregroundColor(.purple)
                            Text("Evening Reminder")
                        }
                    }
                    .onChange(of: eveningReminderEnabled) { _, newValue in
                        updateEveningReminder(enabled: newValue)
                    }

                    if eveningReminderEnabled {
                        DatePicker("Time", selection: $eveningReminderTime, displayedComponents: .hourAndMinute)
                            .onChange(of: eveningReminderTime) { _, _ in
                                updateEveningReminder(enabled: true)
                            }
                    }
                } header: {
                    Text("Daily Briefings")
                } footer: {
                    Text("Get a personalized summary of your family's plans.")
                }

                // Activity Reminders section
                Section {
                    Toggle(isOn: $bedtimeReminderEnabled) {
                        HStack {
                            Image(systemName: "moon.fill")
                                .foregroundColor(DS.Colors.badgeSleep)
                            Text("Bedtime Routine")
                        }
                    }
                    .onChange(of: bedtimeReminderEnabled) { _, newValue in
                        updateBedtimeReminder(enabled: newValue)
                    }

                    if bedtimeReminderEnabled {
                        DatePicker("Time", selection: $bedtimeReminderTime, displayedComponents: .hourAndMinute)
                            .onChange(of: bedtimeReminderTime) { _, _ in
                                updateBedtimeReminder(enabled: true)
                            }
                    }

                    Toggle(isOn: $mealReminderEnabled) {
                        HStack {
                            Image(systemName: "fork.knife")
                                .foregroundColor(DS.Colors.badgeFresh)
                            Text("Dinner Prep")
                        }
                    }
                    .onChange(of: mealReminderEnabled) { _, newValue in
                        updateMealReminder(enabled: newValue)
                    }

                    if mealReminderEnabled {
                        DatePicker("Time", selection: $mealReminderTime, displayedComponents: .hourAndMinute)
                            .onChange(of: mealReminderTime) { _, _ in
                                updateMealReminder(enabled: true)
                            }
                    }

                    Toggle(isOn: $choreReminderEnabled) {
                        HStack {
                            Image(systemName: "checklist")
                                .foregroundColor(DS.Colors.accent)
                            Text("Chore Check-In")
                        }
                    }
                    .onChange(of: choreReminderEnabled) { _, newValue in
                        updateChoreReminder(enabled: newValue)
                    }

                    if choreReminderEnabled {
                        DatePicker("Time", selection: $choreReminderTime, displayedComponents: .hourAndMinute)
                            .onChange(of: choreReminderTime) { _, _ in
                                updateChoreReminder(enabled: true)
                            }
                    }
                } header: {
                    Text("Activity Reminders")
                } footer: {
                    Text("Reminders for specific parts of your daily routine.")
                }

                // Quiet Hours section
                Section {
                    Toggle(isOn: $quietHoursEnabled) {
                        HStack {
                            Image(systemName: "moon.zzz.fill")
                                .foregroundColor(.indigo)
                            Text("Quiet Hours")
                        }
                    }
                    .onChange(of: quietHoursEnabled) { _, _ in
                        syncPreferencesToBackend()
                    }

                    if quietHoursEnabled {
                        DatePicker("Start", selection: $quietStartTime, displayedComponents: .hourAndMinute)
                            .onChange(of: quietStartTime) { _, _ in
                                syncPreferencesToBackend()
                            }

                        DatePicker("End", selection: $quietEndTime, displayedComponents: .hourAndMinute)
                            .onChange(of: quietEndTime) { _, _ in
                                syncPreferencesToBackend()
                            }
                    }
                } header: {
                    Text("Quiet Hours")
                } footer: {
                    Text("No notifications will be sent during quiet hours, except for time-sensitive reminders like bedtime.")
                }

                // Weekly Planning section
                Section {
                    Toggle(isOn: $weeklyPlanningEnabled) {
                        HStack {
                            Image(systemName: "calendar")
                                .foregroundColor(.blue)
                            Text("Sunday Planning Reminder")
                        }
                    }
                    .onChange(of: weeklyPlanningEnabled) { _, newValue in
                        updateWeeklyPlanning(enabled: newValue)
                        syncPreferencesToBackend()
                    }
                } header: {
                    Text("Weekly")
                } footer: {
                    Text("Get a reminder on Sunday at 10am to plan the week's meals.")
                }

                // Push notification status section
                if notificationManager.isAuthorized {
                    Section {
                        HStack {
                            Image(systemName: notificationManager.isTokenRegistered ? "checkmark.circle.fill" : "xmark.circle.fill")
                                .foregroundColor(notificationManager.isTokenRegistered ? .green : .red)
                            Text("Push Notifications")
                            Spacer()
                            Text(notificationManager.isTokenRegistered ? "Connected" : "Not Connected")
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }

                        if !notificationManager.isTokenRegistered {
                            Button("Retry Connection") {
                                Task {
                                    await notificationManager.requestPushNotificationAuthorization()
                                }
                            }
                        }
                    } header: {
                        Text("Status")
                    }
                }
            }
            .navigationTitle("Notifications")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("Done") {
                        dismiss()
                    }
                }
            }
            .onAppear {
                Task {
                    await notificationManager.checkAuthorizationStatus()
                }
                loadPreferencesFromBackend()
            }
            .alert("Notifications Disabled", isPresented: $showPermissionAlert) {
                Button("Open Settings") {
                    if let url = URL(string: UIApplication.openSettingsURLString) {
                        UIApplication.shared.open(url)
                    }
                }
                Button("Cancel", role: .cancel) {}
            } message: {
                Text("Please enable notifications in Settings to receive reminders.")
            }
        }
    }

    // MARK: - Permission Request

    private func requestPermission() {
        Task {
            let granted = await notificationManager.requestAuthorization()
            if !granted {
                showPermissionAlert = true
            }
        }
    }

    // MARK: - Notification Updates

    private func updateMorningBriefing(enabled: Bool) {
        if enabled {
            let components = Calendar.current.dateComponents([.hour, .minute], from: morningBriefingTime)
            notificationManager.scheduleMorningBriefing(
                hour: components.hour ?? 7,
                minute: components.minute ?? 0
            )
        } else {
            notificationManager.cancelMorningBriefing()
        }
    }

    private func updateEveningReminder(enabled: Bool) {
        if enabled {
            let components = Calendar.current.dateComponents([.hour, .minute], from: eveningReminderTime)
            notificationManager.scheduleEveningReminder(
                hour: components.hour ?? 18,
                minute: components.minute ?? 0
            )
        } else {
            notificationManager.cancelEveningReminder()
        }
    }

    private func updateBedtimeReminder(enabled: Bool) {
        if enabled {
            let components = Calendar.current.dateComponents([.hour, .minute], from: bedtimeReminderTime)
            notificationManager.scheduleBedtimeReminder(
                hour: components.hour ?? 19,
                minute: components.minute ?? 30
            )
        } else {
            notificationManager.cancelBedtimeReminder()
        }
    }

    private func updateMealReminder(enabled: Bool) {
        if enabled {
            let components = Calendar.current.dateComponents([.hour, .minute], from: mealReminderTime)
            notificationManager.scheduleMealReminder(
                hour: components.hour ?? 16,
                minute: components.minute ?? 30
            )
        } else {
            notificationManager.cancelMealReminder()
        }
    }

    private func updateChoreReminder(enabled: Bool) {
        if enabled {
            let components = Calendar.current.dateComponents([.hour, .minute], from: choreReminderTime)
            notificationManager.scheduleChoreReminder(
                hour: components.hour ?? 9,
                minute: components.minute ?? 0
            )
        } else {
            notificationManager.cancelChoreReminder()
        }
    }

    private func updateWeeklyPlanning(enabled: Bool) {
        if enabled {
            notificationManager.scheduleWeeklyPlanning(lastWeekCount: 0)
        } else {
            notificationManager.cancelWeeklyPlanning()
        }
    }

    // MARK: - Backend Sync

    private func syncPreferencesToBackend() {
        guard !isSyncing else { return }

        Task {
            isSyncing = true
            defer { isSyncing = false }

            guard let jwt = AppSession.shared.jwt,
                  let url = URL(string: "\(AppConfig.baseURL.absoluteString)/v1/push/preferences") else {
                return
            }

            var request = URLRequest(url: url)
            request.httpMethod = "PATCH"
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

            let morningComponents = Calendar.current.dateComponents([.hour, .minute], from: morningBriefingTime)
            let eveningComponents = Calendar.current.dateComponents([.hour, .minute], from: eveningReminderTime)
            let mealComponents = Calendar.current.dateComponents([.hour, .minute], from: mealReminderTime)
            let quietStartComponents = Calendar.current.dateComponents([.hour, .minute], from: quietStartTime)
            let quietEndComponents = Calendar.current.dateComponents([.hour, .minute], from: quietEndTime)

            let body: [String: Any] = [
                "enabled": notificationManager.isAuthorized,
                "morning_briefing": morningBriefingEnabled,
                "morning_briefing_time": String(format: "%02d:%02d", morningComponents.hour ?? 7, morningComponents.minute ?? 0),
                "dinner_reminder": mealReminderEnabled,
                "dinner_reminder_time": String(format: "%02d:%02d", mealComponents.hour ?? 16, mealComponents.minute ?? 30),
                "bedtime_reminder": bedtimeReminderEnabled,
                "evening_summary": eveningReminderEnabled,
                "evening_summary_time": String(format: "%02d:%02d", eveningComponents.hour ?? 18, eveningComponents.minute ?? 0),
                "weekly_planning": weeklyPlanningEnabled,
                "quiet_start": String(format: "%02d:%02d", quietStartComponents.hour ?? 21, quietStartComponents.minute ?? 30),
                "quiet_end": String(format: "%02d:%02d", quietEndComponents.hour ?? 7, quietEndComponents.minute ?? 0)
            ]

            do {
                request.httpBody = try JSONSerialization.data(withJSONObject: body)
                let (_, response) = try await URLSession.shared.data(for: request)

                if let httpResponse = response as? HTTPURLResponse, httpResponse.statusCode == 200 {
                    print("Notification preferences synced to backend")
                } else {
                    print("Failed to sync notification preferences")
                }
            } catch {
                print("Error syncing notification preferences: \(error.localizedDescription)")
            }
        }
    }

    private func loadPreferencesFromBackend() {
        Task {
            guard let jwt = AppSession.shared.jwt,
                  let url = URL(string: "\(AppConfig.baseURL.absoluteString)/v1/push/preferences") else {
                return
            }

            var request = URLRequest(url: url)
            request.httpMethod = "GET"
            request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

            do {
                let (data, response) = try await URLSession.shared.data(for: request)

                guard let httpResponse = response as? HTTPURLResponse, httpResponse.statusCode == 200 else {
                    return
                }

                if let prefs = try JSONSerialization.jsonObject(with: data) as? [String: Any] {
                    await MainActor.run {
                        morningBriefingEnabled = prefs["morning_briefing"] as? Bool ?? false
                        eveningReminderEnabled = prefs["evening_summary"] as? Bool ?? false
                        bedtimeReminderEnabled = prefs["bedtime_reminder"] as? Bool ?? false
                        mealReminderEnabled = prefs["dinner_reminder"] as? Bool ?? false
                        weeklyPlanningEnabled = prefs["weekly_planning"] as? Bool ?? true

                        if let timeStr = prefs["morning_briefing_time"] as? String,
                           let time = parseTimeString(timeStr) {
                            morningBriefingTime = time
                        }
                        if let timeStr = prefs["evening_summary_time"] as? String,
                           let time = parseTimeString(timeStr) {
                            eveningReminderTime = time
                        }
                        if let timeStr = prefs["dinner_reminder_time"] as? String,
                           let time = parseTimeString(timeStr) {
                            mealReminderTime = time
                        }
                        if let timeStr = prefs["quiet_start"] as? String,
                           let time = parseTimeString(timeStr) {
                            quietStartTime = time
                        }
                        if let timeStr = prefs["quiet_end"] as? String,
                           let time = parseTimeString(timeStr) {
                            quietEndTime = time
                        }
                    }
                }
            } catch {
                print("Error loading notification preferences: \(error.localizedDescription)")
            }
        }
    }

    private func parseTimeString(_ timeStr: String) -> Date? {
        let components = timeStr.split(separator: ":").compactMap { Int($0) }
        guard components.count >= 2 else { return nil }
        return Calendar.current.date(from: DateComponents(hour: components[0], minute: components[1]))
    }
}

#Preview {
    NotificationSettingsView()
}
