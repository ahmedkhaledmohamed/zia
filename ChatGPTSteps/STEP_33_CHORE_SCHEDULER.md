# Step 33: Chore Scheduler & Weekly Chore Schedule Artifacts

In this step we turn the Chores agent into a **first-class workflow** with:

- A structured **weekly chore schedule** artifact (`chore_schedule`).
- Backend support for generating and saving these schedules.
- iOS UI for generating, viewing, and saving weekly chore charts.

This extends the existing ChoresAgent (currently text-only guidance) into a proper, artifact-backed feature that sits alongside Meal Planner and Bedtime Routine.

---

## 1. Backend – Structured Chore Schedule Artifact

### 1.1 Artifact Type

We introduce a new artifact type:

- `artifact_type = "chore_schedule"`

Storage:

- Reuse the existing `ai_artifacts` table and storage layer (`gateway/store/artifacts.py`).
- No schema changes are required; we only add a new string value.

Chore schedule payload shape:

```json
{
  "plan_text": "Natural language overview of the weekly chore plan.",
  "days": [
    {
      "label": "Monday",
      "tasks": [
        {
          "title": "Tidy living room",
          "assignee": "Alex",
          "duration_minutes": 10,
          "kid_friendly": true
        }
      ]
    }
  ]
}
```

Notes:

- `label` can be a weekday name or date label.
- `assignee` is a free-form string (e.g., "Alex", "Liam (4)").
- `kid_friendly` is optional; agents can set it when tasks are appropriate for children.

### 1.2 ChoresAgent: Add Structured Output

**File:** `gateway/gateway/agents/chores_agent.py`

Currently `ChoresAgent.run()` returns:

```python
{
    "text": str,
    "usage": {...},
    "cost_usd": float,
    "meta": { "chore_type": str, "frequency": str, ... }
}
```

We extend it to also produce an artifact-ready payload in `meta.artifact`:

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
        # routing/cache metadata...
        "artifact": {
            "type": "chore_schedule",
            "payload": {
                "plan_text": synthesis_result["text"],
                "days": generated_days_array
            }
        }
    }
}
```

Implementation approach:

- Extend the **planning phase** output to include rough weekly structure, e.g.:

```json
{
  "chore_type": "tidying",
  "frequency": "weekdays",
  "time_of_day": "evening",
  "duration_minutes": 20,
  "week": [
    { "label": "Monday", "tasks": ["Tidy living room", "Quick kitchen wipe-down"] },
    { "label": "Wednesday", "tasks": ["Laundry", "Fold clothes"] },
    { "label": "Saturday", "tasks": ["Bathroom clean", "Vacuum bedrooms"] }
  ]
}
```

- After parsing the planning JSON:
  - Convert `week` into the `days` array for the artifact payload.
  - Decide assignees heuristically based on `profile["household"]` (optional in this step).

We keep the natural-language synthesis prompt largely as-is, but we treat the generated `week` structure as the **source of truth** for the artifact payload.

### 1.3 Orchestrator Meta Contract

**File:** `gateway/gateway/agents/orchestrator.py`

Ensure that:

- For intent `"chores"`, the `ChoresAgent` result includes:
  - `meta.intent = "chores"`
  - `meta.agent = "chores_planner"`
  - `meta.artifact` as described above.

This keeps the orchestrator consistent across all intents (meals, routines, chores).

---

## 2. Backend – Saving & Listing Chore Schedule Artifacts

We reuse the existing artifacts API:

- `POST /v1/artifacts`
- `GET /v1/artifacts`
- `GET /v1/artifacts/{id}`
- `DELETE /v1/artifacts/{id}`

### 2.1 No API Changes Needed

- The iOS app already uses `ArtifactsClient.saveArtifact(type:title:payload:)`.
- `ArtifactType` enum on iOS will be extended to include `.choreSchedule = "chore_schedule"`.
- Backend simply accepts the new `artifact_type` string and persists the JSON payload.

### 2.2 Optional: Memory Write

**File:** `gateway/gateway/store/artifacts.py`

Extend `_write_artifact_memory` to handle `chore_schedule`:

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

## 3. iOS – Models & Client Updates

### 3.1 Artifact Types & Models

**File:** `ParentingAssistant/Models/ArtifactsModels.swift`

Extend `ArtifactType`:

```swift
enum ArtifactType: String, Codable {
    case mealPlan = "meal_plan"
    case bedtimeRoutine = "bedtime_routine"
    case choreSchedule = "chore_schedule"
}
```

Add models for chore schedule payload:

```swift
struct ChoreScheduleDay: Codable, Identifiable {
    let id = UUID()
    let label: String
    let tasks: [ChoreTask]
}

struct ChoreTask: Codable, Identifiable {
    let id = UUID()
    let title: String
    let assignee: String?
    let durationMinutes: Int?
    let kidFriendly: Bool?

    enum CodingKeys: String, CodingKey {
        case title
        case assignee
        case durationMinutes = "duration_minutes"
        case kidFriendly = "kid_friendly"
    }
}
```

We continue to store the raw payload in `Artifact.payload` (`[String: AnyCodable]`), but these models are useful when decoding a `chore_schedule` payload for display.

---

## 4. iOS – Chores Screen UX

### 4.1 ChoresView

**File:** `ParentingAssistant/Features/Chores/ChoresView.swift`

Goals:

- Display a weekly chore schedule using:
  - A header (“Weekly Chore Chart”).
  - Summary (total tasks, who is involved).
  - A list or grid of days with tasks.
- Allow users to:
  - Generate a new schedule via Assist.
  - Save the schedule as a `chore_schedule` artifact.

Key elements:

- `@StateObject private var assistClient = AssistClient()`
- `@StateObject private var artifactsClient = ArtifactsClient()`
- State:

```swift
@State private var scheduleDays: [ChoreScheduleDay] = []
@State private var planText: String = ""
@State private var isGenerating = false
@State private var isSaving = false
@State private var errorMessage: String?
@State private var saveSuccessMessage: String?
```

Behavior:

- Generate:
  - Build a goal string like: “Create a weekly chore schedule for our family that balances tasks across adults and kids.”
  - Call a new `assistClient.generateChoreSchedule(...)` wrapper around `/v1/assist/stream` with `mode="chores"`.
  - Parse the SSE stream to get `plan_text` and (once Step 32 is complete) `meta.artifact.payload.days` for the structured schedule.
- Save:
  - Construct a `payload` dictionary:

```swift
var payload: [String: AnyCodable] = [:]
payload["plan_text"] = AnyCodable(planText)
payload["days"] = AnyCodable(encodeDays(scheduleDays))
```

  - Generate a title like “Weekly Chore Chart – Nov 25, 2025”.
  - Call `artifactsClient.saveArtifact(type: .choreSchedule, title: title, payload: payload)`.

### 4.2 SavedArtifactsView Integration

**File:** `ParentingAssistant/Features/SavedArtifacts/SavedArtifactsView.swift`

- Update filters and list rendering to handle `chore_schedule`:
  - Add a filter chip for “Chores” if desired.
  - For `ArtifactCard`, show “Chore Schedule” badge and use a relevant icon when `artifact.artifactType == .choreSchedule`.
- In `ArtifactDetailView`, add a branch:
  - If `.choreSchedule`, decode the `days` payload into `[ChoreScheduleDay]`.
  - Render a schedule view similar to `ChoresView` (reusing subviews where possible).

---

## 5. Home Screen – Surface Chore Schedule (Preview)

While the full Home dashboard is Step 34, we define a minimal integration here:

- Add a “Weekly Chore Chart” row in the Home screen’s “Your Saved Plans” section.
- This should link to:
  - Either `ChoresView` (showing the current schedule).
  - Or a chore schedule detail screen using the latest `chore_schedule` artifact.

This ensures chores are discoverable once the feature exists.

---

## 6. Evaluations & Quality Checks

### 6.1 Backend Unit Testing

- Add tests for `ChoresAgent`:
  - Ensure it returns an `artifact` meta block with type `chore_schedule`.
  - Validate that `days` is non-empty and each day has at least one task.

### 6.2 E2E Smoke

- Extend `tests/smoke_end_to_end.py`:
  - Add a test that posts to `/v1/assist/stream` with `mode="chores"` and a simple goal.
  - Confirm:
    - Stream returns a `"final"` event with `meta.intent == "chores"`.
    - `meta.artifact.type == "chore_schedule"` and `meta.artifact.payload.days` exists.

### 6.3 UX QA

- Verify in the simulator:
  - Generate chore schedule:
    - Chores screen shows a readable weekly schedule.
  - Save schedule:
    - Appears in Saved Items as a Chore Schedule.
    - Tapping opens a detailed chore view.

---

## 7. Definition of Done

- **Backend**
  - `ChoresAgent` returns a consistent response envelope with `meta.intent="chores"` and `meta.artifact.type="chore_schedule"`.
  - `ai_artifacts` supports `chore_schedule` without schema changes.
  - `_write_artifact_memory` can store basic metadata for `chore_schedule` artifacts (optional but recommended).
  - `/v1/assist/stream` can be called with `mode="chores"` and produces a structured schedule in `meta.artifact`.

- **iOS**
  - `ArtifactType` includes `.choreSchedule`.
  - `ChoresView` exists and can:
    - Generate a new schedule via Assist.
    - Display the schedule as a weekly view.
    - Save the schedule as a `chore_schedule` artifact.
  - `SavedArtifactsView` and `ArtifactDetailView` can display Chore Schedule artifacts in a user-friendly way.

- **UX**
  - Parents can:
    - Generate a weekly chore schedule.
    - See it as a clear, digestible chart.
    - Save it and return to it later from Home or Saved Items.

With Step 33 complete, chores become a **peer** to meals and routines in the product, setting up Step 34’s unified daily dashboard and Step 35’s reminders.


