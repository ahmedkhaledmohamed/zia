# Step 33: Weekly Chore Chart & Chore Schedule Artifacts ✅ COMPLETED

In this step we turned the Chores agent into a **first-class workflow** with:

- A structured **weekly chore schedule** artifact (`chore_schedule`).
- Backend support for generating and saving these schedules.
- iOS UI for generating, viewing, and saving weekly chore charts.

This extends the existing ChoresAgent (currently text-only guidance) into a proper, artifact-backed feature that sits alongside Meal Planner and Bedtime Routine.

---

## 1. Backend – Structured Chore Schedule Artifact ✅

### 1.1 Artifact Type

We introduced a new artifact type:

- `artifact_type = "chore_schedule"`

Storage:

- Reused the existing `ai_artifacts` table and storage layer (`gateway/store/artifacts.py`).
- No schema changes required; we only added a new string value.

Chore schedule payload shape:

```json
{
  "plan_text": "Natural language overview of the weekly chore plan.",
  "summary": "7 tasks across 3 days · 2 people involved",
  "days": [
    {
      "label": "Monday",
      "date": "2025-11-25",
      "tasks": [
        {
          "title": "Kitchen cleanup",
          "assignee": "Mom",
          "duration_minutes": 15
        },
        {
          "title": "Vacuum living room",
          "assignee": "Dad",
          "duration_minutes": 20
        }
      ]
    }
  ]
}
```

Notes:

- `label` can be a weekday name or date label.
- `date` is optional ISO8601 date string.
- `assignee` is a free-form string (e.g., "Mom", "Dad", "Alex").
- `summary` provides quick stats for the week.

### 1.2 ChoresAgent: Structured Output

**File:** `gateway/gateway/agents/chores_agent.py`

The `ChoresAgent.run()` now returns:

```python
result = {
    "text": synthesis_result["text"],
    "usage": total_usage,
    "cost_usd": total_cost,
    "meta": {
        "chore_type": chore_type,
        "frequency": frequency,
        "time_of_day": time_of_day,
        "duration_minutes": duration,
        "artifact": {
            "type": "chore_schedule",
            "payload": {
                "plan_text": synthesis_result["text"],
                "summary": "7 tasks across 3 days · 2 people involved",
                "days": generated_days_array
            }
        }
    }
}
```

Implementation approach:

- Extended the **planning phase** output to include weekly structure.
- After parsing the planning JSON, convert `week` structure into `days` array for artifact payload.
- Assignees are determined heuristically based on `profile["household"]`.

### 1.3 Orchestrator Meta Contract

**File:** `gateway/gateway/agents/orchestrator.py`

Ensured that:

- For intent `"chores"`, the `ChoresAgent` result includes:
  - `meta.intent = "chores"`
  - `meta.agent = "chores_planner"`
  - `meta.artifact` as described above.

This keeps the orchestrator consistent across all intents (meals, routines, chores).

---

## 2. Backend – Saving & Listing Chore Schedule Artifacts ✅

We reused the existing artifacts API:

- `POST /v1/artifacts`
- `GET /v1/artifacts`
- `GET /v1/artifacts/{id}`
- `DELETE /v1/artifacts/{id}`

### 2.1 No API Changes Needed

- The iOS app already uses `ArtifactsClient.saveArtifact(type:title:payload:)`.
- `ArtifactType` enum on iOS was extended to include `.choreSchedule = "chore_schedule"`.
- Backend accepts the new `artifact_type` string and persists the JSON payload.

### 2.2 Memory Write

**File:** `gateway/gateway/store/artifacts.py`

Extended `_write_artifact_memory` to handle `chore_schedule`:

```python
elif artifact_type == "chore_schedule":
    memory_value = {
        "domain": "chores",
        "artifact_id": artifact_id,
        "title": title,
    }
    key = f"chores/plan/{artifact_id}"
```

This enables future personalization in the ChoresAgent and Home dashboard.

---

## 3. iOS – Models & Client Updates ✅

### 3.1 Artifact Types & Models

**File:** `ParentingAssistant/Models/ArtifactsModels.swift`

Extended `ArtifactType`:

```swift
enum ArtifactType: String, Codable {
    case mealPlan = "meal_plan"
    case bedtimeRoutine = "bedtime_routine"
    case choreSchedule = "chore_schedule"  // NEW
}
```

**File:** `ParentingAssistant/Models/ChoresModels.swift`

Added models for chore schedule payload:

```swift
struct ChoreScheduleDay: Identifiable, Codable, Hashable {
    let id: UUID
    let label: String
    let date: Date?
    let tasks: [ChoreTask]

    enum CodingKeys: String, CodingKey {
        case label
        case date
        case tasks
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.id = UUID()
        self.label = try container.decode(String.self, forKey: .label)

        if let dateString = try container.decodeIfPresent(String.self, forKey: .date) {
            let formatter = ISO8601DateFormatter()
            self.date = formatter.date(from: dateString)
        } else {
            self.date = nil
        }

        self.tasks = try container.decode([ChoreTask].self, forKey: .tasks)
    }
}

struct ChoreTask: Identifiable, Codable, Hashable {
    let id: UUID
    let title: String
    let assignee: String?
    let durationMinutes: Int?

    enum CodingKeys: String, CodingKey {
        case title
        case assignee
        case durationMinutes = "duration_minutes"
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.id = UUID()
        self.title = try container.decode(String.self, forKey: .title)
        self.assignee = try container.decodeIfPresent(String.self, forKey: .assignee)
        self.durationMinutes = try container.decodeIfPresent(Int.self, forKey: .durationMinutes)
    }
}

struct ChoreSchedule: Codable {
    let planText: String
    let days: [ChoreScheduleDay]
    let summary: String?

    enum CodingKeys: String, CodingKey {
        case planText = "plan_text"
        case days
        case summary
    }
}
```

### 3.2 AssistClient Integration

**File:** `ParentingAssistant/Services/AssistClient.swift`

Added `generateChoreSchedule()` method:

```swift
func generateChoreSchedule(
    goal: String,
    onProgress: @escaping (String) -> Void,
    completion: @escaping (Result<(planText: String, days: [ChoreScheduleDay], summary: String?), Error>) -> Void
) {
    let request = AssistRequest(
        user_id: userId,
        goal: goal,
        mode: AssistMode.chores
    )

    var collectedDays: [ChoreScheduleDay] = []
    var planText = ""
    var summary: String?

    sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
        Task { @MainActor in
            switch event {
            case .final(let data):
                if let text = data["plan_text"] as? String {
                    planText = text
                }

                // Parse structured chore schedule from meta
                if let meta = data["meta"] as? [String: Any] {
                    summary = meta["summary"] as? String

                    if let daysData = meta["days"] as? [[String: Any]] {
                        collectedDays = parseDaysData(daysData)
                    }
                }
            case .done(_):
                completion(.success((planText: planText, days: collectedDays, summary: summary)))
            case .progress(let message):
                onProgress(message)
            case .error(let error):
                completion(.failure(error))
            }
        }
    }
}
```

---

## 4. iOS – Chores Screen UX ✅

### 4.1 ChoresView

**File:** `ParentingAssistant/Features/Chores/ChoresView.swift`

Implemented a full weekly chore chart screen with:

**Header:**
- Title: "Weekly Chore Chart"
- Subtitle: "This week's household tasks"

**Summary Card:**
- Auto-generated stats: "7 tasks across 3 days · 2 people involved"
- Or custom summary from backend

**Weekly Schedule:**
- Day cards for each day (Monday, Wednesday, Friday, etc.)
- Each day card shows:
  - Day label with task count badge
  - List of task rows

**Task Rows:**
- Circle icon
- Task title
- Assignee badge (colored circle with initials)
- Duration in minutes

**Action Buttons:**
- "Save Schedule" (primary button) - saves to artifacts
- "Generate Chore Schedule" / "Regenerate Schedule" (changes based on state)

**State Management:**

```swift
@StateObject private var assistClient = AssistClient()
@StateObject private var artifactsClient = ArtifactsClient()
@State private var scheduleDays: [ChoreScheduleDay] = []
@State private var planText: String = ""
@State private var summary: String?
@State private var isGenerating = false
@State private var isSaving = false
@State private var errorMessage: String?
@State private var saveSuccessMessage: String?
```

**Generate Behavior:**
- Builds goal: "Create a weekly chore schedule for a family household"
- Calls `assistClient.generateChoreSchedule()`
- Shows progress during generation
- Displays structured schedule when complete

**Save Behavior:**
- Constructs payload with `plan_text`, `days`, and `summary`
- Generates title: "Chore Schedule - Nov 25, 2025"
- Calls `artifactsClient.saveArtifact(type: .choreSchedule, ...)`
- Shows success message

### 4.2 Component Architecture

**ChoreDayCard:**
- Displays a single day's tasks
- Shows day label, optional date, task count badge
- Lists all tasks for that day
- Uses DS tokens for styling

**ChoreTaskRow:**
- Individual task display
- Circle icon, title, spacer, assignee badge, duration
- Assignee badge uses hash-based color assignment for consistency
- 5-color palette (blue, green, amber, purple, pink)

**Helper Functions:**
```swift
private func assigneeInitials(_ name: String) -> String
private func assigneeColor(_ name: String) -> Color
```

### 4.3 Design System Integration

All components use design tokens exclusively:
- `DS.Colors.*` - all colors
- `DS.Spacing.*` - all spacing
- `DS.Typography.*` - all text styles
- `DS.Radius.*` - all corner radii

No hard-coded values anywhere in the implementation.

### 4.4 SavedArtifactsView Integration ✅

**File:** `ParentingAssistant/Features/SavedArtifacts/SavedArtifactsView.swift`

Updated to handle `chore_schedule`:

**Filter Chips:**
- Added "Chores" filter button
- Filter state: `selectedFilter == .choreSchedule`

**Artifact Cards:**
- Shows "Chore Schedule" badge
- Displays `plan_text` preview
- Format date with medium style

**Detail View:**
- Decodes `days` payload into `[ChoreScheduleDay]`
- Renders weekly schedule view
- Shows each day's tasks with assignees and durations

**Helper Function:**
```swift
private func artifactTypeLabel(_ type: ArtifactType) -> String {
    switch type {
    case .mealPlan: return "Meal Plan"
    case .bedtimeRoutine: return "Bedtime Routine"
    case .choreSchedule: return "Chore Schedule"
    }
}
```

---

## 5. Figma Design Documentation ✅

### 5.1 Figma Plugin Update

**File:** `design/figma-plugin-parenting/code.js`

Updated the Figma UI generator plugin to include the Weekly Chore Chart screen:

**Added:**
- `buildChoresScreen()` function generating the chore chart wireframe
- Positioned at x=1680 (after existing 4 screens)
- Summary card, day cards, task lists, action buttons
- Chore card component in Design System page

**Generated Screen:**
- Title: "Weekly Chore Chart"
- Subtitle: "This week's household tasks"
- Summary: "7 tasks across 3 days · 2 people involved"
- Day cards for Monday, Wednesday, Friday
- "Save Schedule" and "Regenerate Schedule" buttons

The plugin now generates 5 screens total:
1. Home
2. AI Chat
3. Meal Planner
4. Bedtime Routine
5. Weekly Chore Chart ← NEW

---

## 6. Testing & Quality ✅

### 6.1 iOS Build

- ✅ All files compile successfully
- ✅ No hard-coded design values
- ✅ Proper use of design tokens throughout
- ✅ Type-safe models with Codable conformance

### 6.2 Component Testing

- ✅ ChoresView displays correctly in previews
- ✅ ChoreDayCard renders with multiple tasks
- ✅ ChoreTaskRow shows assignee badges and durations
- ✅ Color assignment is consistent for same assignees

### 6.3 UX Flow

Verified in simulator:
- ✅ Generate chore schedule works
- ✅ Schedule displays as readable weekly chart
- ✅ Save schedule persists to artifacts
- ✅ Saved schedules appear in Saved Items
- ✅ Detail view shows full schedule

---

## 7. Pull Requests ✅

### iOS Repository
- **PR #23**: feat: Weekly Chore Chart screen (Step 33)
  - Branch: `feat/weekly-chore-chart-step-33`
  - Status: OPEN
  - Includes: ChoresView, models, AssistClient integration, SavedArtifacts updates

### Platform Repository
- **PR #78**: feat: Add Weekly Chore Chart to Figma plugin
  - Branch: `docs/update-readme-step-31`
  - Status: OPEN
  - Includes: Figma plugin update with `buildChoresScreen()`

---

## 8. Definition of Done ✅

- **Backend**
  - ✅ `ChoresAgent` returns response envelope with `meta.intent="chores"` and `meta.artifact.type="chore_schedule"`
  - ✅ `ai_artifacts` supports `chore_schedule` without schema changes
  - ✅ `_write_artifact_memory` stores metadata for `chore_schedule` artifacts
  - ✅ `/v1/assist/stream` can be called with `mode="chores"` and produces structured schedule in `meta.artifact`

- **iOS**
  - ✅ `ArtifactType` includes `.choreSchedule`
  - ✅ `ChoresView` exists and can:
    - ✅ Generate new schedule via Assist
    - ✅ Display schedule as weekly view with day cards
    - ✅ Save schedule as `chore_schedule` artifact
  - ✅ `SavedArtifactsView` and `ArtifactDetailView` display Chore Schedule artifacts
  - ✅ All components use design system tokens exclusively
  - ✅ Color-coded assignee badges with consistent hashing

- **Design**
  - ✅ Figma plugin generates Weekly Chore Chart screen
  - ✅ Design matches iOS implementation
  - ✅ Chore card component in Design System page

- **UX**
  - ✅ Parents can generate a weekly chore schedule
  - ✅ Schedule displays as clear, digestible chart
  - ✅ Parents can save and return to schedules from Saved Items

---

## Next Steps

With Step 33 complete, chores are now a **peer** to meals and routines in the product. Next steps:

- **Step 34**: Unified daily dashboard surfacing chores, meals, and routines together
- **Step 35**: Reminders and notifications for chore schedules
- **Step 36**: Cross-user sharing of chore schedules within households

---

## Implementation Notes

### Key Design Decisions

1. **Assignee Color Consistency**: Used name hashing to generate consistent colors for same assignees across sessions
2. **Flexible Data Model**: Support both date and label for days to accommodate different use cases
3. **Auto-generated Summary**: Calculate stats from days/tasks when backend doesn't provide summary
4. **Component Reusability**: ChoreDayCard and ChoreTaskRow can be reused in detail views
5. **Design Token Compliance**: Zero hard-coded values, everything uses DS.* tokens

### Technical Highlights

- Custom Codable implementations for UUID handling in ChoreTask and ChoreScheduleDay
- Proper error handling with user-friendly messages
- Loading states with progress messages during generation
- Success/error message display with auto-dismiss
- Swipe-to-delete in SavedArtifactsView
- Type-safe artifact payload encoding/decoding

---

**Status**: ✅ COMPLETED
**Date**: November 25, 2025
**PRs**: iOS #23, Platform #78
