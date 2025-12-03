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

    @State private var showPermissionAlert = false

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
}

#Preview {
    NotificationSettingsView()
}
