# Notification Preferences (Step 35)

## Backend Profile Structure

Notification preferences are stored in the `schedule` field of `user_profiles` as a nested JSON object.

### Schema

```json
{
  "schedule": {
    "bedtime": {
      "weekday": "20:00",
      "weekend": "21:00",
      "wind_down_minutes": 30
    },
    "notifications": {
      "bedtime": true,
      "meals": true,
      "chores": true,
      "reminder_times": {
        "bedtime": "19:30",
        "dinner_prep": "17:30",
        "chores": "18:00"
      }
    }
  }
}
```

### Fields

**`schedule.notifications.bedtime`** (boolean, default: false)
- Enable/disable bedtime routine reminders
- When enabled, iOS schedules daily local notification

**`schedule.notifications.meals`** (boolean, default: false)
- Enable/disable meal prep reminders
- When enabled, iOS schedules weekday dinner prep reminder

**`schedule.notifications.chores`** (boolean, default: false)
- Enable/disable chore reminders
- When enabled, iOS schedules daily chore check-in

**`schedule.notifications.reminder_times`** (object, optional)
- Custom reminder times for each notification type
- Format: "HH:MM" in 24-hour format
- Defaults:
  - `bedtime`: Calculated from `schedule.bedtime.weekday - wind_down_minutes`
  - `dinner_prep`: "17:30"
  - `chores`: "18:00"

## API Usage

### Get Current Preferences

```bash
GET /v1/memory/profile
Authorization: Bearer <token>
```

Response:
```json
{
  "user_id": 1,
  "schedule": {
    "bedtime": { "weekday": "20:00", "weekend": "21:00", "wind_down_minutes": 30 },
    "notifications": {
      "bedtime": true,
      "meals": false,
      "chores": true,
      "reminder_times": {
        "bedtime": "19:30",
        "dinner_prep": "17:30",
        "chores": "18:00"
      }
    }
  }
}
```

### Update Notification Preferences

```bash
PATCH /v1/memory/profile
Authorization: Bearer <token>
Content-Type: application/json

{
  "schedule": {
    "notifications": {
      "bedtime": true,
      "meals": true,
      "chores": false
    }
  }
}
```

The PATCH endpoint supports deep merging, so you can update individual flags without sending the entire schedule object.

## iOS Integration

iOS reads these preferences on app launch and when the user visits notification settings. Based on the boolean flags, iOS:

1. Requests notification permissions if any flag is `true`
2. Schedules/cancels local notifications accordingly
3. Uses `reminder_times` if provided, otherwise uses sensible defaults

## Migration

Existing users without `schedule.notifications` will see:
- All flags default to `false`
- No notifications scheduled
- User must explicitly opt-in via Settings/Profile

New users:
- Can be prompted to enable notifications during onboarding
- Or leave disabled by default for privacy-first approach
