# Step 35: Notifications Testing Guide

## Quick Test Setup (Fastest Way to Test)

### Option 1: Immediate Notification Test (Recommended for Development)

Since waiting for 7:30 PM is impractical during development, here's how to test immediately:

**Modify the reminder time temporarily:**

In `BedtimeRoutineView.swift`, change the schedule time to trigger in 1 minute:

```swift
private func handleBedtimeReminderToggle(_ enabled: Bool) {
    if enabled {
        // Get current time + 1 minute for immediate testing
        let now = Date()
        let testTime = Calendar.current.date(byAdding: .minute, value: 1, to: now)!
        let components = Calendar.current.dateComponents([.hour, .minute], from: testTime)

        notificationManager.scheduleBedtimeReminder(
            hour: components.hour!,
            minute: components.minute!,
            title: "TEST: Bedtime Routine",
            body: "This should fire in 1 minute!",
            weekdaysOnly: false
        )

        print("DEBUG: Notification scheduled for \(components.hour!):\(components.minute!)")
    }
}
```

**Testing steps:**
1. Build and run the app in Xcode
2. Generate a bedtime routine
3. Toggle the reminder switch ON
4. **Immediately background the app** (cmd+shift+H in simulator or home button on device)
5. Wait 60 seconds
6. You should see the notification banner appear!

### Option 2: Use Time-Based Testing in Simulator

**Steps:**
1. Build and run app in simulator
2. Enable bedtime reminder (scheduled for 7:30 PM)
3. Go to simulator Settings > General > Date & Time
4. Turn OFF "Set Automatically"
5. Change time to 7:29 PM
6. Background the app
7. Wait 1 minute or manually change time to 7:30 PM
8. Notification should fire!

**Important:** This works better on physical devices than simulator. Simulator time changes can be glitchy.

### Option 3: Physical Device Testing (Most Reliable)

1. Build and run on your iPhone
2. Enable bedtime reminder
3. Change iPhone Settings > General > Date & Time > Set time to 7:29 PM
4. Background the app
5. Wait 1 minute
6. Notification fires at 7:30 PM!

## Detailed Testing Scenarios

### Scenario 1: First-Time User Flow ✅

**Goal:** Test the complete happy path for a new user

**Steps:**
1. Fresh install (or delete app and reinstall)
2. Sign in with Apple ID
3. **Expected:** Permission dialog appears automatically
4. Tap "Allow" on notification permission prompt
5. Navigate to Bedtime Routine
6. Tap "Generate Routine"
7. Wait for routine to generate
8. **Expected:** "Daily Bedtime Reminder" toggle appears
9. Toggle reminder ON
10. **Expected:** Success message "Reminder set for 7:30 PM daily"
11. Background the app
12. Use one of the quick test methods above
13. **Expected:** Notification appears with title "Time for Bedtime Routine"

**Pass Criteria:**
- ✅ Permission requested on first launch
- ✅ Toggle appears only when routine exists
- ✅ Success message displays
- ✅ Notification fires at scheduled time
- ✅ Notification shows correct title and body

### Scenario 2: Permission Denied Flow ⚠️

**Goal:** Ensure app handles denied permissions gracefully

**Steps:**
1. Fresh install
2. Sign in
3. When permission dialog appears, tap "Don't Allow"
4. Navigate to Bedtime Routine
5. Generate a routine
6. Toggle reminder ON
7. **Expected:** Error message "Please enable notifications in Settings to receive reminders."
8. **Expected:** Toggle automatically switches back to OFF
9. Open iOS Settings > Parenting Assistant > Notifications
10. Enable notifications
11. Return to app, toggle reminder ON again
12. **Expected:** Now works, success message appears

**Pass Criteria:**
- ✅ Error message shows when permissions denied
- ✅ Toggle reverts to OFF
- ✅ No crash or silent failure
- ✅ Works after enabling in Settings

### Scenario 3: Toggle Off/On Flow 🔄

**Goal:** Test canceling and re-scheduling

**Steps:**
1. Enable bedtime reminder (toggle ON)
2. Verify success message
3. Toggle reminder OFF
4. **Expected:** Success message "Reminder cancelled"
5. Check iOS Settings > Notifications > Scheduled (should be empty or not include bedtime)
6. Toggle reminder ON again
7. **Expected:** Reminder re-scheduled
8. Background app and verify notification fires

**Pass Criteria:**
- ✅ Can toggle off without errors
- ✅ Cancellation message appears
- ✅ Can toggle back on
- ✅ Re-scheduled notification works

### Scenario 4: App Restart Persistence ⚠️

**Goal:** Check if toggle state persists (currently NOT implemented - expected to fail)

**Steps:**
1. Enable bedtime reminder
2. Force quit app (swipe up in app switcher)
3. Relaunch app
4. Navigate to Bedtime Routine
5. **Expected (current implementation):** Toggle shows OFF (not persisted)
6. **Expected (future):** Toggle shows ON (loaded from backend profile)

**Current Status:** ❌ Not implemented
- Toggle state is NOT saved to backend yet
- Notifications ARE still scheduled (iOS remembers them)
- But UI toggle doesn't reflect this after restart

**Future Fix:** Sync toggle state with backend profile via `/v1/memory/profile`

### Scenario 5: Multiple Notification Types 📱

**Goal:** Verify multiple reminders work together (when all are implemented)

**Current:** Only bedtime reminders implemented
**Future:** Once meals and chores are added:

**Steps:**
1. Enable bedtime reminder (7:30 PM)
2. Enable meal reminder (5:30 PM weekdays)
3. Enable chore reminder (6:00 PM daily)
4. Check iOS Settings > Notifications > Parenting Assistant > Scheduled
5. **Expected:** See all 3 types scheduled
6. Test each by changing device time

**Pass Criteria:**
- ✅ All reminders schedule without conflicts
- ✅ Each fires at correct time
- ✅ Each has correct category/title

## Debugging Tools

### Check Pending Notifications (via Xcode Console)

Add this debug function to NotificationManager:

```swift
func debugPendingNotifications() async {
    let pending = await center.pendingNotificationRequests()
    print("=== PENDING NOTIFICATIONS ===")
    for request in pending {
        print("ID: \(request.identifier)")
        print("Title: \(request.content.title)")
        if let trigger = request.trigger as? UNCalendarNotificationTrigger {
            print("Trigger: \(trigger.dateComponents)")
        }
        print("---")
    }
    print("Total: \(pending.count)")
}
```

Call in your view:

```swift
.task {
    await notificationManager.debugPendingNotifications()
}
```

### Check Authorization Status

Add to your view:

```swift
Text("Auth Status: \(notificationManager.authorizationStatus.rawValue)")
    .font(.caption)
    .foregroundColor(.secondary)
```

### iOS Settings Verification

**Path:** Settings > Parenting Assistant > Notifications

Check:
- ✅ Allow Notifications is ON
- ✅ Sounds, Badges, Banners are enabled
- ✅ Under "Scheduled", see your pending notifications

## Common Issues & Solutions

### Issue 1: Notification Doesn't Appear

**Symptoms:** Toggle succeeds but no notification fires

**Debug Steps:**
1. Check authorization status (should be "authorized")
2. Run `debugPendingNotifications()` - is it scheduled?
3. Verify app is backgrounded (notifications don't show when app is active)
4. Check iOS Settings > Notifications - are they enabled?
5. Try on physical device instead of simulator

**Solutions:**
- Ensure app is backgrounded or locked
- Check Do Not Disturb is OFF
- Verify notification isn't silenced
- Restart device/simulator

### Issue 2: Permission Dialog Doesn't Appear

**Symptoms:** No prompt on first launch

**Debug Steps:**
1. Check if already granted/denied (Settings > Parenting Assistant)
2. Verify `requestAuthorizationIfNeeded()` is called
3. Check if running on simulator vs device

**Solutions:**
- Reset simulator: Device > Erase All Content and Settings
- On device: Delete app and reinstall
- Check ParentingAssistantApp.swift has `.task` block

### Issue 3: Toggle Doesn't Work

**Symptoms:** Toggle switches but nothing happens

**Debug Steps:**
1. Check console for errors
2. Verify NotificationManager is injected as @EnvironmentObject
3. Check `handleBedtimeReminderToggle` is being called
4. Add print statements in handler

**Solutions:**
- Ensure `.environmentObject(notificationManager)` in ParentingAssistantApp
- Check async/await syntax is correct
- Verify no crashes in handler function

### Issue 4: Notification Fires But Has Wrong Content

**Symptoms:** Notification appears with default iOS content

**Debug Steps:**
1. Check UNMutableNotificationContent fields are set
2. Verify title and body strings aren't empty
3. Check trigger is calendar-based, not time interval

**Solutions:**
- Ensure all content fields are set before creating request
- Double-check notification category matches

## Test Matrix

| Scenario | Device | iOS Version | Expected Result | Status |
|----------|--------|-------------|-----------------|---------|
| First launch permission | iPhone | 16+ | Dialog shows | ⏳ |
| Toggle ON | iPhone | 16+ | Success message | ⏳ |
| Notification fires | iPhone | 16+ | Banner appears | ⏳ |
| Permission denied | iPhone | 16+ | Error shown | ⏳ |
| Toggle OFF | iPhone | 16+ | Cancelled message | ⏳ |
| Simulator test | Simulator | 17+ | Notification fires | ⏳ |
| Time change test | iPhone | 16+ | Fires at new time | ⏳ |
| Multiple types | iPhone | 16+ | All fire | ⏳ (Not implemented) |

## Automated Testing (Future)

Currently manual testing only. Future options:

### XCTest UI Testing

```swift
func testBedtimeReminderToggle() throws {
    let app = XCUIApplication()
    app.launch()

    // Navigate to bedtime routine
    app.buttons["Bedtime Routine"].tap()

    // Generate routine
    app.buttons["Generate Routine"].tap()

    // Wait for generation
    let toggle = app.switches["Daily Bedtime Reminder"]
    XCTAssert(toggle.waitForExistence(timeout: 10))

    // Toggle ON
    toggle.tap()

    // Verify success message
    XCTAssert(app.staticTexts.containing(NSPredicate(format: "label CONTAINS 'Reminder set'")).element.exists)
}
```

### Notification Testing Framework

```swift
import XCTest
import UserNotifications

class NotificationTests: XCTestCase {
    func testBedtimeNotificationScheduled() async {
        let manager = NotificationManager.shared

        // Schedule
        manager.scheduleBedtimeReminder(hour: 20, minute: 0)

        // Verify
        let pending = await manager.getPendingNotifications()
        XCTAssertTrue(pending.contains(where: { $0.identifier.contains("bedtime") }))

        // Cleanup
        manager.cancelBedtimeReminder()
    }
}
```

## Sign-Off Checklist

Before marking Step 35 as complete:

- [ ] First-time user can enable bedtime reminders
- [ ] Notification fires at scheduled time
- [ ] Permission denial handled gracefully
- [ ] Toggle off cancels reminder
- [ ] Toggle on re-schedules reminder
- [ ] Success/error messages display correctly
- [ ] Works on physical iPhone
- [ ] Works in iOS simulator
- [ ] No crashes or silent failures
- [ ] Console shows no errors
- [ ] Meal reminders implemented (future)
- [ ] Chore reminders implemented (future)
- [ ] Settings screen implemented (future)
- [ ] Profile sync implemented (future)

## Next Steps After Testing

1. **Fix any bugs** found during testing
2. **Implement remaining features**:
   - Meal prep reminders in MealPlannerView
   - Chore reminders in ChoresView
   - Notification settings screen
3. **Add profile sync** to persist toggle state
4. **Polish UX** based on user feedback
5. **Document in user guide**

## Quick Reference: Test Times

For immediate testing, modify reminder times to:
- Test in 1 minute: `Date() + 60 seconds`
- Test in 5 minutes: `Date() + 300 seconds`
- Test at specific time: Use device time change method

**Remember:** Always background the app before testing! Notifications don't show when app is in foreground.
