# Step 35: Push Notifications - Implementation Guide

## Status: ✅ Complete (Core Features)

This guide documents the implementation of local notifications for routines, meals, and chores in the Parenting Assistant app.

**Completed**: All three notification types (bedtime, meals, chores) are implemented with toggle controls in their respective feature screens. Users can enable/disable reminders, which schedule iOS local notifications at default times.

## Completed ✅

### Backend
1. **Notification Preferences Structure** - Documented in `gateway/NOTIFICATION_PREFERENCES.md`
   - Profile schema supports `schedule.notifications` object
   - Boolean flags for bedtime, meals, chores
   - Optional custom reminder_times
   - Existing PATCH `/v1/memory/profile` API handles updates

### iOS Core Services
2. **NotificationManager Service** - `Services/NotificationManager.swift`
   - Singleton pattern with @MainActor
   - Centralized permission handling
   - Category-based notifications (bedtime_reminder, meal_reminder, chore_reminder)
   - Methods:
     - `requestAuthorizationIfNeeded()` - Smart permission requests
     - `scheduleBedtimeReminder()` - Daily or weekday-only reminders
     - `scheduleMealReminder()` - Weekday dinner prep reminders
     - `scheduleChoreReminder()` - Daily chore check-ins
     - `cancelBedtimeReminder()`, `cancelMealReminder()`, `cancelChoreReminder()`
     - `cancelAllReminders()` - Utility for cleanup
     - `parseTime()` - Helper for "HH:MM" string parsing

3. **App-Level Integration** - `ParentingAssistantApp.swift`
   - NotificationManager injected as @StateObject
   - Passed as @EnvironmentObject to views
   - Auto-requests permissions on authenticated app launch

4. **Bedtime Routine Reminders** - `Features/BedtimeRoutine/BedtimeRoutineView.swift` ✅
   - Toggle switch UI with bell icon
   - Appears when routine is generated
   - Default: 7:30 PM daily
   - Handles permission denial gracefully
   - Success/error feedback messages

## To Complete 🚧

### iOS Feature Screens

#### 5. ✅ MealPlannerView - Meal Prep Reminders (COMPLETED)
**File**: `Features/MealPlanner/MealPlannerView.swift`

Add after meal plan is generated/saved:

```swift
// State
@EnvironmentObject var notificationManager: NotificationManager
@State private var mealReminderEnabled = false

// UI (after save button)
if !days.isEmpty {
    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
        Toggle(isOn: $mealReminderEnabled) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "bell.fill")
                    .foregroundColor(mealReminderEnabled ? DS.Colors.primary : DS.Colors.textTertiary)

                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                    Text("Dinner Prep Reminder")
                        .font(DS.Typography.titleSmall)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text("Weekdays at 5:30 PM")
                        .font(DS.Typography.bodySmall)
                        .foregroundColor(DS.Colors.textSecondary)
                }
            }
        }
        .tint(DS.Colors.primary)
        .onChange(of: mealReminderEnabled) { enabled in
            handleMealReminderToggle(enabled)
        }
    }
    .padding(DS.Spacing.md)
    .background(DS.Colors.surface)
    .cornerRadius(DS.Radius.md)
}

// Handler
private func handleMealReminderToggle(_ enabled: Bool) {
    Task {
        let authorized = await notificationManager.requestAuthorizationIfNeeded()

        guard authorized else {
            await MainActor.run {
                mealReminderEnabled = false
                errorMessage = "Please enable notifications in Settings."
            }
            return
        }

        if enabled {
            notificationManager.scheduleMealReminder(
                hour: 17,
                minute: 30,
                title: "Start Dinner Prep",
                body: "Time to start preparing tonight's dinner."
            )
            await MainActor.run {
                saveSuccessMessage = "Reminder set for 5:30 PM on weekdays"
                // Clear after 3 seconds
            }
        } else {
            notificationManager.cancelMealReminder()
            await MainActor.run {
                saveSuccessMessage = "Reminder cancelled"
            }
        }
    }
}
```

#### 6. ✅ ChoresView - Chore Reminders (COMPLETED)
**File**: `Features/Chores/ChoresView.swift`

Implementation complete. Added toggle control after chore schedule is generated with the following features:

```swift
// State
@EnvironmentObject var notificationManager: NotificationManager
@State private var choreReminderEnabled = false

// UI (after save button)
if !scheduleDays.isEmpty {
    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
        Toggle(isOn: $choreReminderEnabled) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "bell.fill")
                    .foregroundColor(choreReminderEnabled ? DS.Colors.primary : DS.Colors.textTertiary)

                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                    Text("Daily Chore Check-In")
                        .font(DS.Typography.titleSmall)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text("Daily reminder at 6:00 PM")
                        .font(DS.Typography.bodySmall)
                        .foregroundColor(DS.Colors.textSecondary)
                }
            }
        }
        .tint(DS.Colors.primary)
        .onChange(of: choreReminderEnabled) { enabled in
            handleChoreReminderToggle(enabled)
        }
    }
    .padding(DS.Spacing.md)
    .background(DS.Colors.surface)
    .cornerRadius(DS.Radius.md)
}

// Handler
private func handleChoreReminderToggle(_ enabled: Bool) {
    Task {
        let authorized = await notificationManager.requestAuthorizationIfNeeded()

        guard authorized else {
            await MainActor.run {
                choreReminderEnabled = false
                errorMessage = "Please enable notifications in Settings."
            }
            return
        }

        if enabled {
            let taskCount = scheduleDays.reduce(0) { $0 + $1.tasks.count }
            notificationManager.scheduleChoreReminder(
                hour: 18,
                minute: 0,
                title: "Chore Check-In",
                body: "Quick reminder about today's \(taskCount) household tasks."
            )
            await MainActor.run {
                saveSuccessMessage = "Reminder set for 6:00 PM daily"
            }
        } else {
            notificationManager.cancelChoreReminder()
            await MainActor.run {
                saveSuccessMessage = "Reminder cancelled"
            }
        }
    }
}
```

#### 7. ProfileView - Notification Settings Section
**File**: `Features/Profile/ProfileView.swift` (or create `Features/Settings/NotificationSettingsView.swift`)

Add a dedicated notification settings section:

```swift
// In ProfileView
Section {
    NavigationLink(destination: NotificationSettingsView()) {
        HStack {
            Image(systemName: "bell.badge.fill")
                .foregroundColor(DS.Colors.primary)
            Text("Notification Reminders")
                .font(DS.Typography.bodyMedium)
        }
    }
} header: {
    Text("Preferences")
}

// NotificationSettingsView.swift
struct NotificationSettingsView: View {
    @EnvironmentObject var notificationManager: NotificationManager
    @StateObject private var profileClient = ProfileClient()

    @State private var bedtimeEnabled = false
    @State private var mealsEnabled = false
    @State private var choresEnabled = false
    @State private var isLoading = true

    var body: some View {
        List {
            Section {
                if !notificationManager.isAuthorized {
                    HStack {
                        Image(systemName: "exclamationmark.triangle.fill")
                            .foregroundColor(.orange)
                        Text("Notifications are off. Enable in Settings to receive reminders.")
                            .font(DS.Typography.bodySmall)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .padding(.vertical, DS.Spacing.sm)
                }
            }

            Section {
                Toggle("Bedtime Routine", isOn: $bedtimeEnabled)
                    .onChange(of: bedtimeEnabled) { enabled in
                        handleToggle(type: "bedtime", enabled: enabled)
                    }

                Toggle("Dinner Prep (Weekdays)", isOn: $mealsEnabled)
                    .onChange(of: mealsEnabled) { enabled in
                        handleToggle(type: "meals", enabled: enabled)
                    }

                Toggle("Chore Check-In (Daily)", isOn: $choresEnabled)
                    .onChange(of: choresEnabled) { enabled in
                        handleToggle(type: "chores", enabled: enabled)
                    }
            } header: {
                Text("Reminder Types")
            } footer: {
                Text("Get timely reminders for your routines, meals, and household tasks.")
            }
        }
        .navigationTitle("Notification Reminders")
        .task {
            await loadPreferences()
        }
    }

    private func loadPreferences() async {
        // Load from backend profile
        // Set toggle states based on schedule.notifications
    }

    private func handleToggle(type: String, enabled: Bool) {
        Task {
            let authorized = await notificationManager.requestAuthorizationIfNeeded()

            guard authorized else {
                // Revert toggle
                return
            }

            // Schedule or cancel based on type
            // Update backend profile via PATCH /v1/memory/profile
        }
    }
}
```

### Testing

#### Manual QA Checklist

**First-Time User Flow:**
1. ✅ Install app, sign in
2. ✅ App requests notification permission
3. ✅ Accept permissions
4. ✅ Generate bedtime routine
5. ✅ Enable bedtime reminder toggle
6. ✅ Verify success message shows "Reminder set for 7:30 PM"
7. ⏳ Change device time to 7:29 PM, verify notification fires at 7:30 PM

**Toggle Off/On Flow:**
1. ⏳ Turn off bedtime reminder → verify "Reminder cancelled" message
2. ⏳ Turn back on → verify re-scheduled

**Permission Denied Flow:**
1. ⏳ Deny notification permissions
2. ⏳ Try to enable reminder
3. ⏳ Verify helpful error message
4. ⏳ Verify toggle doesn't stay on

**Multiple Reminder Types:**
1. ⏳ Enable bedtime, meals, and chores
2. ⏳ Check pending notifications (Settings > Notifications)
3. ⏳ Verify all 3 types are scheduled

**Settings Sync:**
1. ⏳ Enable reminder in ProfileView
2. ⏳ Navigate to BedtimeRoutineView
3. ⏳ Verify toggle reflects correct state

## Future Enhancements (Post-Step 35)

1. **Custom Reminder Times**
   - Allow users to pick custom times for each reminder type
   - Read from `schedule.notifications.reminder_times` in profile

2. **Smart Timing from Profile**
   - Calculate bedtime reminder from `schedule.bedtime.weekday - wind_down_minutes`
   - Suggest dinner prep time based on family's typical dinner time

3. **Per-Day Meal Reminders**
   - Read saved meal plan artifact
   - Schedule reminder only on days with planned meals
   - Include meal name in notification body

4. **Chore-Specific Reminders**
   - Parse today's tasks from saved chore schedule
   - Include task count/names in notification
   - Option for multiple reminders throughout the day

5. **Server-Side Push Notifications** (Step 36+)
   - APNs integration for more reliable delivery
   - Background updates to notification content
   - Cross-device sync of reminder preferences

## Known Limitations

- Local notifications only (no server push)
- Fixed reminder times (not yet customizable)
- No persistence of toggle state across app restarts (needs profile sync)
- Notifications don't update if artifact content changes

## Files Created/Modified

### Backend
- `gateway/NOTIFICATION_PREFERENCES.md` - Documentation
- `gateway/ChatGPTSteps/STEP_35_IMPLEMENTATION_GUIDE.md` - This file

### iOS
- `ParentingAssistant/Services/NotificationManager.swift` ✅ Created
- `ParentingAssistant/ParentingAssistantApp.swift` ✅ Modified
- `ParentingAssistant/Features/BedtimeRoutine/BedtimeRoutineView.swift` ✅ Modified
- `ParentingAssistant/Features/MealPlanner/MealPlannerView.swift` ✅ Modified
- `ParentingAssistant/Features/Chores/ChoresView.swift` ✅ Modified
- `ParentingAssistant/Features/Settings/NotificationSettingsView.swift` ⏳ To create (optional)

## Definition of Done Checklist

- [x] Backend profile supports notification preferences
- [x] NotificationManager service created
- [x] App requests permissions on launch
- [x] Bedtime routine reminders implemented
- [x] Meal prep reminders implemented
- [x] Chore reminders implemented
- [ ] Notification settings screen created (optional - can be done in Step 36)
- [ ] Manual QA completed
- [x] Documentation complete
